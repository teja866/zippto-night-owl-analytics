# Zippto Night Owl Analytics — Milestones 1–4 (M1 + M2 + M3 + M4)

Clean, modular, walkthrough-ready Python + DuckDB analytics pipeline for **Zippto Night Owl** (`00:00–03:59 IST`), **Dataset `v1.1`** (`2026-08-03 → 2026-11-22 IST`, launch `2026-09-28`).

> **Current Push Scope:** **M1 (Data Quality)**, **M2 (Unit Economics)**, **M3 (12 Official DuckDB SQL Questions)**, and **M4 (Free Delivery A/B Experiment & Novelty Decay Readout)**. Raw CSVs in `data/` are excluded via `.gitignore`.

![Zippto Night Owl — M3 SQL & M4 A/B Experiment Summary](docs/sample_m3_m4_summary.png)

---

## Executive Headline (So Far)
> **Do NOT roll out Free Night Delivery.** Keep Night Owl selective with a **₹25 delivery fee**:
> - Blended night CM is **`−₹21.52/order`** vs Day **`+₹97.17/order`** since launch — driven by `₹2,300/store-night` fixed cost (variable CM is **`+₹48.71/order`**).
> - At the **₹25 control fee**, **Bengaluru (`+₹10.67/ord`)** and **Mumbai (`+₹4.52/ord`)** turn profitable, while **Hyderabad (`−₹52.14/ord` blended — worst city)** and Gurugram need hub consolidation (`4 → 2` stores).
> - Headline **`+14.85%`** free-delivery order lift decayed linearly at **`−4.26 pp/week`** (`R² = 0.81, p = 0.0022`) from **`+36.6%` (Week 1)** to **`−0.03%` (Week 8, `p = 0.994`)**, while destroying **`₹24.73/order`** in variable margin.

---

## What We Have Completed

### Step 1 — M1: Data Quality & Cleaning (`src/01_clean_data.py`)
Logs exact row counts and unique `order_id` counts before and after every fix to [`outputs/m1_audit_log.csv`](outputs/m1_audit_log.csv):
- **Mixed timezone fix (`UTC → IST`):** Converted **`102,224`** `legacy_pos` ISO UTC (`Z`) and **`238,025`** `app` IST (`YYYY-MM-DD HH:MM:SS`) timestamps to `Asia/Kolkata`, preventing **`17,710`** night-window misclassifications (`0 NaT`).
- **City standardization:** Mapped `13` raw spellings (`BLR`, `Bangalore`, `Bombay`, `Gurgaon`, `Hyd`, etc.) into 4 canonical cities (`0` mismatches vs `stores.csv`).
- **Test removal & dedup:** Removed **`917`** test orders (`GMV = ₹1.0`) and **`3,685`** duplicate rows after test filtering (preferring `app > legacy_pos`; `3,702` raw dup rows incl. `17` test dups).
- **Transparent status & refund handling:** Kept `DELIVERED` (`316,981`), `REFUNDED` (`10,005`), and `CANCELLED` (`8,661`) rows in `orders_clean.parquet`, linking every `-R` row to its parent order (`1,357` night refunds shifted **+6 hrs** into `06:00–09:59 IST`).

### Step 2 — M2: Unit Economics & Margin Analysis (`src/02_unit_economics.py`)
Using `cost_sheet.json` (`22%` goods margin, `₹7` packaging, `₹2,300/store-night`) and `cost_rider_by_hour.csv` (`₹58` night):
```text
net_revenue         = 0.22 * (gmv - discount) + delivery_fee
variable_cm         = net_revenue - rider_cost_per_order - packaging_cost
contribution_margin = variable_cm - store_night_cost_alloc
```
- Built complete **`896` store-night ledger** (`16` night-enabled stores × `56` launch nights = **`₹20,60,800.00`** exact, `0` zero-order nights, division-by-zero guard retained).
- Night CM = **`−₹21.52/ord`** gross (**`−₹24.36`** after 22% refund reversal; **`−₹34.44`** if Zippto absorbs 100% of refunds).

![Zippto Night Owl — M1 Data Quality & M2 Unit Economics Summary](docs/sample_m1_m2_summary.png)

### Step 3 — M3: 12 Official Business Questions in DuckDB SQL (`sql/m3_12_questions.sql` + `src/03_questions_12.py`)
One single SQL file acts as the **single source of truth**, aligned strictly to `questions.md` definitions (`Night = 00:00–03:59 IST`, `Since launch >= 2026-09-28 00:00 IST`, delivered orders for core metrics, linked negative refund rows, night store cost incl. zero-order nights). Exported to [`outputs/m3_answer_table.csv`](outputs/m3_answer_table.csv):

