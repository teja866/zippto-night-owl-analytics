"""
M4 — Experiment Readout: `free_delivery` vs `control` (Night Owl).

What this script does (and why):
1. Loads ALL 42,000 randomized customers (Intent-to-Treat denominator) and
   `data/processed/orders_economics.parquet`.
2. Checks experiment integrity BEFORE trusting any lift:
   - Sample Ratio Mismatch (SRM) chi-square test vs 50/50 split.
   - Randomization / covariate balance on city, signup tenure, and pre-launch
     (2026-08-03 to 2026-09-27) orders, GMV, AOV, and CM per customer.
3. Measures treatment effects with p-values and 95% confidence intervals:
   - Night conversion rate (two-proportion z-test)
   - Night frequency (orders per assigned user, and per active night buyer)
   - Night AOV (order-level & customer-level sensitivity)
   - Night variable CM & allocated CM (both gross and refund-adjusted)
   - Note on SUTVA: because fixed store-night cost (Rs 2,300) is shared across
     BOTH groups inside the same store-nights, variable CM is the cleaner causal metric.
4. Tests for a **novelty effect** across launch weeks 1-8 (lift decay & slope test).
5. Exports CSVs for the dashboard and CFO memo:
   - `data/processed/experiment_balance.csv`
   - `data/processed/experiment_summary.csv`
   - `data/processed/experiment_weekly.csv`
   - `data/processed/experiment_city.csv`

Usage:
    python src/04_experiment.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
DEFAULT_EXTERNAL_DATA = Path(r"D:\Users\Teja\Downloads\zippto_night_owl_v1")
LAUNCH_DATE = pd.Timestamp("2026-09-28")


def resolve_data_dir() -> Path:
    env_dir = os.environ.get("ZIPPTO_DATA_DIR")
    for path in [Path(env_dir) if env_dir else None, RAW_DATA_DIR, REPO_ROOT / "data", DEFAULT_EXTERNAL_DATA]:
        if path and (path / "customers.csv").exists():
            return path
    raise FileNotFoundError("Could not find customers.csv / experiment_assignment.csv.")


def welch_test(
    metric: str,
    ctrl: np.ndarray,
    treat: np.ndarray,
    unit: str = "continuous",
) -> dict:
    """Welch's two-sample t-test (unequal variance) with 95% CI for diff (treat - ctrl)."""
    c = np.asarray(ctrl, dtype=float)
    t = np.asarray(treat, dtype=float)
    n_c, n_t = len(c), len(t)
    m_c, m_t = float(np.mean(c)), float(np.mean(t))
    v_c, v_t = float(np.var(c, ddof=1)), float(np.var(t, ddof=1))

    diff = m_t - m_c
    se = np.sqrt(v_c / n_c + v_t / n_t)
    # Welch-Satterthwaite degrees of freedom
    df = (v_c / n_c + v_t / n_t) ** 2 / (
        (v_c / n_c) ** 2 / (n_c - 1) + (v_t / n_t) ** 2 / (n_t - 1)
    )
    t_stat = diff / se if se > 0 else 0.0
    p_val = float(2 * stats.t.sf(abs(t_stat), df))
    crit = float(stats.t.ppf(0.975, df))
    ci_low, ci_high = diff - crit * se, diff + crit * se
    rel_lift_pct = (100.0 * diff / m_c) if m_c != 0 else np.nan

    return {
        "metric": metric,
        "unit": unit,
        "n_control": n_c,
        "n_free_delivery": n_t,
        "control_mean": round(m_c, 4),
        "free_delivery_mean": round(m_t, 4),
        "diff": round(diff, 4),
        "rel_lift_pct": round(rel_lift_pct, 2) if np.isfinite(rel_lift_pct) else np.nan,
        "ci_95_low": round(ci_low, 4),
        "ci_95_high": round(ci_high, 4),
        "p_value": p_val,
        "significant_5pct": bool(p_val < 0.05),
    }


