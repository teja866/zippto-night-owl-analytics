# Zippto Night Owl Analytics — Complete Round 2 Submission (`v1.1`)

End-to-end profitability, data quality, official DuckDB SQL answers (`questions.md`), A/B experiment readout, **4-page executive report PDF (Page 1 = strictly 1-page CFO memo)**, M7 AI judgment log, Bonus analyses, and live dark-mode **Streamlit** dashboard for **Zippto Night Owl** (`00:00–03:59 IST`, Dataset **`v1.1`**, `2026-08-03 → 2026-11-22 IST`, launch `2026-09-28`).

[![Live Streamlit Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20Cloud-E50914?style=for-the-badge&logo=streamlit&logoColor=white)](https://zippto-night-owl-analytics-5kapqj6enz9ibzahpvl9u3.streamlit.app/)
[![Public Report PDF](https://img.shields.io/badge/Report%20PDF-4--Page%20Memo%20%26%20Q01--Q12-0F172A?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)](https://github.com/teja866/zippto-night-owl-analytics/blob/main/docs/cfo_memo_and_report.pdf)

**Author:** `B V B S N D S GNANA TEJA` · GitHub: [`@teja866`](https://github.com/teja866)

> **Executive Verdict:** **Do NOT roll out Free Night Delivery.** Keep Night Owl selective with a **₹25 delivery fee**:
> - Blended night CM is **`−₹21.52/order`** vs Day **`+₹97.17/order`** since launch — driven by `₹2,300/store-night` fixed cost (variable CM is **`+₹48.71/order`** before fixed store cost).
> - At the **₹25 control fee**, **Bengaluru (`+₹10.67/ord`)** and **Mumbai (`+₹4.52/ord`)** turn profitable, while **Hyderabad (`−₹52.14/ord` blended — worst city)** and Gurugram need hub consolidation (`4 → 2` stores).
> - Headline **`+14.85%`** free-delivery order lift decayed linearly at **`−4.26 pp/week`** (`R² = 0.81, p = 0.0022`) from **`+36.6%` (Week 1)** to **`−0.03%` (Week 8, `p = 0.994`)**, while destroying **`₹24.73/order`** in variable margin.

![Zippto Night Owl — Live Dashboard Overview](docs/screenshots/01_overview.png)

---

## Problem Statement & Official Resources

**Zippto**, a 10-minute grocery app, launched midnight-to-4 AM (`00:00–03:59 IST`) delivery across 4 cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) 8 weeks ago and waived the delivery fee for a random half of users. The CFO thinks nights burn cash; Growth says they build a habit. This repository settles the question end-to-end with cleaned data, DuckDB SQL, unit economics, an A/B experiment readout, a strictly 1-page CFO memo PDF, and a live login-free Streamlit dashboard.

- **Live Dashboard (Public, No Login):** [Open Zippto Night Owl Dashboard](https://zippto-night-owl-analytics-5kapqj6enz9ibzahpvl9u3.streamlit.app/)
- **Official Dataset (`v1.1`, ~340k raw rows / 16 weeks):** [Download ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip)
- **Official 12 Business Questions:** [View `zippto_12_questions.txt`](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797841249760-zippto_12_questions.txt)
- **Public 4-Page Report & 1-Page CFO Memo PDF:** [`docs/cfo_memo_and_report.pdf`](docs/cfo_memo_and_report.pdf) *(Page 1 = CFO Memo, Pages 2–4 = M1/M2, Q01–Q12, M4, Bonus & M7)*
- **Single-Source SQL Queries (M3):** [`sql/m3_12_questions.sql`](sql/m3_12_questions.sql)
- **M7 AI Judgment Log:** [`docs/ai_judgment.md`](docs/ai_judgment.md)

---

## Libraries & Installation (Notebook, Colab, or Any App)

Use **Python 3.12+** (tested on Python `3.12.9`). All required packages are pinned as minimum versions in [`requirements.txt`](requirements.txt).

### One-Line Install
```bash
# Full project (pipeline + SQL + charts + PDF + Streamlit dashboard)
pip install -r requirements.txt

# Or install directly in a Jupyter Notebook / Google Colab cell
%pip install pandas>=2.2.0 numpy>=1.26.0 pyarrow>=15.0.0 duckdb>=1.0.0 scipy>=1.13.0 plotly>=5.22.0 matplotlib>=3.8.0 fpdf2>=2.7.9 streamlit>=1.36.0

# Notebook / data-analysis only (skip dashboard & PDF generation)
%pip install pandas>=2.2.0 numpy>=1.26.0 pyarrow>=15.0.0 duckdb>=1.0.0 scipy>=1.13.0 plotly>=5.22.0 matplotlib>=3.8.0
```

| Library | Version (`requirements.txt`) | Used For |
|---|---|---|
| **`pandas`** | `>=2.2.0` | Data cleaning, UTC→IST timezone parsing, joins, aggregations, unit economics |
| **`numpy`** | `>=1.26.0` | Vectorized calculations, conditional bucketing, confidence intervals |
| **`pyarrow`** | `>=15.0.0` | Fast Parquet read/write (`orders_clean.parquet`, `orders_economics.parquet`) |
| **`duckdb`** | `>=1.0.0` | In-memory SQL engine executing `sql/m3_12_questions.sql` & safe read-only chat |
| **`scipy`** | `>=1.13.0` | SRM chi-square test, Welch's t-tests, z-tests, OLS slope & p-values |
| **`streamlit`** | `>=1.36.0` | Interactive dark-mode 6-page executive dashboard (`streamlit/app.py`) |
| **`plotly`** | `>=5.22.0` | Interactive bar, donut, and trend/novelty charts in the dashboard |
| **`matplotlib`** | `>=3.8.0` | Static high-DPI charts embedded in the CFO memo PDF & summary graphics |
| **`fpdf2`** | `>=2.7.9` | Programmatic generation of strictly 1-page A4 `docs/cfo_memo_and_report.pdf` |

*(If running in Jupyter/Colab, extract the dataset into `data/raw/` or set `ZIPPTO_DATA_DIR` before running the scripts in `src/`.)*

---

## All Milestones Complete (M1–M7 + Bonus)

| Milestone | Key Files | Verified Result |
|---|---|---|
| **M1 — Data Quality** | `src/01_clean_data.py`, `data/processed/m1_audit_log.csv`, `data/processed/orders_clean.parquet` | `340,249` raw (`102,224` UTC) → `335,647` clean unique (`917` test + `3,685` dup removed, `app > legacy_pos`); `17,710` UTC→IST night fixes; `1,357` lagged night refunds linked (+6h lag). |
| **M2 — Unit Economics** | `src/02_unit_economics.py`, `data/processed/margin_summary.csv`, `data/processed/margin_breakeven.csv`, `data/processed/store_night_ledger.csv` | `896` store-nights (`16 × 56`) × `₹2,300` = **`₹20,60,800`** exact (`0` zero-order). Night CM **`−₹21.52/ord`** gross (`−₹24.36` after 22% refund reversal; `−₹34.44` if 100% absorbed). Day CM **`+₹97.17/ord`** since launch. |
| **M3 — 12 Questions (SQL)** | `sql/m3_12_questions.sql`, `src/03_questions_12.py`, `data/processed/m3_answer_table.csv` | Single-source DuckDB SQL aligned to `questions.md` (`Q01–Q12`): `316,981` delivered (16w), `16.89%` night share, `85.72%` night repeat, `2.72%` vs `1.81%` GMV refund rate, worst city **`Hyderabad (−₹52.14)`**. |
| **M4 — Experiment** | `src/04_experiment.py`, `data/processed/experiment_*.csv` | SRM PASS (`p = 0.339`). Zero conversion (`p = 0.377`) & zero AOV (`p = 0.707`) lift. **`+14.85%`** headline lift decayed **`−4.26 pp/wk`** to **`−0.03%`** (Wk 8). SUTVA-clean Variable CM dropped **`₹61.99 → ₹37.26/ord`**. |
| **M5 — Live Dashboard** | `streamlit/app.py`, `streamlit/dashboard_theme.py`, `app.py` (Cloud launcher), `.streamlit/config.toml` | Login-free dark **Obsidian + Crimson** Streamlit dashboard with fixed left navigation rail (6 pages), 4 equal KPI cards, global filters, crisp spacing, and precomputed fast reads. |
| **M6 — CFO Memo & Report** | `src/06_generate_cfo_pdf.py`, `docs/cfo_memo.md`, `docs/cfo_memo_and_report.pdf` | Visually inspected **4-page A4 PDF** (`pages=4`): **Page 1 = strictly 1-page CFO Memo**; **Pages 2–4** = M1 Audit, M2 Unit Economics, Q01–Q12 Answer Table, M4 Experiment, Bonus & M7. |
| **M7 — AI Judgment** | `docs/ai_judgment.md` | Full record of AI usage, inline assertions, pandas vs DuckDB reconciliation, and **7 concrete mistakes/data traps caught & fixed**. |
| **Bonus (+30 pts)** | `src/05_bonus_analysis.py`, `data/processed/bonus_*.csv`, `streamlit/app.py` (*Bonus & AI* tab) | **DiD Halo Check:** `−0.053` day ord/user (`p = 0.089`, no daytime halo). **4-Wk OLS Forecast** (`2026-11-23 → 2026-12-20`): **`13,766` orders** (`~492/night`, `MAPE 2.95%`). **Ask the Data:** safe read-only `SELECT`-only DuckDB SQL (`LIMIT 200`). |

---

## Live Dashboard Pages (6-Page Streamlit App)

Every screenshot below is captured directly from the live dark-mode **Obsidian + Crimson** Streamlit dashboard (`streamlit/app.py`):

### 1. Unit Economics (M2)
Hour-by-hour contribution margin, city × fee-regime comparison, and the 16-store night-enabled economics ledger.
![Unit Economics Page](docs/screenshots/02_unit_economics.png)

### 2. Official 12 Business Questions (M3 · DuckDB SQL)
All 12 `questions.md` answers in one reproducible table with an interactive DuckDB SQL & result inspector.
![12 Questions Page](docs/screenshots/03_12_questions.png)

### 3. A/B Experiment & Novelty Decay (M4)
Weekly novelty decay cliff (`+36.6%` → `−0.03%`), ITT treatment effects with 95% CIs, SRM/balance checks, and city splits.
![Experiment Page](docs/screenshots/04_experiment.png)

### 4. Data Quality & Audit Trail (M1)
Row-by-row cleaning audit log (`data/processed/m1_audit_log.csv`), clean status donut, and transparent rule summary.
![Data Quality Page](docs/screenshots/05_data_quality.png)

### 5. Bonus Analyses, M7 AI Judgment & Read-Only SQL
DiD day-order halo check, 4-week OLS night demand forecast with 95% PI, M7 mistakes caught, and safe `SELECT`-only SQL runner.
![Bonus and AI Page](docs/screenshots/06_bonus_ai.png)

<details>
<summary><b>Milestone Summary Graphics (M1–M4 Static Infographics)</b></summary>

![Zippto Night Owl — M1 Data Quality & M2 Unit Economics Summary](docs/sample_m1_m2_summary.png)

![Zippto Night Owl — M3 SQL & M4 A/B Experiment Summary](docs/sample_m3_m4_summary.png)

</details>

---

## Official M3 Answers Summary (`questions.md` — `v1.1`)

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

---

## Complete Repository Structure

```text
zippto-night-owl-analytics/
├── .gitignore                        # Ignores data/raw/ CSVs (tracks data/processed/)
├── .streamlit/
│   └── config.toml                   # Dark Obsidian + Crimson Streamlit theme (root required)
├── README.md                         # Complete submission guide (this file)
├── requirements.txt                  # Python dependencies
├── app.py                            # Thin root launcher -> streamlit/app.py (Cloud compatible)
├── data/
│   ├── raw/                          # Raw v1.1 source CSVs & JSON (gitignored locally)
│   └── processed/                    # Cleaned parquet & analysis-ready CSV/JSON tables
│       ├── orders_clean.parquet      # M1 clean unique orders (all statuses kept)
│       ├── orders_economics.parquet  # M2 order-level unit economics
│       ├── m1_audit_log.csv          # M1 audit trail
│       ├── margin_summary.csv        # M2 CM/order by city & hour band
│       ├── margin_breakeven.csv      # M2 breakeven by city & fee regime
│       ├── store_night_ledger.csv    # M2 896 store-night fixed cost ledger
│       ├── m3_answer_table.csv       # M3 official answer table (questions.md)
│       ├── questions_12_answers.csv  # M3 compact summary table
│       ├── questions_12_detail.json  # M3 full SQL text & result rows
│       ├── experiment_balance.csv    # M4 SRM & randomization balance checks
│       ├── experiment_summary.csv    # M4 ITT treatment effects & 95% CIs
│       ├── experiment_weekly.csv     # M4 weekly novelty decay series
│       ├── experiment_city.csv       # M4 city-level experiment summary
│       ├── bonus_halo.csv            # Bonus — DiD halo/cannibalization summary
│       ├── bonus_halo_weekly.csv     # Bonus — Parallel trends weekly series
│       ├── bonus_forecast.csv        # Bonus — 28-day daily forecast + 95% PI
│       └── bonus_forecast_meta.json  # Bonus — Forecast accuracy & metadata
├── sql/
│   └── m3_12_questions.sql           # M3 — Single source of truth (DuckDB SQL)
├── src/                              # Numbered Python analytics pipeline
│   ├── 01_clean_data.py              # M1 — Data cleaning & audit pipeline
│   ├── 02_unit_economics.py          # M2 — Unit economics, ledger & breakeven
│   ├── 03_questions_12.py            # M3 — Executes sql/m3_12_questions.sql
│   ├── 04_experiment.py              # M4 — SRM, balance, Welch/z-tests & novelty
│   ├── 05_bonus_analysis.py          # Bonus — DiD halo & 4-week OLS forecast
│   └── 06_generate_cfo_pdf.py        # M6 — Builds strictly 1-page PDF memo
├── streamlit/                        # Streamlit dashboard app & theme helpers
│   ├── app.py                        # M5 — 6-page Streamlit executive dashboard
│   └── dashboard_theme.py            # M5 — Modular CSS tokens & Plotly helpers
└── docs/
    ├── ai_judgment.md                # M7 — AI usage, checks & 7 mistakes caught
    ├── cfo_memo.md                   # M6 — Markdown source for 1-page memo
    ├── cfo_memo_and_report.pdf       # M6 — Strictly 1-page CFO memo PDF
    ├── sample_m1_m2_summary.png      # M1 & M2 static summary graphic
    ├── sample_m3_m4_summary.png      # M3 & M4 static summary graphic
    └── screenshots/                  # Actual live Streamlit dashboard captures
        ├── 01_overview.png
        ├── 02_unit_economics.png
        ├── 03_12_questions.png
        ├── 04_experiment.png
        ├── 05_data_quality.png
        └── 06_bonus_ai.png
```

---

## Quickstart (Reproduce Everything Locally)

1. Place the raw `v1.1` dataset files inside `data/raw/` (excluded from Git via `.gitignore`).
2. Run the full pipeline & launch the dashboard:

```bash
pip install -r requirements.txt
python src/01_clean_data.py
python src/02_unit_economics.py
python src/03_questions_12.py
python src/04_experiment.py
python src/05_bonus_analysis.py
python src/06_generate_cfo_pdf.py
streamlit run streamlit/app.py    # or: streamlit run app.py
```

---

## Deploy Permanently on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **New app** → choose **`teja866/zippto-night-owl-analytics`**, branch **`main`**, main file **`app.py`** (or **`streamlit/app.py`**).
3. Click **Deploy** — no secrets or raw CSVs needed because the app reads precomputed `data/processed/`.

---

## Evaluation Checklist Coverage (100 Core + 30 Bonus pts)

| Area | Points | Status | Where to Verify |
|---|---|---|---|
| **Data quality (M1)** | 12 | ✅ Complete | `src/01_clean_data.py`, `data/processed/m1_audit_log.csv`, *Data Quality* tab |
| **Unit economics (M2)** | 18 | ✅ Complete | `src/02_unit_economics.py`, `data/processed/margin_summary.csv`, `store_night_ledger.csv` |
| **12 questions (M3)** | 20 | ✅ Complete | `sql/m3_12_questions.sql`, `src/03_questions_12.py`, `data/processed/m3_answer_table.csv` |
| **Experiment analysis (M4)** | 20 | ✅ Complete | `src/04_experiment.py`, `data/processed/experiment_*.csv`, *Experiment* tab |
| **Dashboard (M5)** | 12 | ✅ Complete | `streamlit/app.py` (login-free, 6 pages, global filters & drill-downs) |
| **CFO memo (M6)** | 10 | ✅ Complete | `docs/cfo_memo_and_report.pdf` (Page 1 = 1-page memo; Pages 2–4 = full report) |
| **AI judgment (M7)** | 8 | ✅ Complete | `docs/ai_judgment.md` (verification + 7 concrete bugs/traps caught) |
| **Bonus analyses** | +30 | ✅ Complete | `src/05_bonus_analysis.py` (DiD halo + 4-wk OLS forecast) + safe SQL chat |

---

## Pre-Submission Summary ("What You Built, in 3 Lines")

> Built an end-to-end Zippto Night Owl profitability & A/B experiment pipeline (`v1.1`, `340,249 → 335,647` clean rows via pandas + DuckDB SQL), fixing `17,710` UTC→IST shifts, `917` test orders, `3,685` duplicates, and `1,357` lagged night refunds.
> Proved night orders lose **`−₹21.52/order`** blended (`₹2,300/store-night` fixed cost; **Hyderabad `−₹52.14` worst**), while free delivery's `+14.85%` lift decayed to **`−0.03%` by Week 8** (`−₹24.73/ord` var CM), recommending **no rollout** and a ₹25 fee in Bengaluru & Mumbai.
> Delivered a strictly 1-page CFO memo PDF, M7 AI judgment log, DiD halo & 4-week OLS forecast, safe read-only SQL runner, and a login-free dark-mode 6-page Streamlit dashboard.

---

## 20-Minute Walkthrough Cheat-Sheet

| Minute | Topic | Where to Show | Core Takeaway |
|---|---|---|---|
| 0–2 | Executive Verdict | `docs/cfo_memo_and_report.pdf` | Do NOT roll out free delivery; keep ₹25 fee in Bengaluru & Mumbai |
| 2–5 | Data Quality (M1) | `src/01_clean_data.py` + `Data Quality` tab | `17,710` TZ fixes, `917` test, `3,685` dups, 6h refund lag |
| 5–8 | Unit Economics (M2) | `src/02_unit_economics.py` + `Unit Economics` tab | `+₹48.71` variable vs `−₹21.52` full CM; `Hyderabad −₹52.14` |
| 8–11 | 12 Questions (M3) | `sql/m3_12_questions.sql` + `12 Questions` tab | `85.72%` repeat, `2.72%` vs `1.81%` GMV refund rate |
| 11–15 | Experiment (M4) | `src/04_experiment.py` + `Experiment` tab | SRM pass, novelty decay `+36.6% → −0.03%`, `−₹24.73` var CM |
| 15–17 | Bonus Analyses | `src/05_bonus_analysis.py` + `Bonus & AI` tab | No halo (`p = 0.089`), `13.8k` 4-wk forecast, safe read-only SQL |
| 17–20 | AI Judgment (M7) | `docs/ai_judgment.md` | Dual-engine verification + 7 concrete bugs/traps caught |
