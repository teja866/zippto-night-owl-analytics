# M7 — AI Judgment, Verification & Mistakes Caught

This document summarizes how AI was used across the **Zippto Night Owl (v1.1)** analysis, how every calculation was independently verified, and concrete mistakes that were caught and corrected before submission.

---

## 1. Where AI Accelerated the Work
- **Data cleaning scaffolding (`src/01_clean_data.py`):** Drafted vectorized timezone parsing (`legacy_pos` ISO UTC `Z` → `Asia/Kolkata` vs `app` IST), canonical city mapping, deduplication (`app > legacy_pos`), and audit-log step tracking.
- **SQL & unit economics (`sql/m3_12_questions.sql`, `src/02_unit_economics.py`):** Authored DuckDB SQL implementing all 12 official `questions.md` definitions and the store-night fixed-cost allocation ledger.
- **Experiment & bonus modeling (`src/04_experiment.py`, `src/05_bonus_analysis.py`):** Implemented SRM chi-square test, Welch's t-tests with 95% CIs, two-proportion z-test, linear novelty-decay regression, DiD halo analysis, and OLS demand forecast with 95% prediction intervals.
- **Presentation (`streamlit/app.py`, `src/06_generate_cfo_pdf.py`):** Built the responsive dark-mode Streamlit dashboard and strictly 1-page A4 CFO memo PDF, plus automated headless `AppTest` and live Chrome layout audits.

---

## 2. How Every Number Was Independently Verified
1. **Inline Pipeline Assertions:**
   - `0` unparseable timestamps (`NaT`), `0` unmapped cities, `0` order-vs-store city mismatches, `0` orphaned foreign keys (`stores`, `customers`, `riders`, `experiment_assignment`).
   - `order_id.is_unique == True` after removing test orders (`917`) and duplicates (`3,685`).
   - Fixed-cost reconciliation: `16 night-enabled stores × 56 launch nights = 896 store-nights × ₹2,300 = ₹20,60,800.00` exact (`0` zero-order nights, `₹0.00` unallocated).
2. **Dual-Engine Cross-Check (pandas vs DuckDB SQL):**
   - Night CM/order: `src/02_unit_economics.py` (pandas) **`−₹21.52`** == `sql/m3_12_questions.sql` Q06 (DuckDB) **`−₹21.52`**.
   - Total night CM: pandas **`−₹631,513.43`** == DuckDB **`−₹631,513.43`**.
   - Most negative night city: **`Hyderabad (−₹52.14/order)`** verified in both engines.
3. **Intent-to-Treat & Statistical Checks:**
   - Full randomized user denominator verified (`20,902 + 21,098 = 42,000`).
   - Checked both order-level AOV (`p = 0.707`) and cluster-safe user-mean AOV (`p = 0.884`).
   - Visually inspected `docs/cfo_memo_and_report.pdf` (`pages == 1` asserted in code) and all 7 Streamlit pages (`AppTest`: `0` exceptions, `0` errors, `0` warnings).

---

## 3. Concrete AI Mistakes & Data Traps Caught and Fixed

| # | Issue Caught | Impact if Uncaught | Exact Fix Applied |
|---|---|---|---|
| 1 | **6-hour refund timestamp lag trap** | Naive bucketing of `REFUNDED` (`-R`) rows by their own `created_at` hour shifted **1,357 night-order refunds** into `06:00–09:59 IST`, understating night refund rate & net GMV. | Linked every `-R` row back to its parent `DELIVERED` order via `base_order_id` (`src/01_clean_data.py`), yielding true since-launch refund rates (**2.72%** Night vs **1.81%** Day of GMV). |
| 2 | **Duplicate-count discrepancy (`3,685` vs `3,691` quoted)** | Reporting an unverified figure (`3,691`) would fail reconciliation against `m1_audit_log.csv`. | Re-checked programmatically on `v1.1` raw data: **`340,249` raw − `917` test = `339,332` rows; `335,647` unique `order_id` → exact `3,685` duplicate rows removed** (`3,702` raw duplicates incl. `17` test duplicates). |
| 3 | **SUTVA spillover in order-level allocated CM** | Comparing allocated CM between `free_delivery` and `control` lets extra free-delivery orders dilute `control`'s shared `₹2,300` store-night cost. | Added and highlighted **Variable CM (before fixed cost)** (`₹61.99 → ₹37.26/order`, `−39.9%`) as the clean causal metric in `src/04_experiment.py` and the CFO memo. |
| 4 | **Misleading `%` sign on negative margins** | `diff / control_mean` printed `+295.84%` when allocated CM worsened from `−₹8.31` to `−₹32.91`. | Relabeled negative-base comparisons in `streamlit/app.py` explicitly as absolute drops (**`−₹24.60 (wider loss)`**). |
| 5 | **Pre-launch vs since-launch Day CM & store-night grid** | Multiplying `16` stores by all `113` calendar dates instead of `56` launch nights would double-count **`₹20.61 L`** of fixed store cost; mixing pre-launch Day CM (`+₹97.33`) with `questions.md`'s since-launch definition (`+₹97.17`) slightly shifts Q06. | Locked `store_night_ledger.csv` strictly to `2026-09-28 → 2026-11-22` (`56` nights) and aligned `sql/m3_12_questions.sql` Q06 to **`is_launch_period`** (`Day CM = +₹97.17/order`). |
| 6 | **Excel-reformatted `v1` vs untouched `v1.1` date formats** | `v1` CSV had `DD-MM-YYYY HH:MM` (no seconds) and `FALSE` booleans, breaking strict ISO parsing on `v1.1` (`YYYY-MM-DD HH:MM:SS`). | Updated `src/01_clean_data.py` and `src/04_experiment.py` to auto-detect and parse both `v1.1` native ISO timestamps and `DD-MM-YYYY` cleanly (`0 NaT`). |
| 7 | **Minor randomization balance nuance** | Claiming "all balance checks passed" would hide small statistical imbalances in `tenure_days` (`p = 0.0088`, 3 days) and `pre_active` (`p = 0.0017`, +1.0 pp). | Surfaced both checks transparently alongside balanced pre-launch orders, GMV, and CM (`p > 0.48`), recommending CUPED adjustment in future tests. |

---

## 4. Known Limitations
- **Observational DiD halo (`src/05_bonus_analysis.py`):** Compares self-selected night adopters against non-adopters, so `−0.053` day orders/user (`p = 0.089`) is associational rather than causal (experiment-level day spillover is null: `+0.95%, p = 0.275`).
- **4-week demand forecast:** Fit on settled Weeks 3–8 (`MAPE 2.95%`); assumes the blended fee mix continues and should be re-run weekly once free delivery ends.
- **No supplier recovery data:** Base refund adjustment applies the `22%` goods margin reversal; we also report a `100%` refund-absorption stress test (**`−₹34.44/order`**).