def proportion_z_test(metric: str, succ_c: int, n_c: int, succ_t: int, n_t: int) -> dict:
    """Two-proportion z-test with unpooled Wald 95% CI for diff (treat - ctrl)."""
    p_c = succ_c / n_c
    p_t = succ_t / n_t
    diff = p_t - p_c
    p_pool = (succ_c + succ_t) / (n_c + n_t)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z_stat = diff / se_pool if se_pool > 0 else 0.0
    p_val = float(2 * stats.norm.sf(abs(z_stat)))

    se_unpooled = np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    ci_low, ci_high = diff - 1.96 * se_unpooled, diff + 1.96 * se_unpooled
    rel_lift_pct = (100.0 * diff / p_c) if p_c != 0 else np.nan

    return {
        "metric": metric,
        "unit": "proportion",
        "n_control": n_c,
        "n_free_delivery": n_t,
        "control_mean": round(p_c, 5),
        "free_delivery_mean": round(p_t, 5),
        "diff": round(diff, 5),
        "rel_lift_pct": round(rel_lift_pct, 2),
        "ci_95_low": round(ci_low, 5),
        "ci_95_high": round(ci_high, 5),
        "p_value": p_val,
        "significant_5pct": bool(p_val < 0.05),
    }


def main() -> None:
    data_dir = resolve_data_dir()
    customers = pd.read_csv(data_dir / "customers.csv")
    exp = pd.read_csv(data_dir / "experiment_assignment.csv")
    econ = pd.read_parquet(OUTPUT_DIR / "orders_economics.parquet")

    # Master Intent-to-Treat table: ALL 42,000 randomized customers
    users = customers.merge(exp, on="customer_id", how="inner")
    assert len(users) == 42000, f"Expected 42,000 randomized users, got {len(users)}"
    # Support both native v1.1 ISO (`YYYY-MM-DD`) and Excel-reformatted v1 (`DD-MM-YYYY`)
    if users["signup_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}").all():
        users["signup_dt"] = pd.to_datetime(users["signup_date"], format="%Y-%m-%d")
    else:
        users["signup_dt"] = pd.to_datetime(users["signup_date"], format="%d-%m-%Y")
    users["tenure_days"] = (LAUNCH_DATE - users["signup_dt"]).dt.days

    deliv = econ.loc[econ["is_delivered"]].copy()

    # Pre-launch (2026-08-03 to 2026-09-27) user aggregates for balance check
    pre = deliv.loc[~deliv["is_launch_period"]]
    pre_u = (
        pre.groupby("customer_id", as_index=False)
        .agg(
            pre_orders=("order_id", "count"),
            pre_gmv=("gmv", "sum"),
            pre_cm=("contribution_margin", "sum"),
        )
    )
    users = users.merge(pre_u, on="customer_id", how="left")
    for c in ["pre_orders", "pre_gmv", "pre_cm"]:
        users[c] = users[c].fillna(0.0)
    users["pre_active"] = (users["pre_orders"] > 0).astype(int)

    # Post-launch NIGHT user aggregates
    post_night = deliv.loc[deliv["is_launch_period"] & deliv["is_night"]]
    pn_u = (
        post_night.groupby("customer_id", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_var_cm=("variable_cm", "sum"),
            night_cm=("contribution_margin", "sum"),
            night_cm_ref=("contribution_margin_after_refund", "sum"),
            night_fee=("delivery_fee", "sum"),
        )
    )
    # Post-launch DAY user aggregates (for cannibalization/halo quick check)
    post_day = deliv.loc[deliv["is_launch_period"] & (~deliv["is_night"])]
    pd_u = (
        post_day.groupby("customer_id", as_index=False)
        .agg(
            day_orders_post=("order_id", "count"),
            day_gmv_post=("gmv", "sum"),
            day_cm_post=("contribution_margin", "sum"),
        )
    )

    users = users.merge(pn_u, on="customer_id", how="left").merge(pd_u, on="customer_id", how="left")
    for c in [
        "night_orders", "night_gmv", "night_var_cm", "night_cm", "night_cm_ref",
        "night_fee", "day_orders_post", "day_gmv_post", "day_cm_post",
    ]:
        users[c] = users[c].fillna(0.0)
    users["converted_night"] = (users["night_orders"] > 0).astype(int)

    ctrl_u = users.loc[users["experiment_group"] == "control"]
    fd_u = users.loc[users["experiment_group"] == "free_delivery"]

    # ------------------------------------------------------------------
    # 1. SRM & Randomization Balance Checks
    # ------------------------------------------------------------------
    srm_stat, srm_p = stats.chisquare([len(ctrl_u), len(fd_u)], f_exp=[len(users) / 2, len(users) / 2])
    city_ct = pd.crosstab(users["city"], users["experiment_group"])
    city_chi2, city_p, _, _ = stats.chi2_contingency(city_ct)

    balance_rows = [
        {
            "check": "SRM (50/50 user split)",
            "control_value": f"{len(ctrl_u):,} ({100*len(ctrl_u)/len(users):.2f}%)",
            "free_delivery_value": f"{len(fd_u):,} ({100*len(fd_u)/len(users):.2f}%)",
            "test": "Chi-square GOF",
            "stat": round(float(srm_stat), 4),
            "p_value": round(float(srm_p), 4),
            "passed": bool(srm_p >= 0.01),
        },
        {
            "check": "City distribution balance",
            "control_value": "4 cities",
            "free_delivery_value": "4 cities",
            "test": "Chi-square independence",
            "stat": round(float(city_chi2), 4),
            "p_value": round(float(city_p), 4),
            "passed": bool(city_p >= 0.05),
        },
    ]

    for col, label in [
        ("tenure_days", "Pre-launch signup tenure (days)"),
        ("pre_active", "Pre-launch active user rate"),
        ("pre_orders", "Pre-launch orders / user"),
        ("pre_gmv", "Pre-launch GMV / user (Rs)"),
        ("pre_cm", "Pre-launch CM / user (Rs)"),
    ]:
        res = welch_test(label, ctrl_u[col], fd_u[col])
        balance_rows.append(
            {
                "check": label,
                "control_value": f"{res['control_mean']:.3f}",
                "free_delivery_value": f"{res['free_delivery_mean']:.3f}",
                "test": "Welch t-test",
                "stat": round(res["diff"], 4),
                "p_value": round(res["p_value"], 4),
                "passed": bool(res["p_value"] >= 0.05),
            }
        )
    balance_df = pd.DataFrame(balance_rows)

    # ------------------------------------------------------------------
    # 2. Primary & Secondary Treatment Effects
    # ------------------------------------------------------------------
    ctrl_o = post_night.loc[post_night["experiment_group"] == "control"]
    fd_o = post_night.loc[post_night["experiment_group"] == "free_delivery"]

    ctrl_buyers = ctrl_u.loc[ctrl_u["converted_night"] == 1]
    fd_buyers = fd_u.loc[fd_u["converted_night"] == 1]

    # Order-level user-mean AOV (avoids repeated-order clustering inflation)
    ctrl_buyer_aov = ctrl_o.groupby("customer_id")["gmv"].mean()
    fd_buyer_aov = fd_o.groupby("customer_id")["gmv"].mean()

    summary_rows = [
        proportion_z_test(
            "Night conversion rate (ITT, all 42k users)",
            int(ctrl_u["converted_night"].sum()),
            len(ctrl_u),
            int(fd_u["converted_night"].sum()),
            len(fd_u),
        ),
        welch_test("Night orders / assigned user (ITT)", ctrl_u["night_orders"], fd_u["night_orders"], "orders/user"),
        welch_test("Night orders / active night buyer", ctrl_buyers["night_orders"], fd_buyers["night_orders"], "orders/buyer"),
        welch_test("Night AOV (order-level, Rs)", ctrl_o["gmv"], fd_o["gmv"], "INR/order"),
        welch_test("Night AOV (user-mean cluster-safe, Rs)", ctrl_buyer_aov, fd_buyer_aov, "INR/buyer"),
        welch_test("Night GMV / assigned user (ITT, Rs)", ctrl_u["night_gmv"], fd_u["night_gmv"], "INR/user"),
        welch_test("Night Variable CM / order (before fixed, Rs)", ctrl_o["variable_cm"], fd_o["variable_cm"], "INR/order"),
        welch_test("Night Variable CM / assigned user (ITT, Rs)", ctrl_u["night_var_cm"], fd_u["night_var_cm"], "INR/user"),
        welch_test("Night Allocated CM / order (Rs)*", ctrl_o["contribution_margin"], fd_o["contribution_margin"], "INR/order"),
        welch_test("Night Allocated CM / assigned user (ITT, Rs)*", ctrl_u["night_cm"], fd_u["night_cm"], "INR/user"),
        welch_test("Night CM after refund / order (Rs)*", ctrl_o["contribution_margin_after_refund"], fd_o["contribution_margin_after_refund"], "INR/order"),
        welch_test("Post-launch DAY orders / assigned user (spillover)", ctrl_u["day_orders_post"], fd_u["day_orders_post"], "orders/user"),
        welch_test("Post-launch DAY CM / assigned user (spillover, Rs)", ctrl_u["day_cm_post"], fd_u["day_cm_post"], "INR/user"),
    ]
    summary_df = pd.DataFrame(summary_rows)

    # ------------------------------------------------------------------
    # 3. Novelty Effect Analysis Across Launch Weeks 1-8
    # ------------------------------------------------------------------
    weekly_rows: list[dict] = []
    n_c_tot, n_t_tot = len(ctrl_u), len(fd_u)

    for wk in range(1, 9):
        wk_df = post_night.loc[post_night["exp_week"] == wk]
        wk_start = wk_df["date_ist"].min()

        c_cnt = wk_df.loc[wk_df["experiment_group"] == "control"].groupby("customer_id")["order_id"].count()
        t_cnt = wk_df.loc[wk_df["experiment_group"] == "free_delivery"].groupby("customer_id")["order_id"].count()

        # Align to full ITT denominator
        c_vec = np.zeros(n_c_tot)
        c_vec[: len(c_cnt)] = c_cnt.values
        t_vec = np.zeros(n_t_tot)
        t_vec[: len(t_cnt)] = t_cnt.values

        res = welch_test(f"Week {wk}", c_vec, t_vec, "orders/user")
        wk_c_orders = int(c_cnt.sum())
        wk_t_orders = int(t_cnt.sum())
        wk_c_vcm = float(wk_df.loc[wk_df["experiment_group"] == "control", "variable_cm"].sum())
        wk_t_vcm = float(wk_df.loc[wk_df["experiment_group"] == "free_delivery", "variable_cm"].sum())
        wk_c_cm = float(wk_df.loc[wk_df["experiment_group"] == "control", "contribution_margin"].sum())
        wk_t_cm = float(wk_df.loc[wk_df["experiment_group"] == "free_delivery", "contribution_margin"].sum())

        weekly_rows.append(
            {
                "exp_week": wk,
                "week_start": wk_start,
                "control_orders": wk_c_orders,
                "free_delivery_orders": wk_t_orders,
                "control_active_users": int(len(c_cnt)),
                "free_delivery_active_users": int(len(t_cnt)),
                "control_orders_per_user": res["control_mean"],
                "free_delivery_orders_per_user": res["free_delivery_mean"],
                "rel_lift_pct": res["rel_lift_pct"],
                "ci_95_low_pct": round(100.0 * res["ci_95_low"] / res["control_mean"], 2),
                "ci_95_high_pct": round(100.0 * res["ci_95_high"] / res["control_mean"], 2),
                "p_value": res["p_value"],
                "significant_5pct": res["significant_5pct"],
                "control_var_cm_total": round(wk_c_vcm, 0),
                "free_delivery_var_cm_total": round(wk_t_vcm, 0),
                "control_cm_total": round(wk_c_cm, 0),
                "free_delivery_cm_total": round(wk_t_cm, 0),
            }
        )
    weekly_df = pd.DataFrame(weekly_rows)

    # Linear regression of weekly relative lift (%) on exp_week (novelty decay test)
    slope, intercept, r_val, slope_p, std_err = stats.linregress(
        weekly_df["exp_week"], weekly_df["rel_lift_pct"]
    )
    # Also directly compare Early (Wk 1-2) vs Late (Wk 7-8) orders per user lift
    early_lift = weekly_df.loc[weekly_df["exp_week"].isin([1, 2]), "rel_lift_pct"].mean()
    late_lift = weekly_df.loc[weekly_df["exp_week"].isin([7, 8]), "rel_lift_pct"].mean()

    # ------------------------------------------------------------------
    # 4. City-Level Heterogeneous Treatment Effect
    # ------------------------------------------------------------------
    city_rows: list[dict] = []
    for city in sorted(users["city"].unique()):
        cu = users.loc[(users["city"] == city) & (users["experiment_group"] == "control")]
        tu = users.loc[(users["city"] == city) & (users["experiment_group"] == "free_delivery")]
        r_ord = welch_test(f"{city} orders/user", cu["night_orders"], tu["night_orders"])
        r_vcm = welch_test(f"{city} var_cm/user", cu["night_var_cm"], tu["night_var_cm"])
        city_rows.append(
            {
                "city": city,
                "n_control": len(cu),
                "n_free_delivery": len(tu),
                "control_orders_total": int(cu["night_orders"].sum()),
                "free_delivery_orders_total": int(tu["night_orders"].sum()),
                "orders_lift_pct": r_ord["rel_lift_pct"],
                "orders_p_value": round(r_ord["p_value"], 4),
                "control_var_cm_total": round(float(cu["night_var_cm"].sum()), 0),
                "free_delivery_var_cm_total": round(float(tu["night_var_cm"].sum()), 0),
                "var_cm_diff_per_user": r_vcm["diff"],
                "var_cm_p_value": round(r_vcm["p_value"], 4),
            }
        )
    city_df = pd.DataFrame(city_rows)

    # ------------------------------------------------------------------
    # Save outputs
    # ------------------------------------------------------------------
    balance_df.to_csv(OUTPUT_DIR / "experiment_balance.csv", index=False)
    summary_df.to_csv(OUTPUT_DIR / "experiment_summary.csv", index=False)
    weekly_df.to_csv(OUTPUT_DIR / "experiment_weekly.csv", index=False)
    city_df.to_csv(OUTPUT_DIR / "experiment_city.csv", index=False)

    # ------------------------------------------------------------------
    # Walkthrough prints
    # ------------------------------------------------------------------
    print("\n=== M4: SRM & RANDOMIZATION BALANCE CHECKS ===")
    print(balance_df.to_string(index=False))

    print("\n=== M4: PRIMARY & SECONDARY TREATMENT EFFECTS ===")
    print(
        summary_df[
            ["metric", "control_mean", "free_delivery_mean", "rel_lift_pct", "ci_95_low", "ci_95_high", "p_value", "significant_5pct"]
        ].to_string(index=False)
    )

    print("\n=== M4: WEEKLY NOVELTY EFFECT TEST ===")
    print(
        weekly_df[
            ["exp_week", "week_start", "control_orders", "free_delivery_orders", "rel_lift_pct", "ci_95_low_pct", "ci_95_high_pct", "p_value"]
        ].to_string(index=False)
    )
    print(
        f"\n• Novelty decay slope: {slope:.2f} pp/week (R^2={r_val**2:.3f}, p={slope_p:.4f}) "
        f"| Early (Wk 1-2) avg lift: {early_lift:+.1f}% -> Late (Wk 7-8) avg lift: {late_lift:+.1f}%"
    )

    print("\n=== M4: CITY-LEVEL EXPERIMENT SUMMARY ===")
    print(city_df.to_string(index=False))

    print("\n*SUTVA Caveat: Allocated CM divides shared store-night fixed cost across both arms;")
    print(" use Variable CM (and per-user totals) for uncontaminated causal comparison.")


if __name__ == "__main__":
    main()
