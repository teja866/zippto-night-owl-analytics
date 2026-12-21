# Zippto Night Owl Analytics — Steps 1 & 2 (M1 + M2)

Clean, modular, walkthrough-ready Python analytics pipeline for **Zippto Night Owl** (`00:00–03:59 IST`), **Dataset `v1.1`** (`2026-08-03 → 2026-11-22 IST`, launch `2026-09-28`).

> **Current Push Scope:** **Step 1 (M1 — Data Quality & Cleaning)** and **Step 2 (M2 — Unit Economics & Margin Analysis)**. Raw CSVs in `data/` are excluded via `.gitignore`.

![Zippto Night Owl — M1 Data Quality & M2 Unit Economics Summary](docs/sample_m1_m2_summary.png)

---

## What We Have Done So Far

### Step 1 — M1: Data Quality & Cleaning (`src/01_clean_data.py`)
Built a fully audited cleaning pipeline that logs exact **row counts** and **unique `order_id` counts** before and after every fix to [`outputs/m1_audit_log.csv`](outputs/m1_audit_log.csv):
- **Mixed timezone fix (`UTC → IST`):** Converted **`102,224`** `legacy_pos` ISO UTC (`Z`) timestamps and **`238,025`** `app` IST timestamps (`YYYY-MM-DD HH:MM:SS`) into timezone-aware `Asia/Kolkata`, preventing **`17,710`** night-window misclassifications (`0 NaT`).
- **City standardization:** Mapped `13` raw city spellings/aliases (`BLR`, `Bangalore`, `Bombay`, `Gurgaon`, `Hyd`, trailing spaces, lowercase) into the **4 canonical cities**: `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` (`0` mismatches vs `stores.csv`).
- **Test order removal:** Dropped **`917`** QA/test rows (`is_test == True`, all `GMV = ₹1.0`, absent from `customers.csv`).
- **Deduplication:** Removed **`3,685`** duplicate rows after test filtering (preferring `app > legacy_pos`; `3,702` raw duplicate rows incl. `17` test duplicates). Verified `order_id.is_unique == True`.
- **Transparent status & refund handling:** Kept all `DELIVERED` (**`316,981`**), `REFUNDED` (**`10,005`** negative-GMV `-R` rows), and `CANCELLED` (**`8,661`**) rows in [`outputs/orders_clean.parquet`](outputs/orders_clean.parquet) — and linked every `-R` refund row back to its parent `DELIVERED` order, exposing **`1,357` night-order refunds shifted +6 hours** into `06:00–09:59 IST`.
- **Reference joins & flags:** Joined `stores.csv`, `customers.csv`, `experiment_assignment.csv`, and `cost_rider_by_hour.csv` (`0` orphaned foreign keys) and added `hour_band`, `week_num`, `exp_week`, `is_night`, `is_launch_period`, and `on_time`.

### Step 2 — M2: Unit Economics & Margin Analysis (`src/02_unit_economics.py`)
Applied the exact `cost_sheet.json` formula (`gross_margin_on_goods = 0.22`, `packaging_cost_per_order = ₹7.0`, `night_store_cost_per_store_per_night_inr = ₹2,300.0`) and hourly rider costs (`cost_rider_by_hour.csv`):
```text
net_revenue         = 0.22 * (gmv - discount) + delivery_fee
variable_cm         = net_revenue - rider_cost_per_order - packaging_cost
contribution_margin = variable_cm - store_night_cost_alloc
```
- **Complete store-night fixed-cost ledger:** Built across all **`16` night-enabled stores × `56` launch nights = `896` store-nights** (`₹20,60,800.00` exact, **`0` zero-order nights**, explicit division-by-zero guard retained) → [`outputs/store_night_ledger.csv`](outputs/store_night_ledger.csv).
- **Are late-night orders margin-positive?** **NO overall** — blended Night CM is **`−₹21.52/order`** (`−₹6,31,513` total over 8 weeks; **`−₹24.36`** after 22% refund reversal; **`−₹34.44`** stress test if Zippto absorbs 100% of refunds) vs Day **`+₹97.17/order`** since launch.
- **Key nuance (City × Fee Breakeven):** Night orders **are variable-margin positive (`+₹48.71/order`)** before fixed store cost. At the **₹25 control fee**, **Bengaluru (`+₹10.67/ord`, 45.0 vs 37.2 BE)** and **Mumbai (`+₹4.52/ord`, 40.1 vs 37.1 BE)** turn profitable, while **Gurugram (`−₹37.26`)** and **Hyderabad (`−₹52.14` blended — most negative city)** bleed due to low density (~23 orders/store-night).
- Exported [`outputs/margin_summary.csv`](outputs/margin_summary.csv), [`outputs/margin_breakeven.csv`](outputs/margin_breakeven.csv), and [`outputs/orders_economics.parquet`](outputs/orders_economics.parquet).

---

## Verified Key Numbers (M1 & M2)

| Metric | Value |
|---|---|
| Raw rows (`orders.csv`) | `340,249` |
| Raw UTC rows (`legacy_pos`) | `102,224` (`30.04%`) |
| Test rows removed | `917` |
| Duplicate rows removed (after test filter) | `3,685` |
| Clean unique rows (`orders_clean.parquet`) | `335,647` |
| Delivered orders (16 weeks) | `316,981` (`29,343` Night + `144,383` Day since launch) |
| Night store fixed cost (`896` store-nights) | `₹20,60,800.00` (`₹70.23/night order`, `0` zero-order nights) |
| Variable CM per night order (pre-fixed cost) | **`+₹48.71`** |
| Full CM per night order (blended) | **`−₹21.52`** (`−₹24.36` after refund reversal) |
| Day CM per order (since launch) | **`+₹97.17`** |
| Most negative night CM city | **`Hyderabad` (`−₹52.14/order`)** |

---

## Repository Contents (This Push)

```text
zippto-night-owl-analytics/
├── .gitignore                        # Excludes raw data/ CSVs
├── README.md                         # Project summary & M1–M2 results
├── requirements.txt                  # Python dependencies
├── docs/
│   └── sample_m1_m2_summary.png      # High-DPI visual summary of M1 & M2
├── src/
│   ├── 01_clean_data.py              # M1 — Data cleaning & audit pipeline
│   └── 02_unit_economics.py          # M2 — Unit economics, ledger & breakeven
└── outputs/
    ├── m1_audit_log.csv              # Step-by-step M1 audit log
    ├── orders_clean.parquet          # Clean unique orders (all statuses kept)
    ├── orders_economics.parquet      # Order-level unit economics
    ├── margin_summary.csv            # CM/order by city & hour band
    ├── margin_breakeven.csv          # Breakeven analysis by city & fee regime
    └── store_night_ledger.csv        # 896 store-night fixed cost reconciliation
```

## How to Reproduce Locally

1. Place raw `v1.1` files inside `data/` (do **not** commit `data/` to GitHub).
2. Run Steps 1 & 2:

```bash
pip install -r requirements.txt
python src/01_clean_data.py
python src/02_unit_economics.py
```

---

## Next Milestones (Upcoming Pushes)
- **M3:** 12 official business questions in DuckDB SQL (`questions.md`)
- **M4:** Free Delivery A/B experiment readout & novelty decay test
- **M5:** Live dark-mode Streamlit dashboard
- **M6 & M7:** 1-page CFO memo PDF & AI judgment log