| ID | Metric / Question | Verified Answer |
|---|---|---|
| **Q01** | Delivered orders (all 16 weeks) | **`316,981`** |
| **Q02** | Net GMV ranking since launch | **#1 Bengaluru (`₹3.21 Cr`), #2 Mumbai (`₹2.92 Cr`), #3 Gurugram (`₹1.70 Cr`), #4 Hyderabad (`₹1.68 Cr`)** |
| **Q03** | Night order share since launch | **`16.89%`** (`29,343 / 173,726`) |
| **Q04** | AOV since launch | **Night `₹475.08` \| Day `₹575.30`** |
| **Q05** | On-time % since launch | **Night `80.31%`** (`15m` SLA) \| **Day `66.58%`** (`10m` SLA) |
| **Q06** | Contribution margin / order since launch | **Night `−₹21.52` \| Day `+₹97.17`** |
| **Q07** | Most negative night CM city | **`Hyderabad` (`−₹52.14/order`)** |
| **Q08** | Night repeat rate (2+ orders) | **`85.72%`** (`7,687 / 8,968`) |
| **Q09** | Refund rate (% of gross GMV) | **Night `2.72%` \| Day `1.81%`** |
| **Q10** | Duplicate rows removed (after test filter) | **`3,685`** *(`3,702` raw incl. `17` test dups)* |
| **Q11** | Raw UTC timestamp rows | **`102,224`** (`30.04%`) |
| **Q12** | Experiment night orders/user lift | **`+14.85%`** (`0.7467` vs `0.6501`) |

### Step 4 — M4: Free Delivery A/B Experiment Readout (`src/04_experiment.py`)
Evaluated across all **`42,000` randomized customers (Intent-to-Treat)** (`20,902` control vs `21,098` free_delivery):
- **Integrity checks ([`outputs/experiment_balance.csv`](outputs/experiment_balance.csv)):** SRM **PASS** (`p = 0.339`), city balance **PASS** (`p = 0.493`), pre-launch orders/GMV/CM balanced (`p > 0.48`). *Honest nuance:* `tenure_days` (`p = 0.009`, 3d) and `pre_active` (`p = 0.002`, +1.0 pp) show tiny statistical differences.
- **Treatment effects ([`outputs/experiment_summary.csv`](outputs/experiment_summary.csv)):**
  - Night conversion: `21.53%` vs `21.18%` (`+1.67%`, `p = 0.377`, **NS** — zero new-adopter lift!)
  - Night AOV: `₹475.54` vs `₹474.54` (`+0.21%`, `p = 0.707`, **NS** — zero basket lift!)
  - **SUTVA-clean Variable CM / order:** **`₹37.26` vs `₹61.99`** (**`−₹24.73/ord, −39.9%, p ≈ 0`**) — literally gave away the ₹25 delivery fee!
  - Day-order spillover: `+0.95%` (`p = 0.275`, **NS**).
- **Novelty decay test ([`outputs/experiment_weekly.csv`](outputs/experiment_weekly.csv)):** Linear slope **`−4.26 pp/week`** (`R² = 0.814, p = 0.0022`):
  - Wk 1 **`+36.6%`** → Wk 2 **`+27.2%`** → Wk 3 **`+12.1%`** → Wk 4 **`+14.4%`** → Wk 5 **`+10.2%`** → Wk 6 **`+12.5%`** → Wk 7 **`+7.5%` (NS)** → Wk 8 **`−0.03%` (`p = 0.994`)**.

---

## Repository Contents (M1–M4 Pushed)

```text
zippto-night-owl-analytics/
├── .gitignore                        # Excludes raw data/ CSVs
├── README.md                         # Project summary & M1–M4 results
├── requirements.txt                  # Python dependencies
├── docs/
│   ├── sample_m1_m2_summary.png      # M1 & M2 visual summary
│   └── sample_m3_m4_summary.png      # M3 & M4 visual summary
├── sql/
│   └── m3_12_questions.sql           # Single source of truth (DuckDB SQL)
├── src/
│   ├── 01_clean_data.py              # M1 — Data cleaning & audit pipeline
│   ├── 02_unit_economics.py          # M2 — Unit economics, ledger & breakeven
│   ├── 03_questions_12.py            # M3 — Runs sql/m3_12_questions.sql
│   └── 04_experiment.py              # M4 — SRM, balance, Welch/z-tests & novelty
└── outputs/
    ├── m1_audit_log.csv              # M1 step-by-step audit log
    ├── orders_clean.parquet          # M1 clean unique orders
    ├── orders_economics.parquet      # M2 order-level unit economics
    ├── margin_summary.csv            # M2 CM/order by city & hour band
    ├── margin_breakeven.csv          # M2 breakeven by city & fee regime
    ├── store_night_ledger.csv        # M2 896 store-night fixed cost ledger
    ├── m3_answer_table.csv           # M3 official answer table (questions.md)
    ├── questions_12_answers.csv      # M3 compact summary table
    ├── questions_12_detail.json      # M3 full SQL text & result rows
    ├── experiment_balance.csv        # M4 SRM & balance checks
    ├── experiment_summary.csv        # M4 ITT treatment effects & 95% CIs
    ├── experiment_weekly.csv         # M4 weekly novelty decay series
    └── experiment_city.csv           # M4 city-level experiment summary
```

## How to Reproduce Locally

1. Place raw `v1.1` files inside `data/` (excluded from Git via `.gitignore`).
2. Run M1–M4:

```bash
pip install -r requirements.txt
python src/01_clean_data.py
python src/02_unit_economics.py
python src/03_questions_12.py
python src/04_experiment.py
```

---

## Next Milestones (Upcoming Pushes)
- **M5:** Live Obsidian & Crimson Streamlit dashboard (`app.py`)
- **M6:** Strictly 1-page executive CFO Memo PDF
- **M7:** AI judgment, verification & mistakes-caught log
- **Bonus:** Day-order halo DiD, 4-week OLS demand forecast & safe read-only SQL tab
