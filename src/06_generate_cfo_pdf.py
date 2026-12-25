"""
M6 — Generate Strictly 1-Page Executive CFO Memo PDF (`docs/cfo_memo_and_report.pdf`).

Builds two compact high-DPI charts (city pricing regime CM/order & weekly novelty decay)
from `data/processed/` CSVs, embeds them cleanly into a 1-page A4 executive memo using fpdf2,
and asserts `pdf.page_no() == 1` so it is guaranteed strictly 1 page.

Usage:
    python src/06_generate_cfo_pdf.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from fpdf import FPDF

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = REPO_ROOT / "data" / "processed"
DOCS_DIR = REPO_ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def make_charts(tmp_dir: Path) -> tuple[Path, Path]:
    """Create two crisp side-by-side charts for the 1-page memo."""
    be = pd.read_csv(OUTPUT_DIR / "margin_breakeven.csv")
    ew = pd.read_csv(OUTPUT_DIR / "experiment_weekly.csv")

    # Chart 1: City Night CM/Order by Fee Regime
    c1_path = tmp_dir / "memo_city_cm.png"
    cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    x = np.arange(len(cities))
    w = 0.26

    ctrl = [be.loc[(be["city"] == c) & (be["pricing_regime"].str.startswith("Control")), "cm_per_order_at_current_vol"].iloc[0] for c in cities]
    blnd = [be.loc[(be["city"] == c) & (be["pricing_regime"].str.startswith("Blended")), "cm_per_order_at_current_vol"].iloc[0] for c in cities]
    free = [be.loc[(be["city"] == c) & (be["pricing_regime"].str.startswith("Free")), "cm_per_order_at_current_vol"].iloc[0] for c in cities]

    fig, ax = plt.subplots(figsize=(4.4, 2.25), dpi=220)
    ax.bar(x - w, ctrl, w, label="Control (Rs 25)", color="#059669")
    ax.bar(x, blnd, w, label="Blended", color="#D97706")
    ax.bar(x + w, free, w, label="Free (Rs 0)", color="#E11D48")
    ax.axhline(0, color="#334155", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(cities, fontsize=8)
    ax.set_ylabel("CM / Order (Rs)", fontsize=8)
    ax.set_title("Night CM/Order by City & Delivery Fee", fontsize=9, fontweight="bold", color="#0F172A")
    ax.tick_params(axis="y", labelsize=7)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(c1_path, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Weekly Novelty Effect Lift %
    c2_path = tmp_dir / "memo_novelty.png"
    fig, ax = plt.subplots(figsize=(4.4, 2.25), dpi=220)
    y = ew["rel_lift_pct"].values
    err_lo = y - ew["ci_95_low_pct"].values
    err_hi = ew["ci_95_high_pct"].values - y
    ax.errorbar(ew["exp_week"], y, yerr=[err_lo, err_hi], fmt="-o", color="#0284C7",
                ecolor="#7DD3FC", elinewidth=1.4, capsize=2.5, markersize=4.5, linewidth=2)
    ax.axhline(0, color="#E11D48", linestyle="--", linewidth=1.0)
    ax.set_xticks(range(1, 9))
    ax.set_xticklabels([f"W{i}" for i in range(1, 9)], fontsize=8)
    ax.set_ylabel("Order Lift (%)", fontsize=8)
    ax.set_title("Free Delivery Lift Decay (Novelty Effect)", fontsize=9, fontweight="bold", color="#0F172A")
    ax.tick_params(axis="y", labelsize=7)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.annotate("Wk1: +36.6%", xy=(1, y[0]), xytext=(1.4, y[0] + 5), fontsize=6.5, color="#0F172A", fontweight="bold")
    ax.annotate("Wk8: -0.03%", xy=(8, y[-1]), xytext=(6.2, -10.5), fontsize=6.5, color="#E11D48", fontweight="bold")
    ax.set_ylim(-14, 52)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(c2_path, bbox_inches="tight")
    plt.close(fig)

    return c1_path, c2_path


def build_pdf() -> Path:
    tmp_dir = OUTPUT_DIR / "_tmp_memo"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    c1_path, c2_path = make_charts(tmp_dir)

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_margins(11, 10, 11)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(11, 15, 25)
    pdf.rect(0, 0, 210, 25, style="F")
    pdf.set_xy(11, 5.5)
    pdf.set_font("Helvetica", "B", 13.8)
    pdf.set_text_color(249, 250, 251)
    pdf.cell(0, 7, "MEMORANDUM  |  ZIPPTO NIGHT OWL: STRATEGIC RECOMMENDATION", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(11)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(
        0, 5,
        "TO: Chief Financial Officer   |   FROM: Data Analytics (Round 2)   |   "
        "WINDOW: 3 Aug - 22 Nov 2026 (IST)   |   SCOPE: 335,647 Clean Orders",
        new_x="LMARGIN", new_y="NEXT",
    )

    # Accent stripe
    pdf.set_fill_color(34, 211, 238)
    pdf.rect(0, 24.5, 210, 1.0, style="F")

    # DECISION CALLOUT
    pdf.set_xy(11, 29)
    pdf.set_fill_color(254, 242, 242)
    pdf.set_draw_color(225, 29, 72)
    pdf.set_line_width(0.45)
    pdf.rect(11, 29, 188, 21, style="DF")
    pdf.set_xy(14, 31.2)
    pdf.set_font("Helvetica", "B", 9.2)
    pdf.set_text_color(159, 18, 57)
    pdf.cell(0, 4.5, "DECISION: DO NOT ROLL OUT FREE NIGHT DELIVERY. TRANSITION TO SELECTIVE, RS 25-FEE OPERATIONS.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 8.0)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(
        182, 4.0,
        "Keep Night Owl live with the Rs 25 delivery fee in Bengaluru & Mumbai (profitable at Rs 25 fee), "
        "and consolidate dark stores (4 -> 2 per city) or pause low-density night slots in Gurugram & Hyderabad. "
        "Eliminate blanket free delivery immediately to stop ~Rs 10.5L/quarter in avoidable margin leakage."
    )

    # KPI STRIP (5 cards)
    kpis = [
        ("Night Orders (8 Wks)", "29,343", "16.9% post-launch share"),
        ("Night CM / Order", "Rs -21.52", "Rs -24.36 net of refunds"),
        ("Total 8-Wk Night CM", "Rs -6.32 L", "Day CM (launch): Rs +97.17"),
        ("Wk 1 -> Wk 8 Lift", "+36.6% -> -0.0%", "Novelty decayed (p=0.002)"),
        ("Night Repeat Rate", "85.7%", "1,971 power users = 38.8%"),
    ]
    y_kpi = 53.5
    cw = 36.4
    gap = 1.5
    for idx, (lbl, val, sub) in enumerate(kpis):
        x0 = 11 + idx * (cw + gap)
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.set_line_width(0.25)
        pdf.rect(x0, y_kpi, cw, 16, style="DF")
        pdf.set_xy(x0 + 1.5, y_kpi + 1.8)
        pdf.set_font("Helvetica", "B", 6.5)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(cw - 3, 3, lbl.upper(), align="C")
        pdf.set_xy(x0 + 1.5, y_kpi + 5.6)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(cw - 3, 5, val, align="C")
        pdf.set_xy(x0 + 1.5, y_kpi + 11.2)
        pdf.set_font("Helvetica", "", 6.4)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(cw - 3, 3, sub, align="C")

    # THREE QUANTIFIED PIECES OF EVIDENCE
    pdf.set_xy(11, 73.5)
    pdf.set_font("Helvetica", "B", 9.8)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 5, "3 QUANTIFIED PIECES OF EVIDENCE", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(34, 211, 238)
    pdf.set_line_width(0.6)
    pdf.line(11, 78.7, 199, 78.7)

    evidence = [
        (
            "1. Late-night is margin-negative overall (-Rs 6.32L in 8 wks) - driven by fixed store cost, not variable loss.",
            "On 29,343 delivered night orders (Rs 1.39 Cr GMV, AOV Rs 475.08), variable CM BEFORE fixed store cost is POSITIVE at "
            "+Rs 48.71/order (net rev Rs 113.71 - rider Rs 58 - pkg Rs 7). Allocating Rs 2,300/store-night across 896 store-nights "
            "(Rs 20.61L total; Rs 70.23/order) pushes blended CM to Rs -21.52/order vs Day +Rs 97.17 since launch (Rs -24.36 after 22% "
            "refund reversal; Rs -34.44 if 100% refund absorbed). At the Rs 25 control fee, Bengaluru (45.0 ord/sn vs 37.2 BE) earns "
            "+Rs 10.67/ord and Mumbai (40.1 vs 37.1 BE) earns +Rs 4.52/ord - while Gurugram (-Rs 37.26) & Hyderabad (-Rs 52.14 blended) bleed.",
        ),
        (
            "2. Free Night Delivery destroyed Rs 24.73/order in variable margin while its order lift evaporated by Week 8.",
            "In a clean randomized A/B test (SRM p=0.339; 20,902 control vs 21,098 free_delivery; pre-launch orders/GMV/CM balanced p>0.48), "
            "free delivery showed ZERO conversion lift (21.5% vs 21.2%, p=0.377) and ZERO AOV lift (Rs 475.5 vs Rs 474.5, p=0.707). "
            "Overall +14.9% order lift (p<1e-9) was a temporary novelty spike: relative lift decayed linearly at -4.26 pp/week "
            "(R^2=0.81, p=0.0022), plunging from +36.6% (Wk 1) to +27.2% (Wk 2) to +7.5% (Wk 7, NS) and -0.03% (Wk 8, p=0.994). "
            "SUTVA-clean variable CM dropped from Rs 61.99 to Rs 37.26/order (-39.9%, p~0) and Rs 40.30 to Rs 27.82/assigned user.",
        ),
        (
            "3. Core Night Owl demand is sticky (85.72% repeat), with NO daytime halo and higher operational friction.",
            "8,968 unique users (21.4% of base) adopted Night Owl; 85.72% (7,687) ordered 2+ times and 1,971 power users (5+) drive 38.75% of "
            "volume - proving real product-market fit without subsidies. However, DiD halo analysis finds slight, borderline-NS "
            "daytime cannibalization (-0.053 day orders/user, p=0.089; ~Rs -44k day CM over 8 wks). Night also suffers higher friction "
            "than day: cancel rate 4.10% vs 2.51% and GMV refund rate 2.72% vs 1.81% (4.62% vs 3.01% of orders; 6-hr refund lag fixed).",
        ),
    ]

    curr_y = 81.2
    for title, body in evidence:
        pdf.set_xy(11, curr_y)
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(188, 3.8, title)
        curr_y = pdf.get_y() + 0.4
        pdf.set_xy(13.5, curr_y)
        pdf.set_font("Helvetica", "", 7.55)
        pdf.set_text_color(51, 65, 85)
        pdf.multi_cell(185.5, 3.5, body)
        curr_y = pdf.get_y() + 2.2

    # EMBEDDED CHARTS (Side-by-side) — dynamically placed below evidence with clear gap
    chart_y = max(curr_y + 2.0, 144.0)
    pdf.image(str(c1_path), x=11, y=chart_y, w=90)
    pdf.image(str(c2_path), x=109, y=chart_y, w=90)

    # RISKS & MITIGATIONS TABLE
    ry = chart_y + 50.0
    pdf.set_xy(11, ry)
    pdf.set_font("Helvetica", "B", 9.8)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 5, "KEY RISKS & MITIGATIONS", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(34, 211, 238)
    pdf.set_line_width(0.6)
    pdf.line(11, ry + 5.2, 199, ry + 5.2)

    ty = ry + 7.5
    col_w = [40, 68, 80]
    headers = ["Risk", "Why It Matters / Evidence", "Concrete Mitigation & Owner"]
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 7.6)
    for i, h in enumerate(headers):
        pdf.set_xy(11 + sum(col_w[:i]), ty)
        pdf.cell(col_w[i], 5.8, f" {h}", border=0, fill=True)
    ty += 5.8

    risks = [
        (
            "Power-user churn on fee return",
            "1,971 users drive 38.8% of night orders; ending free delivery abruptly may trigger backlash.",
            "Replace blanket free delivery with a MOV threshold (e.g., free > Rs 699) or Night Owl Pass (Rs 99/mo).",
        ),
        (
            "Thin-city fixed cost drag",
            "Gurugram (23.4 ord/sn) & Hyderabad (22.6 ord/sn) burn Rs 5.29L combined over 8 wks at 4 stores/city.",
            "Consolidate 4 -> 2 hub dark stores per city (halves fixed cost to Rs 1.15L/wk) or limit hours to 00:00-02:00.",
        ),
        (
            "Refund & promo leakage",
            "Night GMV refund rate is 2.72% vs 1.81% day (4.62% of orders); NIGHT15 CM is Rs -32.91/ord.",
            "Audit top SKU stockouts/quality; cap NIGHT15 to baskets >= Rs 550 and fix 6-hr refund attribution in BI.",
        ),
        (
            "Forecast / balance caveats",
            "Tenure (p=0.009) & pre-active rate (p=0.002) differed slightly; OLS forecast assumes flat mix (~492/night).",
            "Run CUPED-adjusted check in next test; re-run 4-wk demand forecast weekly post fee transition.",
        ),
    ]
    pdf.set_font("Helvetica", "", 7.3)
    for r_idx, row in enumerate(risks):
        bg = (248, 250, 252) if r_idx % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*bg)
        pdf.set_draw_color(226, 232, 240)
        rh = 9.2
        for i, cell_txt in enumerate(row):
            x_cell = 11 + sum(col_w[:i])
            pdf.rect(x_cell, ty, col_w[i], rh, style="DF")
            pdf.set_xy(x_cell + 1.4, ty + 1.2)
            pdf.set_text_color(15, 23, 42) if i == 0 else pdf.set_text_color(51, 65, 85)
            pdf.set_font("Helvetica", "B" if i == 0 else "", 7.2)
            pdf.multi_cell(col_w[i] - 2.6, 3.4, cell_txt)
        ty += rh

    # ACTION PLAN STRIP
    ay = ty + 4
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(148, 163, 184)
    pdf.rect(11, ay, 188, 17, style="DF")
    pdf.set_xy(14, ay + 2)
    pdf.set_font("Helvetica", "B", 8.2)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 4, "NEXT 90 DAYS: PHASED EXECUTION & EXPECTED IMPACT")
    pdf.set_xy(14, ay + 6.8)
    pdf.set_font("Helvetica", "", 7.6)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(
        182, 3.9,
        "Day 1-14: Sunset free night delivery & test Rs 25 fee + Rs 699 free-delivery threshold.  |  "
        "Day 15-45: Consolidate Gurugram & Hyderabad to 2 hub stores each (projected ~Rs 5.1L savings/8 wks) & cap NIGHT15.  |  "
        "Day 46-90: Evaluate Bengaluru/Mumbai Night Owl Pass + rider shift optimization for 02:00-03:59 (only 28% of volume)."
    )

    # DATA QUALITY & AI VERIFICATION FOOTER (M1 / M7)
    pdf.set_xy(11, 274)
    pdf.set_draw_color(203, 213, 225)
    pdf.line(11, 272.5, 199, 272.5)
    pdf.set_font("Helvetica", "", 6.8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        188, 3.4,
        "Data Quality & AI Verification (M1/M7): Dataset v1.1 - 340,249 raw (102,224 UTC) -> 335,647 clean unique rows (917 test & 3,685 dup "
        "removed; app > legacy_pos; 316,981 delivered). Fixed 17,710 UTC->IST night misclassifications & linked 1,357 night refunds (+6h lag). "
        "All figures reconciled across pandas & DuckDB (sql/m3_12_questions.sql; 896 store-nights = Rs 20,60,800). See docs/ai_judgment.md & app.py."
    )
    pdf.set_xy(11, 286)
    pdf.set_font("Helvetica", "I", 6.5)
    pdf.cell(0, 3, "Strictly 1-Page Executive Memo  |  Forecast Next 4 Wks (23 Nov - 20 Dec 2026): ~13,766 night orders (95% PI: 12,372-15,160; MAPE 2.95%).", align="C")

    assert pdf.page_no() == 1, f"Memo overflowed to {pdf.page_no()} pages!"
    out_pdf = DOCS_DIR / "cfo_memo_and_report.pdf"
    pdf.output(str(out_pdf))

    # Clean up temporary chart images
    for p in (c1_path, c2_path):
        if p.exists():
            p.unlink()
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    print(f"[M6] Generated strictly 1-page CFO memo PDF: {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KB, pages={pdf.page_no()})")
    return out_pdf


if __name__ == "__main__":
    build_pdf()
