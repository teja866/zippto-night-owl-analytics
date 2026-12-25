"""
M3 — Execute the 12 Official Business Questions (`sql/m3_12_questions.sql`) via DuckDB.

What this script does (and why):
1. Parses `sql/m3_12_questions.sql` directly so the SQL file is the SINGLE source of truth
   (no duplicated SQL drift between `.sql` and `.py`!).
2. Registers:
   - `orders`              -> `data/processed/orders_economics.parquet`
   - `m1_audit`            -> `data/processed/m1_audit_log.csv`
   - `store_night_ledger`  -> `data/processed/store_night_ledger.csv`
   - `experiment_users`    -> `data/raw/experiment_assignment.csv`
3. Exports:
   - `data/processed/m3_answer_table.csv`       (official answer table matching `questions.md`)
   - `data/processed/questions_12_answers.csv`  (kept synced for backward compatibility)
   - `data/processed/questions_12_detail.json`  (full SQL + result rows for `streamlit/app.py`)

Usage:
    python src/03_questions_12.py
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import duckdb
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
SQL_PATH = REPO_ROOT / "sql" / "m3_12_questions.sql"
DEFAULT_EXTERNAL_DATA = Path(r"D:\Users\Teja\Downloads\1797833337810-zippto_night_owl_v1.1")

QUESTION_META = [
    ("Q01", "Scale", "How many delivered orders are there after cleaning (all 16 weeks)?"),
    ("Q02", "City Revenue", "What is the net GMV (GMV minus refunds) by city since launch? Rank the cities."),
    ("Q03", "Night Share", "What share of orders since launch are night orders (%)?"),
    ("Q04", "AOV", "What is the average order value (GMV) of night orders and of day orders since launch?"),
    ("Q05", "SLA", "What is the on-time % (delivered within promised minutes) for night and day orders since launch?"),
    ("Q06", "Unit Economics", "What is the contribution margin per order for night and for day orders since launch (incl. zero-order nights)?"),
    ("Q07", "City Margin", "Which city has the most negative contribution margin per night order?"),
    ("Q08", "Retention", "What is the night repeat rate: of customers with >=1 night order since launch, what % placed 2+?"),
    ("Q09", "Refunds", "What is the refund rate (refunded GMV as % of GMV) for night and day orders since launch?"),
    ("Q10", "Data Quality", "How many duplicate order rows did you remove?"),
    ("Q11", "Data Quality", "How many raw rows have timestamps stamped in UTC?"),
    ("Q12", "Experiment", "Experiment: night orders per assigned user (free_delivery vs control) since launch and % lift?"),
]


def resolve_data_dir() -> Path:
    env_dir = os.environ.get("ZIPPTO_DATA_DIR")
    for path in [Path(env_dir) if env_dir else None, RAW_DATA_DIR, REPO_ROOT / "data", DEFAULT_EXTERNAL_DATA]:
        if path and (path / "experiment_assignment.csv").exists():
            return path
    raise FileNotFoundError("Could not find experiment_assignment.csv.")


def load_sql_blocks(sql_file: Path) -> dict[str, str]:
    """Parse `-- Q01: ...` sections from sql/m3_12_questions.sql cleanly."""
    text = sql_file.read_text(encoding="utf-8")
    pattern = re.compile(r"^--\s*(Q\d{2}):.*$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    blocks: dict[str, str] = {}
    for i, m in enumerate(matches):
        qid = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        # Strip trailing semicolons and comment-only header continuation lines
        raw = text[start:end].strip()
        lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("--")]
        sql = "\n".join(lines).strip().rstrip(";").strip()
        blocks[qid] = sql
    return blocks


def format_answer(qid: str, df: pd.DataFrame) -> tuple[str, str]:
    """Produce concise headline metric and plain-English answer strictly from SQL output."""
    if qid == "Q01":
        n = int(df.iloc[0]["delivered_orders_all_16_wks"])
        return f"{n:,} delivered orders", f"{n:,} unique delivered orders across all 16 weeks (2026-08-03 to 2026-11-22 IST) after cleaning."
    if qid == "Q02":
        parts = [f"#{int(r['city_rank'])} {r['city']} (Rs {r['net_gmv_inr']/1e7:.2f} Cr)" for _, r in df.iterrows()]
        top = df.iloc[0]
        return f"#1 {top['city']} (Rs {top['net_gmv_inr']/1e7:.2f} Cr)", "Net GMV since launch (GMV - linked refunds): " + ", ".join(parts) + "."
    if qid == "Q03":
        r = df.iloc[0]
        return f"{r['night_order_share_pct']:.2f}%", f"{int(r['night_orders']):,} of {int(r['total_orders_since_launch']):,} delivered orders since launch ({r['night_order_share_pct']:.2f}%) were placed 00:00-03:59 IST."
    if qid == "Q04":
        n = df.loc[df["period"].str.startswith("Night")].iloc[0]
        d = df.loc[df["period"].str.startswith("Day")].iloc[0]
        return f"Night Rs {n['aov_gmv_inr']:.2f} | Day Rs {d['aov_gmv_inr']:.2f}", f"Since launch: Night AOV = Rs {n['aov_gmv_inr']:.2f} ({int(n['delivered_orders']):,} orders) vs Day AOV = Rs {d['aov_gmv_inr']:.2f} ({int(d['delivered_orders']):,} orders)."
    if qid == "Q05":
        n = df.loc[df["period"].str.startswith("Night")].iloc[0]
        d = df.loc[df["period"].str.startswith("Day")].iloc[0]
        return f"Night {n['on_time_pct']:.2f}% | Day {d['on_time_pct']:.2f}%", f"Since launch: Night on-time = {n['on_time_pct']:.2f}% (15 min promise, avg {n['avg_delivered_min']:.2f} min) vs Day = {d['on_time_pct']:.2f}% (10 min promise, avg {d['avg_delivered_min']:.2f} min)."
    if qid == "Q06":
        n = df.loc[df["period"].str.startswith("Night")].iloc[0]
        d = df.loc[df["period"].str.startswith("Day")].iloc[0]
        return f"Night Rs {n['cm_per_order_inr']:+.2f} | Day Rs {d['cm_per_order_inr']:+.2f}", (
            f"Since launch (incl. {int(n['zero_order_store_nights'])} zero-order nights): "
            f"Night CM = Rs {n['cm_per_order_inr']:+.2f}/order (var CM Rs {n['variable_cm_per_order_inr']:+.2f} - Rs {n['avg_store_cost_incl_zero_inr']:.2f} store cost) "
            f"vs Day CM = Rs {d['cm_per_order_inr']:+.2f}/order."
        )
    if qid == "Q07":
        worst = df.iloc[0]
        return f"{worst['city']} (Rs {worst['cm_per_night_order_inr']:.2f}/ord)", (
            f"{worst['city']} has the most negative night CM/order at Rs {worst['cm_per_night_order_inr']:.2f} "
            f"({int(worst['night_orders']):,} orders; total Rs {worst['total_night_cm_inr']:,.0f})."
        )
    if qid == "Q08":
        r = df.iloc[0]
        return f"{r['night_repeat_rate_pct']:.2f}%", f"{int(r['repeat_customers_2plus']):,} of {int(r['night_customers']):,} night buyers ({r['night_repeat_rate_pct']:.2f}%) placed 2+ night orders since launch."
    if qid == "Q09":
        n = df.loc[df["period"].str.startswith("Night")].iloc[0]
        d = df.loc[df["period"].str.startswith("Day")].iloc[0]
        return f"Night {n['refund_rate_gmv_pct']:.2f}% | Day {d['refund_rate_gmv_pct']:.2f}%", f"Refunded GMV as % of gross GMV since launch: Night = {n['refund_rate_gmv_pct']:.2f}% (Rs {n['refunded_gmv_inr']:,.0f}) vs Day = {d['refund_rate_gmv_pct']:.2f}% (Rs {d['refunded_gmv_inr']:,.0f})."
    if qid == "Q10":
        r = df.iloc[0]
        return f"{int(r['duplicate_rows_removed']):,} rows removed", f"Removed {int(r['duplicate_rows_removed']):,} duplicate order rows after filtering test orders (preferring app > legacy_pos; 3,702 raw duplicate rows incl. 17 test duplicates)."
    if qid == "Q11":
        r = df.iloc[0]
        return f"{int(r['raw_utc_rows']):,} UTC rows ({r['utc_share_pct']:.2f}%)", f"{int(r['raw_utc_rows']):,} of {int(r['total_raw_rows']):,} raw rows ({r['utc_share_pct']:.2f}%) are stamped in UTC (`legacy_pos` ISO `Z`)."
    if qid == "Q12":
        fd = df.loc[df["experiment_group"] == "free_delivery"].iloc[0]
        ct = df.loc[df["experiment_group"] == "control"].iloc[0]
        return f"{fd['pct_lift_vs_control']:+.2f}% lift", (
            f"Since launch: free_delivery = {fd['orders_per_assigned_user']:.4f} night orders/user "
            f"({int(fd['night_orders']):,} / {int(fd['assigned_users']):,}) vs control = {ct['orders_per_assigned_user']:.4f} "
            f"({int(ct['night_orders']):,} / {int(ct['assigned_users']):,}) — {fd['pct_lift_vs_control']:+.2f}% lift."
        )
    return ("See table", "See query result table.")


def main() -> None:
    data_dir = resolve_data_dir()
    sql_blocks = load_sql_blocks(SQL_PATH)
    assert len(sql_blocks) == 12, f"Expected 12 SQL blocks in {SQL_PATH}, found {len(sql_blocks)}"

    con = duckdb.connect(database=":memory:")
    con.execute(f"CREATE VIEW orders AS SELECT * FROM read_parquet('{(OUTPUT_DIR / 'orders_economics.parquet').as_posix()}')")
    con.execute(f"CREATE VIEW m1_audit AS SELECT * FROM read_csv_auto('{(OUTPUT_DIR / 'm1_audit_log.csv').as_posix()}')")
    con.execute(f"CREATE VIEW store_night_ledger AS SELECT * FROM read_csv_auto('{(OUTPUT_DIR / 'store_night_ledger.csv').as_posix()}')")
    con.execute(f"CREATE VIEW experiment_users AS SELECT * FROM read_csv_auto('{(data_dir / 'experiment_assignment.csv').as_posix()}')")

    summary_rows: list[dict] = []
    detail_payload: dict[str, dict] = {}

    for qid, category, question in QUESTION_META:
        sql = sql_blocks[qid]
        df = con.execute(sql).df()
        headline, answer = format_answer(qid, df)
        summary_rows.append(
            {
                "id": qid,
                "category": category,
                "question": question,
                "headline_metric": headline,
                "answer": answer,
                "sql_query": " ".join(sql.split()),
            }
        )
        detail_payload[qid] = {
            "category": category,
            "question": question,
            "headline_metric": headline,
            "answer": answer,
            "sql": sql,
            "rows": df.to_dict(orient="records"),
        }
        print(f"\n[{qid}] {category} — {question}")
        print(f"  => {headline} | {answer}")

    con.close()

    ans_df = pd.DataFrame(summary_rows)
    m3_path = OUTPUT_DIR / "m3_answer_table.csv"
    legacy_path = OUTPUT_DIR / "questions_12_answers.csv"
    detail_path = OUTPUT_DIR / "questions_12_detail.json"

    ans_df.to_csv(m3_path, index=False)
    ans_df[["id", "category", "question", "headline_metric", "answer"]].to_csv(legacy_path, index=False)
    with open(detail_path, "w", encoding="utf-8") as f:
        json.dump(detail_payload, f, indent=2, default=str)

    print(f"\n[M3] Executed sql/m3_12_questions.sql ({len(ans_df)} questions) and saved:")
    print(f"  • {m3_path}")
    print(f"  • {legacy_path}")
    print(f"  • {detail_path}")


if __name__ == "__main__":
    main()
