# Zippto Night Owl Analytics

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20Cloud-E50914?style=for-the-badge&logo=streamlit&logoColor=white)](https://zippto-night-owl-analytics-5kapqj6enz9ibzahpvl9u3.streamlit.app/)
[![Report PDF](https://img.shields.io/badge/Report%20PDF-CFO%20Memo%20%26%20Analysis-0F172A?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)](https://drive.google.com/file/d/1AeDkwPyh8FBUa4GpkFOGmW1k0jQsDT5W/view?usp=sharing)
[![GitHub](https://img.shields.io/badge/GitHub-teja866-181717?style=for-the-badge&logo=github)](https://github.com/teja866/zippto-night-owl-analytics)

**Author:** `B V B S N D S GNANA TEJA`

End-to-end analytics pipeline, DuckDB SQL answers, A/B experiment readout, 4-page PDF report (incl. 1-page CFO memo), and live dark-mode Streamlit dashboard evaluating whether **Zippto's midnight-to-4 AM (`00:00–03:59 IST`) delivery** makes or loses money.  
**Verdict:** Do **not** roll out blanket free night delivery — keep Night Owl selective at a **₹25 delivery fee** (`Bengaluru` & `Mumbai` turn profitable; consolidate thin hubs in `Gurugram` & `Hyderabad`).

---

## Links & Resources

| Resource | Link |
|---|---|
| **Live Dashboard (No Login)** | [zippto-night-owl-analytics.streamlit.app](https://zippto-night-owl-analytics-5kapqj6enz9ibzahpvl9u3.streamlit.app/) |
| **Report PDF — Google Drive (Public)** | [View 4-Page Report & 1-Page CFO Memo](https://drive.google.com/file/d/1AeDkwPyh8FBUa4GpkFOGmW1k0jQsDT5W/view?usp=sharing) |
| **Report PDF — GitHub Mirror** | [`docs/cfo_memo_and_report.pdf`](https://github.com/teja866/zippto-night-owl-analytics/blob/main/docs/cfo_memo_and_report.pdf) |
| **DuckDB SQL Queries (M3)** | [`sql/m3_12_questions.sql`](sql/m3_12_questions.sql) |
| **AI Judgment Log (M7)** | [`docs/ai_judgment.md`](docs/ai_judgment.md) |
| **Dataset (`v1.1`, ~340k raw rows)** | [Download ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) |
| **12 Business Questions Brief** | [View `zippto_12_questions.txt`](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797841249760-zippto_12_questions.txt) |

---

## Tasks Completed

| Task | Key Files | Short Summary |
|---|---|---|
| **M1 — Data Quality** | `src/01_clean_data.py` | Cleaned `340,249 → 335,647` unique rows (`17,710` UTC→IST fixes, `917` test & `3,685` dup removed, `1,357` lagged night refunds linked). |
| **M2 — Unit Economics** | `src/02_unit_economics.py` | `896` store-nights (`₹20.61L` exact fixed cost). Night CM **`−₹21.52/ord`** blended vs Day **`+₹97.17/ord`** (`+₹48.71` var CM). |
| **M3 — 12 Business Questions** | `sql/m3_12_questions.sql`, `src/03_questions_12.py` | Reproducible DuckDB SQL answers (`Q01–Q12`) reconciled with pandas & exported to `data/processed/m3_answer_table.csv`. |
| **M4 — A/B Experiment** | `src/04_experiment.py` | SRM pass (`p = 0.339`). `+14.85%` lift decayed `−4.26 pp/wk` to **`−0.03%`** (Wk 8) while variable CM fell `₹61.99 → ₹37.26/ord`. |
| **M5 — Live Dashboard** | `streamlit/app.py`, `streamlit/dashboard_theme.py` | Login-free 6-page Obsidian + Crimson Streamlit app with global filters, KPI cards, interactive charts, and SQL inspector. |
| **M6 — CFO Memo & Report** | `src/06_generate_cfo_pdf.py`, `docs/cfo_memo_and_report.pdf` | 4-page public PDF report (Page 1 = strictly 1-page CFO memo; Pages 2–4 = M1–M4, `Q01–Q12`, Bonus & M7). |
| **M7 — AI Judgment** | `docs/ai_judgment.md` | Documented AI usage, dual-engine verification (pandas vs DuckDB), and 7 concrete mistakes/data traps caught. |
| **Bonus (+30 pts)** | `src/05_bonus_analysis.py`, `streamlit/app.py` | DiD day-order halo check (`p = 0.089`, no halo), 4-week OLS forecast (`13,766` orders, `MAPE 2.95%`), and safe read-only SQL chat. |

---

## Demo Screenshots

### Overview
![Overview Dashboard](docs/screenshots/01_overview.png)

### Unit Economics (M2)
![Unit Economics](docs/screenshots/02_unit_economics.png)

### 12 Business Questions (M3 · DuckDB SQL)
![12 Questions](docs/screenshots/03_12_questions.png)

### A/B Experiment & Novelty Decay (M4)
![Experiment Readout](docs/screenshots/04_experiment.png)

### Data Quality & Audit Trail (M1)
![Data Quality](docs/screenshots/05_data_quality.png)

### Bonus Analyses, AI Judgment & Read-Only SQL
![Bonus and AI](docs/screenshots/06_bonus_ai.png)

---

## Project Structure

```text
zippto-night-owl-analytics/
├── .gitignore                        # Ignores data/raw/ (tracks data/processed/)
├── .streamlit/
│   └── config.toml                   # Dark Obsidian + Crimson Streamlit theme
├── app.py                            # Root launcher -> streamlit/app.py
├── README.md                         # Project overview (this file)
├── requirements.txt                  # Python dependencies
├── data/
│   ├── raw/                          # Raw v1.1 source CSVs & JSON (gitignored)
│   └── processed/                    # 17 cleaned parquet, CSV & JSON tables
├── sql/
│   └── m3_12_questions.sql           # DuckDB SQL queries (Q01–Q12)
├── src/
│   ├── 01_clean_data.py              # M1 — Data cleaning & audit trail
│   ├── 02_unit_economics.py          # M2 — Unit economics & breakeven
│   ├── 03_questions_12.py            # M3 — Runs sql/m3_12_questions.sql
│   ├── 04_experiment.py              # M4 — A/B tests & novelty decay
│   ├── 05_bonus_analysis.py          # Bonus — DiD halo & OLS forecast
│   └── 06_generate_cfo_pdf.py        # M6 — Builds 4-page PDF report
├── streamlit/
│   ├── app.py                        # M5 — 6-page Streamlit dashboard
│   └── dashboard_theme.py            # M5 — CSS theme & Plotly helpers
└── docs/
    ├── ai_judgment.md                # M7 — AI judgment & traps caught
    ├── cfo_memo.md                   # M6 — Memo markdown source
    ├── cfo_memo_and_report.pdf       # M6 — 4-page report (Page 1 = CFO memo)
    ├── sample_m1_m2_summary.png      # Static summary visual (M1 & M2)
    ├── sample_m3_m4_summary.png      # Static summary visual (M3 & M4)
    └── screenshots/                  # Live dashboard demo screenshots
```

---

## Required Libraries & Setup

Tested on **Python `3.12+`**. Install everything from [`requirements.txt`](requirements.txt) (or directly in a Jupyter / Colab cell):

```bash
# Local terminal
pip install -r requirements.txt

# Jupyter Notebook / Google Colab
%pip install pandas>=2.2.0 numpy>=1.26.0 pyarrow>=15.0.0 duckdb>=1.0.0 scipy>=1.13.0 plotly>=5.22.0 matplotlib>=3.8.0 fpdf2>=2.7.9 streamlit>=1.36.0
```

| Library | Version | Purpose |
|---|---|---|
| `pandas` | `>=2.2.0` | Data cleaning, timezone conversion, joins & unit economics |
| `numpy` | `>=1.26.0` | Vectorized calculations & confidence intervals |
| `pyarrow` | `>=15.0.0` | Parquet read/write |
| `duckdb` | `>=1.0.0` | In-memory SQL engine for `sql/m3_12_questions.sql` & chat |
| `scipy` | `>=1.13.0` | SRM chi-square, Welch's t-tests, z-tests & OLS regression |
| `streamlit` | `>=1.36.0` | 6-page interactive web dashboard |
| `plotly` | `>=5.22.0` | Interactive bar, donut & trend charts |
| `matplotlib` | `>=3.8.0` | High-DPI charts embedded in the PDF report |
| `fpdf2` | `>=2.7.9` | Generates `docs/cfo_memo_and_report.pdf` |

### Run Locally
Place the raw `v1.1` dataset files in `data/raw/`, then run:

```bash
python src/01_clean_data.py
python src/02_unit_economics.py
python src/03_questions_12.py
python src/04_experiment.py
python src/05_bonus_analysis.py
python src/06_generate_cfo_pdf.py
streamlit run app.py
```
