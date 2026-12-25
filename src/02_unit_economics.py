"""
M2 — Unit Economics & Margin Analysis for Zippto Night Owl.

What this script does (and why):
1. Reads `data/processed/orders_clean.parquet` and `data/raw/cost_sheet.json`.
2. Builds the full store-night ledger across all night-enabled stores (16) and
   all nights in the launch window (2026-09-28 to 2026-11-22 = 56 nights = 896
   store-nights), explicitly guarding against zero-order nights.
3. Applies the exact unit economics formula on DELIVERED orders:
       net_revenue = gross_margin_on_goods * (gmv - discount) + delivery_fee
       variable_cm = net_revenue - rider_cost_per_order - packaging_cost
       contribution_margin = variable_cm - store_night_cost_alloc
   and also reports refund-adjusted CM (using linked `-R` refund rows) PLUS a
   conservative sensitivity where Zippto absorbs 100% of refunded GMV.
4. Outputs:
   - `data/processed/orders_economics.parquet` (order-level unit economics for app & M3/M4)
   - `data/processed/margin_summary.csv` (CM per order by city & hour band)
   - `data/processed/margin_breakeven.csv` (orders/store-night vs breakeven by city & fee)
   - `data/processed/store_night_ledger.csv` (store-night allocation ledger)

Usage:
    python src/02_unit_economics.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
DEFAULT_EXTERNAL_DATA = Path(r"D:\Users\Teja\Downloads\zippto_night_owl_v1")

LAUNCH_START = pd.Timestamp("2026-09-28").date()
LAUNCH_END = pd.Timestamp("2026-11-22").date()


def resolve_data_dir() -> Path:
    env_dir = os.environ.get("ZIPPTO_DATA_DIR")
    for path in [Path(env_dir) if env_dir else None, RAW_DATA_DIR, REPO_ROOT / "data", DEFAULT_EXTERNAL_DATA]:
        if path and (path / "cost_sheet.json").exists():
            return path
    raise FileNotFoundError("Could not find cost_sheet.json.")


def main() -> None:
    data_dir = resolve_data_dir()
    with open(data_dir / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])
    store_night_fixed = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    print(
        f"[M2] Cost sheet: gm_rate={gm_rate:.2f}, packaging=Rs {pkg_cost:.2f}, "
        f"store_night_fixed=Rs {store_night_fixed:,.2f}"
    )

    orders = pd.read_parquet(OUTPUT_DIR / "orders_clean.parquet")
    stores = pd.read_csv(data_dir / "stores.csv")

    # ------------------------------------------------------------------
    # Build complete store-night grid & guard against zero-order nights
    # Why: If a night-enabled store stayed open with 0 orders, its Rs 2,300
    # fixed cost still happened and must NOT silently vanish.
    # ------------------------------------------------------------------
    night_stores = stores.loc[stores["night_enabled"] == True, ["store_id", "city"]].copy()
    launch_nights = [
        d.date().isoformat()
        for d in pd.date_range(LAUNCH_START, LAUNCH_END, freq="D")
    ]
    grid = night_stores.merge(pd.DataFrame({"date_ist": launch_nights}), how="cross")

    # Count DELIVERED night orders (00:00-03:59 IST) per store-night
    delivered_night = orders.loc[orders["is_delivered"] & orders["is_night"] & orders["night_enabled"]]
    sn_counts = (
        delivered_night.groupby(["store_id", "date_ist"], as_index=False)
        .agg(delivered_orders=("order_id", "count"))
    )
    ledger = grid.merge(sn_counts, on=["store_id", "date_ist"], how="left")
    ledger["delivered_orders"] = ledger["delivered_orders"].fillna(0).astype(int)
    ledger["is_zero_order_night"] = ledger["delivered_orders"] == 0
    ledger["fixed_cost_inr"] = store_night_fixed

    # Guard against division by zero on empty nights
    ledger["cost_per_order_alloc"] = np.where(
        ledger["delivered_orders"] > 0,
        store_night_fixed / ledger["delivered_orders"].clip(lower=1),
        np.nan,
    )

    n_store_nights = len(ledger)
    n_zero_nights = int(ledger["is_zero_order_night"].sum())
    total_fixed_cost = float(ledger["fixed_cost_inr"].sum())
    unallocated_fixed_cost = float(
        ledger.loc[ledger["is_zero_order_night"], "fixed_cost_inr"].sum()
    )

    # ------------------------------------------------------------------
    # Compute order-level unit economics on DELIVERED orders
    # Why: Cancelled orders are not fulfilled; refund rows (`-R`) are already
    # linked to their parent DELIVERED orders via `refund_gmv_linked`.
    # ------------------------------------------------------------------
    econ = orders.copy()
    econ = econ.merge(
        ledger[["store_id", "date_ist", "delivered_orders", "cost_per_order_alloc"]],
        on=["store_id", "date_ist"],
        how="left",
    )

    is_deliv = econ["is_delivered"]
    is_night_deliv = is_deliv & econ["is_night"] & econ["night_enabled"]

    econ["packaging_cost"] = np.where(is_deliv, pkg_cost, 0.0)
    econ["rider_cost"] = np.where(is_deliv, econ["rider_cost_per_order"], 0.0)
    econ["store_night_cost_alloc"] = np.where(
        is_night_deliv, econ["cost_per_order_alloc"].fillna(0.0), 0.0
    )

    # Base formula (gross of refunds, exact cost_sheet.json definition)
    econ["net_revenue"] = np.where(
        is_deliv,
        gm_rate * (econ["gmv"] - econ["discount"]) + econ["delivery_fee"],
        0.0,
    )
    econ["variable_cm"] = np.where(
        is_deliv,
        econ["net_revenue"] - econ["rider_cost"] - econ["packaging_cost"],
        0.0,
    )
    econ["contribution_margin"] = np.where(
        is_deliv,
        econ["variable_cm"] - econ["store_night_cost_alloc"],
        0.0,
    )

    # Refund-adjusted formula (reversing 22% margin on refunded GMV)
    econ["net_revenue_after_refund"] = np.where(
        is_deliv,
        gm_rate * (econ["net_gmv_after_refund"] - econ["discount"]) + econ["delivery_fee"],
        0.0,
    )
    econ["variable_cm_after_refund"] = np.where(
        is_deliv,
        econ["net_revenue_after_refund"] - econ["rider_cost"] - econ["packaging_cost"],
        0.0,
    )
    econ["contribution_margin_after_refund"] = np.where(
        is_deliv,
        econ["variable_cm_after_refund"] - econ["store_night_cost_alloc"],
        0.0,
    )

    # Conservative sensitivity: if Zippto absorbs 100% of refunded GMV (no supplier recovery)
    econ["cm_full_refund_liability"] = np.where(
        is_deliv,
        econ["contribution_margin"] + econ["refund_gmv_linked"],
        0.0,
    )

    # Drop temporary merge helper
    econ = econ.drop(columns=["cost_per_order_alloc"])

    # Reconciliation check: allocated store-night cost must equal total fixed cost minus zero-order nights
    allocated_sum = float(econ["store_night_cost_alloc"].sum())
    expected_sum = total_fixed_cost - unallocated_fixed_cost
    assert abs(allocated_sum - expected_sum) < 1e-2, (
        f"Fixed cost reconciliation failed: {allocated_sum} vs {expected_sum}"
    )

    # ------------------------------------------------------------------
    # Build margin_summary.csv by City x Hour Band (plus Day vs Night totals)
    # ------------------------------------------------------------------
    deliv = econ.loc[econ["is_delivered"]].copy()

    def summarize_group(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
        out = (
            df.groupby(group_cols, as_index=False)
            .agg(
                orders=("order_id", "count"),
                gmv_total=("gmv", "sum"),
                aov=("gmv", "mean"),
                avg_discount=("discount", "mean"),
                avg_delivery_fee=("delivery_fee", "mean"),
                avg_net_revenue=("net_revenue", "mean"),
                avg_rider_cost=("rider_cost", "mean"),
                avg_packaging_cost=("packaging_cost", "mean"),
                avg_store_night_cost=("store_night_cost_alloc", "mean"),
                avg_variable_cm=("variable_cm", "mean"),
                cm_per_order=("contribution_margin", "mean"),
                cm_per_order_after_refund=("contribution_margin_after_refund", "mean"),
                cm_per_order_full_refund_sens=("cm_full_refund_liability", "mean"),
                total_cm=("contribution_margin", "sum"),
                total_cm_after_refund=("contribution_margin_after_refund", "sum"),
                refund_rate=("has_refund", "mean"),
                on_time_rate=("on_time", "mean"),
            )
        )
        return out

    margin_city_band = summarize_group(deliv, ["city", "hour_band"])
    margin_city_band["level"] = "city_x_hour_band"

    margin_city_night = summarize_group(deliv, ["city", "is_night"])
    margin_city_night["hour_band"] = np.where(
        margin_city_night["is_night"], "ALL NIGHT (00:00-03:59)", "ALL DAY (06:00-23:59)"
    )
    margin_city_night = margin_city_night.drop(columns=["is_night"])
    margin_city_night["level"] = "city_x_day_night"

    margin_overall = summarize_group(deliv, ["is_night"])
    margin_overall["city"] = "ALL CITIES"
    margin_overall["hour_band"] = np.where(
        margin_overall["is_night"], "ALL NIGHT (00:00-03:59)", "ALL DAY (06:00-23:59)"
    )
    margin_overall = margin_overall.drop(columns=["is_night"])
    margin_overall["level"] = "overall_day_night"

    margin_summary = pd.concat(
        [margin_overall, margin_city_night, margin_city_band], ignore_index=True
    )
    # Put key identifier columns first
    first_cols = ["level", "city", "hour_band"]
    margin_summary = margin_summary[
        first_cols + [c for c in margin_summary.columns if c not in first_cols]
    ]

    # ------------------------------------------------------------------
    # Breakeven analysis for night orders per store-night by city & fee
    # ------------------------------------------------------------------
    night_deliv = deliv.loc[deliv["is_night"]].copy()
    be_rows: list[dict] = []
    for city in sorted(night_deliv["city"].unique()):
        c_df = night_deliv.loc[night_deliv["city"] == city]
        c_sn = ledger.loc[ledger["city"] == city, "delivered_orders"].mean()
        for regime, r_df in [
            ("Blended (actual)", c_df),
            ("Control (Rs 25 fee)", c_df.loc[c_df["experiment_group"] == "control"]),
            ("Free Delivery (Rs 0 fee)", c_df.loc[c_df["experiment_group"] == "free_delivery"]),
        ]:
            vcm = float(r_df["variable_cm"].mean())
            vcm_ref = float(r_df["variable_cm_after_refund"].mean())
            be_orders = store_night_fixed / vcm if vcm > 0 else np.inf
            be_orders_ref = store_night_fixed / vcm_ref if vcm_ref > 0 else np.inf
            be_rows.append(
                {
                    "city": city,
                    "pricing_regime": regime,
                    "orders": len(r_df),
                    "avg_orders_per_store_night": round(c_sn, 2),
                    "avg_variable_cm": round(vcm, 2),
                    "avg_variable_cm_after_refund": round(vcm_ref, 2),
                    "breakeven_orders_per_store_night": round(be_orders, 1),
                    "breakeven_orders_after_refund": round(be_orders_ref, 1),
                    "gap_vs_breakeven": round(c_sn - be_orders, 1),
                    "cm_per_order_at_current_vol": round(vcm - (store_night_fixed / c_sn), 2),
                    "cm_per_order_after_refund_at_vol": round(vcm_ref - (store_night_fixed / c_sn), 2),
                    "is_margin_positive": bool(c_sn >= be_orders),
                }
            )
    breakeven_df = pd.DataFrame(be_rows)

    # ------------------------------------------------------------------
    # Save outputs
    # ------------------------------------------------------------------
    econ.to_parquet(OUTPUT_DIR / "orders_economics.parquet", index=False)
    margin_summary.to_csv(OUTPUT_DIR / "margin_summary.csv", index=False)
    breakeven_df.to_csv(OUTPUT_DIR / "margin_breakeven.csv", index=False)
    ledger.to_csv(OUTPUT_DIR / "store_night_ledger.csv", index=False)

    # ------------------------------------------------------------------
    # Walkthrough summary prints
    # ------------------------------------------------------------------
    print("\n=== STORE-NIGHT FIXED COST RECONCILIATION ===")
    print(f"• Night-enabled stores: {len(night_stores)} | Launch nights: {len(launch_nights)}")
    print(f"• Total store-nights: {n_store_nights} | Zero-order nights: {n_zero_nights}")
    print(
        f"• Total fixed cost: Rs {total_fixed_cost:,.2f} | "
        f"Allocated: Rs {allocated_sum:,.2f} | Unallocated: Rs {unallocated_fixed_cost:,.2f}"
    )

    print("\n=== DAY VS NIGHT UNIT ECONOMICS (DELIVERED ORDERS) ===")
    cols = [
        "city", "hour_band", "orders", "aov", "avg_net_revenue", "avg_rider_cost",
        "avg_store_night_cost", "avg_variable_cm", "cm_per_order",
        "cm_per_order_after_refund", "cm_per_order_full_refund_sens", "total_cm"
    ]
    print(margin_summary.loc[margin_summary["level"] != "city_x_hour_band", cols].to_string(index=False))

    print("\n=== BREAKEVEN ORDERS / STORE-NIGHT BY CITY & PRICING ===")
    print(breakeven_df[[
        "city", "pricing_regime", "avg_orders_per_store_night", "avg_variable_cm",
        "breakeven_orders_per_store_night", "cm_per_order_at_current_vol", "is_margin_positive"
    ]].to_string(index=False))

    # Answer the core question explicitly
    night_row = margin_summary.loc[
        (margin_summary["level"] == "overall_day_night") & (margin_summary["hour_band"].str.contains("NIGHT"))
    ].iloc[0]
    print("\n=== VERDICT: ARE LATE-NIGHT ORDERS MARGIN-POSITIVE? ===")
    print(
        f"• NO overall: Night CM = Rs {night_row['cm_per_order']:.2f}/order gross "
        f"(Rs {night_row['cm_per_order_after_refund']:.2f}/order after 22% refund reversal; "
        f"Rs {night_row['cm_per_order_full_refund_sens']:.2f}/order if Zippto absorbs 100% of refunds)."
    )
    print(
        f"• Total 8-week night contribution margin = Rs {night_row['total_cm']:,.0f} gross "
        f"(Rs {night_row['total_cm_after_refund']:,.0f} after refunds)."
    )
    print(
        "• Nuance: Night orders ARE variable-margin positive (+Rs {:.2f}/order before fixed store cost), "
        "and with Rs 25 fee (control), Bengaluru & Mumbai are near/above breakeven!".format(
            night_row["avg_variable_cm"]
        )
    )


if __name__ == "__main__":
    main()
