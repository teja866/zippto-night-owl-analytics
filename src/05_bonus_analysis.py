"""
Bonus Analysis (+30 pts):
1. Day-order halo / cannibalization check (Difference-in-Differences: Night users vs Non-Night users,
   Pre-launch 8 weeks vs Post-launch 8 weeks).
2. 4-week (28-day) Night Owl demand forecast (transparent trend + day-of-week OLS model
   fit on post-launch settled weeks 3-8 to avoid Week 1-2 novelty bias, with 95% PI).

Outputs:
- `data/processed/bonus_halo.csv`
- `data/processed/bonus_halo_weekly.csv`
- `data/processed/bonus_forecast.csv`
- `data/processed/bonus_forecast_meta.json`

Usage:
    python src/05_bonus_analysis.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
DEFAULT_EXTERNAL_DATA = Path(r"D:\Users\Teja\Downloads\zippto_night_owl_v1")


def resolve_data_dir() -> Path:
    env_dir = os.environ.get("ZIPPTO_DATA_DIR")
    for path in [Path(env_dir) if env_dir else None, RAW_DATA_DIR, REPO_ROOT / "data", DEFAULT_EXTERNAL_DATA]:
        if path and (path / "customers.csv").exists():
            return path
    raise FileNotFoundError("Could not find customers.csv.")


def run_halo_analysis(econ: pd.DataFrame, customers: pd.DataFrame) -> None:
    """Compare DAY order changes (post - pre) for night adopters vs non-adopters (DiD)."""
    deliv = econ.loc[econ["is_delivered"]].copy()

    # Identify Night Owl adopters (>=1 delivered night order during launch window)
    night_users = set(deliv.loc[deliv["is_night"], "customer_id"].unique())

    base = customers[["customer_id", "city"]].drop_duplicates().copy()
    base["is_night_user"] = base["customer_id"].isin(night_users)

    # Pre-launch & post-launch DAY orders per customer
    day = deliv.loc[~deliv["is_night"]]
    pre_day = (
        day.loc[~day["is_launch_period"]]
        .groupby("customer_id", as_index=False)
        .agg(pre_day_orders=("order_id", "count"), pre_day_gmv=("gmv", "sum"), pre_day_cm=("contribution_margin", "sum"))
    )
    post_day = (
        day.loc[day["is_launch_period"]]
        .groupby("customer_id", as_index=False)
        .agg(post_day_orders=("order_id", "count"), post_day_gmv=("gmv", "sum"), post_day_cm=("contribution_margin", "sum"))
    )

    df = base.merge(pre_day, on="customer_id", how="left").merge(post_day, on="customer_id", how="left")
    for col in ["pre_day_orders", "pre_day_gmv", "pre_day_cm", "post_day_orders", "post_day_gmv", "post_day_cm"]:
        df[col] = df[col].fillna(0.0)

    df["delta_day_orders"] = df["post_day_orders"] - df["pre_day_orders"]
    df["delta_day_gmv"] = df["post_day_gmv"] - df["pre_day_gmv"]
    df["delta_day_cm"] = df["post_day_cm"] - df["pre_day_cm"]

    n_u = df.loc[df["is_night_user"]]
    non_u = df.loc[~df["is_night_user"]]

    rows = []
    for metric, pre_c, post_c, delta_c in [
        ("Day orders / user (8 wks)", "pre_day_orders", "post_day_orders", "delta_day_orders"),
        ("Day GMV / user (Rs, 8 wks)", "pre_day_gmv", "post_day_gmv", "delta_day_gmv"),
        ("Day CM / user (Rs, 8 wks)", "pre_day_cm", "post_day_cm", "delta_day_cm"),
    ]:
        did = float(n_u[delta_c].mean() - non_u[delta_c].mean())
        t_stat, p_val = stats.ttest_ind(n_u[delta_c], non_u[delta_c], equal_var=False)
        se = np.sqrt(n_u[delta_c].var(ddof=1) / len(n_u) + non_u[delta_c].var(ddof=1) / len(non_u))
        rows.append(
            {
                "metric": metric,
                "night_users_n": len(n_u),
                "non_night_users_n": len(non_u),
                "night_user_pre": round(float(n_u[pre_c].mean()), 3),
                "night_user_post": round(float(n_u[post_c].mean()), 3),
                "night_user_delta": round(float(n_u[delta_c].mean()), 3),
                "non_night_pre": round(float(non_u[pre_c].mean()), 3),
                "non_night_post": round(float(non_u[post_c].mean()), 3),
                "non_night_delta": round(float(non_u[delta_c].mean()), 3),
                "did_estimate": round(did, 3),
                "ci_95_low": round(did - 1.96 * se, 3),
                "ci_95_high": round(did + 1.96 * se, 3),
                "p_value": float(p_val),
                "total_incremental_or_lost": round(did * len(n_u), 0),
            }
        )

    halo_df = pd.DataFrame(rows)
    halo_df.to_csv(OUTPUT_DIR / "bonus_halo.csv", index=False)

    # Weekly day orders/user series for parallel-trends visual inspection
    day["is_night_user"] = day["customer_id"].isin(night_users)
    denom = {"Night User": len(n_u), "Non-Night User": len(non_u)}
    wk = (
        day.loc[day["week_num"].between(1, 16)]
        .groupby(["week_num", "week_start", "is_night_user"], as_index=False)
        .agg(day_orders=("order_id", "count"))
    )
    wk["segment"] = np.where(wk["is_night_user"], "Night User", "Non-Night User")
    wk["orders_per_user"] = wk.apply(lambda r: r["day_orders"] / denom[r["segment"]], axis=1)
    wk.to_csv(OUTPUT_DIR / "bonus_halo_weekly.csv", index=False)

    print("\n=== BONUS 1: DAY-ORDER HALO / CANNIBALIZATION (DiD) ===")
    print(
        halo_df[
            ["metric", "night_user_delta", "non_night_delta", "did_estimate", "p_value", "total_incremental_or_lost"]
        ].to_string(index=False)
    )
    print("Note: DiD compares self-selected night adopters vs non-adopters (associational; see parallel trends!).")


def run_forecast(econ: pd.DataFrame) -> None:
    """
    Transparent 28-day (4-week) forecast for daily Night Owl orders.
    Why fit on settled Weeks 3-8 (42 days) instead of Weeks 1-8?
    Because Weeks 1-2 included the launch + free-delivery novelty spike.
    """
    night = econ.loc[econ["is_delivered"] & econ["is_night"]].copy()
    daily = (
        night.groupby("date_ist", as_index=False)
        .agg(actual_orders=("order_id", "count"), gmv=("gmv", "sum"))
        .sort_values("date_ist")
        .reset_index(drop=True)
    )
    daily["date"] = pd.to_datetime(daily["date_ist"])
    daily["t"] = np.arange(len(daily))
    daily["dow"] = daily["date"].dt.dayofweek  # 0=Mon .. 6=Sun

    # Fit on settled regime: t >= 14 (2026-10-12 to 2026-11-22, 42 days)
    fit_df = daily.loc[daily["t"] >= 14].copy()

    # Design matrix: intercept + linear time trend + 6 day-of-week dummies (Mon baseline)
    def make_X(t_vals: np.ndarray, dow_vals: np.ndarray) -> np.ndarray:
        cols = [np.ones_like(t_vals, dtype=float), t_vals.astype(float)]
        for d in range(1, 7):
            cols.append((dow_vals == d).astype(float))
        return np.column_stack(cols)

    X_fit = make_X(fit_df["t"].values, fit_df["dow"].values)
    y_fit = fit_df["actual_orders"].values.astype(float)

    beta, _, _, _ = np.linalg.lstsq(X_fit, y_fit, rcond=None)
    resid = y_fit - X_fit @ beta
    n, p = X_fit.shape
    dof = n - p
    s2 = float(np.sum(resid ** 2) / dof)
    xtx_inv = np.linalg.inv(X_fit.T @ X_fit)
    t_crit = float(stats.t.ppf(0.975, dof))

    # Build history + 28-day forecast frame
    last_date = daily["date"].max()
    last_t = int(daily["t"].max())
    future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=28, freq="D")
    future_t = np.arange(last_t + 1, last_t + 29)
    future_dow = future_dates.dayofweek.values

    X_fut = make_X(future_t, future_dow)
    y_pred = X_fut @ beta
    # Exact OLS prediction variance: s^2 * (1 + x' (X'X)^-1 x)
    pred_se = np.sqrt(s2 * (1.0 + np.sum((X_fut @ xtx_inv) * X_fut, axis=1)))

    # In-sample fitted line for plotting continuity
    y_hist_fit = make_X(daily["t"].values, daily["dow"].values) @ beta
    daily["forecast_orders"] = np.round(y_hist_fit, 1)
    daily["ci_95_low"] = np.nan
    daily["ci_95_high"] = np.nan
    daily["is_forecast"] = False

    fut_df = pd.DataFrame(
        {
            "date_ist": future_dates.strftime("%Y-%m-%d"),
            "actual_orders": np.nan,
            "gmv": np.nan,
            "date": future_dates,
            "t": future_t,
            "dow": future_dow,
            "forecast_orders": np.round(y_pred, 1),
            "ci_95_low": np.round(np.maximum(y_pred - t_crit * pred_se, 0), 1),
            "ci_95_high": np.round(y_pred + t_crit * pred_se, 1),
            "is_forecast": True,
        }
    )

    out_df = pd.concat([daily, fut_df], ignore_index=True).drop(columns=["date"])
    out_df.to_csv(OUTPUT_DIR / "bonus_forecast.csv", index=False)

    # Also compute a simple flat-mean (Week 7-8) baseline check
    wk78_mean = float(daily.loc[daily["t"] >= 42, "actual_orders"].mean())
    mae_fit = float(np.mean(np.abs(resid)))
    mape_fit = float(np.mean(np.abs(resid) / y_fit) * 100)

    # Simple CM projection under two pricing assumptions (blended vs Rs 25 fee)
    # Using city-level avg variable CM from M2
    meta = {
        "model": "OLS (linear trend + day-of-week dummies) fit on settled Weeks 3-8 (42 nights)",
        "trend_orders_per_day": round(float(beta[1]), 3),
        "in_sample_mae": round(mae_fit, 1),
        "in_sample_mape_pct": round(mape_fit, 2),
        "wk7_8_avg_orders_per_night": round(wk78_mean, 1),
        "forecast_4wk_total_orders": int(round(y_pred.sum())),
        "forecast_4wk_avg_per_night": round(float(y_pred.mean()), 1),
        "forecast_4wk_ci_low_total": int(round(fut_df["ci_95_low"].sum())),
        "forecast_4wk_ci_high_total": int(round(fut_df["ci_95_high"].sum())),
        "forecast_start": future_dates[0].strftime("%Y-%m-%d"),
        "forecast_end": future_dates[-1].strftime("%Y-%m-%d"),
    }
    with open(OUTPUT_DIR / "bonus_forecast_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print("\n=== BONUS 2: 4-WEEK NIGHT DEMAND FORECAST ===")
    for k, v in meta.items():
        print(f"• {k}: {v}")


def main() -> None:
    data_dir = resolve_data_dir()
    econ = pd.read_parquet(OUTPUT_DIR / "orders_economics.parquet")
    customers = pd.read_csv(data_dir / "customers.csv")
    run_halo_analysis(econ, customers)
    run_forecast(econ)


if __name__ == "__main__":
    main()
