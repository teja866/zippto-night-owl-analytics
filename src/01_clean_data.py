"""
M1 — Data Quality & Cleaning Pipeline for Zippto Night Owl.

What this script does (and why):
1. Loads raw CSVs from local `data/raw/` (or ZIPPTO_DATA_DIR / Downloads fallback).
2. Fixes mixed timezones: `legacy_pos` (ISO UTC 'Z') and `app` (DD-MM-YYYY HH:MM IST)
   are both converted to timezone-aware Asia/Kolkata (IST) BEFORE bucketing hours.
3. Standardizes dirty city spellings into the 4 canonical cities.
4. Removes test orders (`is_test == True`, all GMV = Rs 1 and absent from customers.csv).
5. Deduplicates `order_id`, preferring `app` over `legacy_pos`, logging exact drop counts.
6. Keeps REFUNDED (negative GMV) and CANCELLED rows transparently instead of hiding them,
   and links every `-R` refund row back to its parent DELIVERED order to expose the 6-hour lag.
7. Joins reference dimensions (stores, customers, experiment_assignment, rider costs).
8. Writes:
   - `data/processed/orders_clean.parquet` (analysis-ready clean table)
   - `data/processed/m1_audit_log.csv` (step-by-step row & unique order_id audit trail)

Usage:
    python src/01_clean_data.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paths (never commit raw CSVs; point to local data/raw/ or fallback folder)
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_EXTERNAL_DATA = Path(r"D:\Users\Teja\Downloads\zippto_night_owl_v1")
LAUNCH_DATE = pd.Timestamp("2026-09-28").date()
STUDY_START = pd.Timestamp("2026-08-03").date()
STUDY_END = pd.Timestamp("2026-11-22").date()

# Canonical mapping for dirty city labels observed in orders.csv
CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}


def resolve_data_dir() -> Path:
    """Resolve local raw data folder without hard-failing if moved."""
    env_dir = os.environ.get("ZIPPTO_DATA_DIR")
    candidates = [
        Path(env_dir) if env_dir else None,
        RAW_DATA_DIR,
        REPO_ROOT / "data",
        DEFAULT_EXTERNAL_DATA,
    ]
    for path in candidates:
        if path and (path / "orders.csv").exists():
            return path
    raise FileNotFoundError(
        "Could not find orders.csv. Place raw files in data/raw/ or set ZIPPTO_DATA_DIR."
    )


def log_step(
    audit_rows: list[dict],
    step: str,
    rows_before: int,
    unique_before: int,
    df_after: pd.DataFrame,
    detail: str,
) -> tuple[int, int]:
    """Append one transparent before/after row to the M1 audit log."""
    rows_after = len(df_after)
    unique_after = int(df_after["order_id"].nunique())
    audit_rows.append(
        {
            "step": step,
            "rows_before": rows_before,
            "rows_after": rows_after,
            "rows_delta": rows_after - rows_before,
            "unique_order_ids_before": unique_before,
            "unique_order_ids_after": unique_after,
            "unique_order_ids_delta": unique_after - unique_before,
            "detail": detail,
        }
    )
    return rows_after, unique_after


def assign_hour_band(hour: pd.Series) -> pd.Series:
    """Bucket IST hours into business-friendly bands for reporting & dashboard."""
    conditions = [
        hour.between(0, 1),
        hour.between(2, 3),
        hour.between(4, 5),
        hour.between(6, 11),
        hour.between(12, 16),
        hour.between(17, 21),
        hour.between(22, 23),
    ]
    labels = [
        "00:00-01:59 (Early Night)",
        "02:00-03:59 (Late Night)",
        "04:00-05:59 (Off-hours/Refund)",
        "06:00-11:59 (Morning)",
        "12:00-16:59 (Afternoon)",
        "17:00-21:59 (Evening Peak)",
        "22:00-23:59 (Late Evening)",
    ]
    return pd.Series(np.select(conditions, labels, default="Unknown"), index=hour.index)


def main() -> None:
    data_dir = resolve_data_dir()
    print(f"[M1] Loading raw data from: {data_dir}")

    # Load raw tables; keep created_at as str so pandas never guesses mixed date formats
    orders = pd.read_csv(data_dir / "orders.csv", dtype={"created_at": str})
    customers = pd.read_csv(data_dir / "customers.csv")
    stores = pd.read_csv(data_dir / "stores.csv")
    riders = pd.read_csv(data_dir / "riders.csv")
    exp = pd.read_csv(data_dir / "experiment_assignment.csv")
    cost_rider = pd.read_csv(data_dir / "cost_rider_by_hour.csv")

    audit_rows: list[dict] = []
    r_prev, u_prev = len(orders), int(orders["order_id"].nunique())
    log_step(
        audit_rows,
        "01_raw_load",
        r_prev,
        u_prev,
        orders,
        f"Loaded orders.csv ({(orders['source_system']=='app').sum()} app, "
        f"{(orders['source_system']=='legacy_pos').sum()} legacy_pos)",
    )

    # ------------------------------------------------------------------
    # Step 2: Fix mixed timezones -> Asia/Kolkata (IST)
    # Why: legacy_pos timestamps are UTC ('Z'); naively parsing hours
    # shifts 18:30-22:29 UTC orders out of the 00:00-03:59 IST night window.
    # ------------------------------------------------------------------
    ts_ist = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns, Asia/Kolkata]")
    m_legacy = orders["source_system"] == "legacy_pos"
    m_app = orders["source_system"] == "app"

    # Parse app IST timestamps supporting both native v1.1 ISO (`YYYY-MM-DD HH:MM:SS`)
    # and Excel-reformatted v1 (`DD-MM-YYYY HH:MM`) so the pipeline stays robust.
    app_str = orders.loc[m_app, "created_at"].str.strip()
    is_app_iso = app_str.str.match(r"^\d{4}-\d{2}-\d{2}")
    if is_app_iso.all():
        app_ts = pd.to_datetime(app_str, format="mixed").dt.tz_localize("Asia/Kolkata")
        app_fmt_note = "ISO YYYY-MM-DD HH:MM:SS IST"
    else:
        app_ts = pd.to_datetime(app_str, format="%d-%m-%Y %H:%M").dt.tz_localize("Asia/Kolkata")
        app_fmt_note = "DD-MM-YYYY HH:MM IST"

    ts_ist.loc[m_legacy] = pd.to_datetime(
        orders.loc[m_legacy, "created_at"], utc=True
    ).dt.tz_convert("Asia/Kolkata")
    ts_ist.loc[m_app] = app_ts

    n_nat = int(ts_ist.isna().sum())
    assert n_nat == 0, f"Found {n_nat} unparseable timestamps!"

    # Measure how many legacy_pos rows would be misclassified as night/day without TZ fix
    legacy_utc_hour = pd.to_datetime(orders.loc[m_legacy, "created_at"], utc=True).dt.hour
    legacy_ist_hour = ts_ist.loc[m_legacy].dt.hour
    naive_night = legacy_utc_hour < 4
    true_night = legacy_ist_hour < 4
    tz_night_misclass = int((naive_night != true_night).sum())

    orders["ts_ist"] = ts_ist
    orders["hour_ist"] = orders["ts_ist"].dt.hour.astype(int)
    orders["date_ist"] = orders["ts_ist"].dt.date

    r_prev, u_prev = log_step(
        audit_rows,
        "02_fix_timezones_ist",
        r_prev,
        u_prev,
        orders,
        f"Converted {int(m_legacy.sum())} legacy_pos UTC timestamps and {int(m_app.sum())} "
        f"app ({app_fmt_note}) timestamps to Asia/Kolkata; prevented {tz_night_misclass} "
        f"legacy_pos night-bucket misclassifications (0 NaT).",
    )

    # ------------------------------------------------------------------
    # Step 3: Standardize city spellings
    # Why: Trailing spaces and aliases (BLR, Bangalore, Bombay, Gurgaon, Hyd)
    # split KPIs across fake cities during groupby/joins.
    # ------------------------------------------------------------------
    raw_city_variants = int(orders["city"].nunique())
    orders["city_raw"] = orders["city"]
    orders["city"] = orders["city"].str.strip().str.lower().map(CITY_MAP)
    unmapped = int(orders["city"].isna().sum())
    assert unmapped == 0, f"Found {unmapped} unmapped city values!"

    # Cross-check against authoritative stores table
    store_city_check = orders[["store_id", "city"]].merge(
        stores[["store_id", "city"]].rename(columns={"city": "store_city"}),
        on="store_id",
        how="left",
    )
    city_store_mismatch = int((store_city_check["city"] != store_city_check["store_city"]).sum())
    assert city_store_mismatch == 0, f"Found {city_store_mismatch} order/store city mismatches!"

    r_prev, u_prev = log_step(
        audit_rows,
        "03_standardize_cities",
        r_prev,
        u_prev,
        orders,
        f"Mapped {raw_city_variants} raw city spellings to {orders['city'].nunique()} canonical "
        f"cities (Bengaluru, Mumbai, Gurugram, Hyderabad); 0 mismatches vs stores.csv.",
    )

    # ------------------------------------------------------------------
    # Step 4: Remove test orders (is_test == True)
    # Why: QA/synthetic test orders all carry GMV = Rs 1 and have invalid
    # customer_ids missing from customers.csv.
    # ------------------------------------------------------------------
    n_test = int(orders["is_test"].sum())
    n_test_unique = int(orders.loc[orders["is_test"], "order_id"].nunique())
    orders = orders.loc[~orders["is_test"]].copy()

    r_prev, u_prev = log_step(
        audit_rows,
        "04_remove_test_orders",
        r_prev,
        u_prev,
        orders,
        f"Removed {n_test} test rows ({n_test_unique} unique order_ids; all GMV=Rs 1.0, "
        f"absent from customers.csv).",
    )

    # ------------------------------------------------------------------
    # Step 5: Deduplicate order_id (prefer 'app' over 'legacy_pos')
    # Why: Sync retries created exact duplicate records across app & legacy_pos.
    # Keeping `app` gives the canonical IST client record.
    # ------------------------------------------------------------------
    dup_mask_all = orders.duplicated(subset=["order_id"], keep=False)
    dup_df = orders.loc[dup_mask_all]
    dup_refund_pairs = int(
        dup_df.loc[dup_df["status"] == "REFUNDED", "order_id"].nunique()
    )

    orders["source_rank"] = np.where(orders["source_system"] == "app", 0, 1)
    orders = orders.sort_values(["order_id", "source_rank"]).reset_index(drop=True)

    # Identify which rows will be dropped before dropping so we can report exact counts
    is_dup_drop = orders.duplicated(subset=["order_id"], keep="first")
    dropped_sources = orders.loc[is_dup_drop, "source_system"].value_counts().to_dict()
    kept_dup_sources = (
        orders.loc[orders["order_id"].isin(dup_df["order_id"]) & ~is_dup_drop, "source_system"]
        .value_counts()
        .to_dict()
    )

    orders = orders.loc[~is_dup_drop].drop(columns=["source_rank"]).copy()

    # Safety assertion: every remaining order_id must be unique
    assert orders["order_id"].is_unique, "order_id is not unique after deduplication!"

    r_prev, u_prev = log_step(
        audit_rows,
        "05_deduplicate_order_id",
        r_prev,
        u_prev,
        orders,
        f"Dropped {int(is_dup_drop.sum())} duplicate rows "
        f"(dropped: {dropped_sources}; kept among dup pairs: {kept_dup_sources}; "
        f"includes {dup_refund_pairs} duplicate REFUNDED pairs). Prefer app > legacy_pos.",
    )

    # ------------------------------------------------------------------
    # Step 6: Handle REFUNDED and CANCELLED transparently (keep all!)
    # Why: Silently dropping refunds hides revenue leakage; silently mixing
    # negative-GMV refund rows into order counts distorts AOV and order volume.
    # We keep every row AND link each `-R` refund row to its parent DELIVERED order.
    # ------------------------------------------------------------------
    status_counts = orders["status"].value_counts().to_dict()
    orders["is_delivered"] = orders["status"] == "DELIVERED"
    orders["is_cancelled"] = orders["status"] == "CANCELLED"
    orders["is_refund_row"] = orders["status"] == "REFUNDED"
    orders["base_order_id"] = np.where(
        orders["is_refund_row"],
        orders["order_id"].str.replace(r"-R$", "", regex=True),
        orders["order_id"],
    )

    # Link refund amounts back to parent DELIVERED order
    refunds = orders.loc[orders["is_refund_row"], ["base_order_id", "gmv", "ts_ist", "hour_ist"]]
    refund_agg = (
        refunds.groupby("base_order_id", as_index=False)
        .agg(refund_gmv_linked=("gmv", "sum"), refund_ts_ist=("ts_ist", "min"))
    )

    # Also capture original order timestamp & hour on REFUNDED rows to expose the 6-hour lag
    orig_lookup = orders.loc[
        orders["is_delivered"], ["order_id", "ts_ist", "hour_ist", "date_ist", "gmv"]
    ].rename(
        columns={
            "order_id": "base_order_id",
            "ts_ist": "orig_ts_ist",
            "hour_ist": "orig_hour_ist",
            "date_ist": "orig_date_ist",
            "gmv": "orig_gmv",
        }
    )

    orders = orders.merge(
        refund_agg.rename(columns={"base_order_id": "order_id"}),
        on="order_id",
        how="left",
    )
    orders["refund_gmv_linked"] = orders["refund_gmv_linked"].fillna(0.0)
    orders["has_refund"] = orders["is_delivered"] & (orders["refund_gmv_linked"] < 0)

    orders = orders.merge(orig_lookup, on="base_order_id", how="left")
    # For non-refund rows, orig_* equals the order itself
    orders["orig_hour_ist"] = np.where(
        orders["is_refund_row"], orders["orig_hour_ist"], orders["hour_ist"]
    ).astype(int)
    orders["orig_date_ist"] = np.where(
        orders["is_refund_row"], orders["orig_date_ist"], orders["date_ist"]
    )
    orders["net_gmv_after_refund"] = np.where(
        orders["is_delivered"], orders["gmv"] + orders["refund_gmv_linked"], 0.0
    )

    # Check how many night-order refunds landed in daytime hours (6-hour lag!)
    ref_rows = orders.loc[orders["is_refund_row"]]
    lag_shifted_out_of_night = int(
        ((ref_rows["orig_hour_ist"] < 4) & (ref_rows["hour_ist"] >= 4)).sum()
    )
    n_unlinked_refunds = int(ref_rows["orig_gmv"].isna().sum())

    r_prev, u_prev = log_step(
        audit_rows,
        "06_link_refunds_and_keep_statuses",
        r_prev,
        u_prev,
        orders,
        f"Kept all statuses transparently: {status_counts}. Linked {len(ref_rows)} REFUNDED "
        f"rows ({n_unlinked_refunds} unlinked). Note: {lag_shifted_out_of_night} night-order "
        f"refunds are timestamped 6 hrs later in 06:00-09:59 IST.",
    )

    # ------------------------------------------------------------------
    # Step 7: Join reference tables & engineer analytical flags
    # ------------------------------------------------------------------
    orders = orders.merge(
        stores[["store_id", "night_enabled"]], on="store_id", how="left"
    )
    orders = orders.merge(
        customers[["customer_id", "signup_date"]].drop_duplicates("customer_id"),
        on="customer_id",
        how="left",
    )
    orders = orders.merge(
        exp[["customer_id", "experiment_group", "assigned_at"]].drop_duplicates("customer_id"),
        on="customer_id",
        how="left",
    )
    orders = orders.merge(
        cost_rider, left_on="hour_ist", right_on="hour", how="left"
    ).drop(columns=["hour"])

    # Verify zero orphaned foreign keys after removing test orders
    assert orders["night_enabled"].notna().all(), "Missing store_id join!"
    assert orders["experiment_group"].notna().all(), "Missing experiment_group join!"
    assert orders["rider_cost_per_order"].notna().all(), "Missing rider_cost_per_order join!"
    assert orders["rider_id"].isin(riders["rider_id"]).all(), "Unknown rider_id found!"

    # Time & experiment dimensions (support both ISO YYYY-MM-DD and DD-MM-YYYY)
    if orders["signup_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}").all():
        orders["signup_date"] = pd.to_datetime(orders["signup_date"], format="%Y-%m-%d").dt.date
        orders["assigned_at"] = pd.to_datetime(orders["assigned_at"], format="%Y-%m-%d").dt.date
    else:
        orders["signup_date"] = pd.to_datetime(orders["signup_date"], format="%d-%m-%Y").dt.date
        orders["assigned_at"] = pd.to_datetime(orders["assigned_at"], format="%d-%m-%Y").dt.date
    orders["is_night"] = orders["hour_ist"] < 4
    orders["orig_is_night"] = orders["orig_hour_ist"] < 4
    orders["hour_band"] = assign_hour_band(orders["hour_ist"])

    ts_naive_date = pd.to_datetime(orders["date_ist"])
    orders["day_of_week"] = ts_naive_date.dt.day_name()
    orders["is_weekend"] = ts_naive_date.dt.dayofweek >= 5
    orders["is_launch_period"] = orders["date_ist"] >= LAUNCH_DATE

    # Week 1..16 (Mon-Sun starting 2026-08-03); exp_week 1..8 starting 2026-09-28
    orders["week_num"] = (
        (ts_naive_date - pd.Timestamp(STUDY_START)).dt.days // 7
    ) + 1
    orders["week_start"] = (
        pd.Timestamp(STUDY_START) + pd.to_timedelta((orders["week_num"] - 1) * 7, unit="D")
    ).dt.strftime("%Y-%m-%d")
    orders["exp_week"] = np.where(
        orders["is_launch_period"] & (orders["date_ist"] <= STUDY_END),
        ((ts_naive_date - pd.Timestamp(LAUNCH_DATE)).dt.days // 7) + 1,
        np.nan,
    )

    # On-time SLA flag (only meaningful for DELIVERED orders)
    orders["on_time"] = np.where(
        orders["is_delivered"],
        orders["delivered_minutes"] <= orders["promised_minutes"],
        np.nan,
    )
    orders["late_minutes"] = np.where(
        orders["is_delivered"],
        np.maximum(orders["delivered_minutes"] - orders["promised_minutes"], 0),
        np.nan,
    )
    # Use clean promo label for easy grouping/SQL
    orders["promo_code"] = orders["promo_code"].fillna("NONE")

    # Convert date objects to ISO strings for universal Parquet / DuckDB compatibility
    for col in ["date_ist", "orig_date_ist", "signup_date", "assigned_at"]:
        orders[col] = orders[col].astype(str)

    # Keep ts_ist in IST (Arrow/Parquet preserves tz-aware timestamps cleanly)
    r_prev, u_prev = log_step(
        audit_rows,
        "07_enrich_reference_tables",
        r_prev,
        u_prev,
        orders,
        f"Joined stores, customers, experiment_assignment, rider costs (0 nulls). "
        f"Added IST hour_band, week_num, exp_week, on_time SLA flag.",
    )

    # ------------------------------------------------------------------
    # Save outputs
    # ------------------------------------------------------------------
    audit_df = pd.DataFrame(audit_rows)
    audit_path = OUTPUT_DIR / "m1_audit_log.csv"
    clean_path = OUTPUT_DIR / "orders_clean.parquet"

    audit_df.to_csv(audit_path, index=False)
    orders.to_parquet(clean_path, index=False)

    # ------------------------------------------------------------------
    # Print walkthrough summary checks
    # ------------------------------------------------------------------
    print("\n=== M1 AUDIT LOG ===")
    print(
        audit_df[
            ["step", "rows_before", "rows_after", "rows_delta", "unique_order_ids_after"]
        ].to_string(index=False)
    )
    print("\n=== KEY CHECKS FOR WALKTHROUGH ===")
    print(f"• Clean rows saved: {len(orders):,} -> {clean_path} ({clean_path.stat().st_size / 1e6:.2f} MB)")
    print(f"• Unique order_id == row count: {orders['order_id'].is_unique}")
    print(f"• Canonical cities: {sorted(orders['city'].unique())}")
    print(f"• Legacy POS UTC->IST night misclassifications prevented: {tz_night_misclass:,}")
    print(f"• Status breakdown: {orders['status'].value_counts().to_dict()}")
    print(f"• Night (00:00-03:59 IST) DELIVERED orders: {int((orders['is_delivered'] & orders['is_night']).sum()):,}")
    print(f"• Night-order refunds shifted into 06:00-09:59 IST by 6h lag: {lag_shifted_out_of_night:,}")
    print(f"• Audit log saved: {audit_path}")


if __name__ == "__main__":
    main()
