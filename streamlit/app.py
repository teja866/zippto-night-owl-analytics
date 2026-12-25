"""
M5 — Zippto Night Owl Executive Dashboard (Streamlit, Obsidian + Crimson Reference Layout).

Structure:
- Fixed dark left navigation rail (#0E0E11) with crimson active pill (`#E50914`):
    Overview | Unit Economics | 12 Questions | Experiment | Data Quality | Bonus & AI
- Hero banner + top-right Window/Experiment filter pill.
- Overview: 4 equal KPI cards (icon right, delta below) -> 3-col Middle Row -> 3-col Bottom Row.
- Secondary tabs hold drill-down tables, DuckDB SQL inspector, M1 audit log, M7 notes, and Bonus.
- Theme & Plotly helpers live cleanly in `streamlit/dashboard_theme.py` for easy walkthrough reading.

Run locally:
    streamlit run app.py            # root launcher (Streamlit Cloud compatible)
    streamlit run streamlit/app.py  # direct dashboard module
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

STREAMLIT_DIR = Path(__file__).resolve().parent
REPO_ROOT = STREAMLIT_DIR.parent
if str(STREAMLIT_DIR) not in sys.path:
    sys.path.insert(0, str(STREAMLIT_DIR))

from dashboard_theme import (
    AMBER,
    BAND_SHORT,
    CRIMSON,
    CRIMSON_DARK,
    CRIMSON_MUTED,
    EMERALD,
    PLOT_CFG,
    SLATE_DARK,
    SLATE_LIGHT,
    SLATE_MID,
    inject_theme,
    make_donut,
    panel_title,
    render_kpi_card,
    style_chart,
)

# ---------------------------------------------------------------------------
# Page Setup & Theme Injection
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl — Executive Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()

OUTPUT_DIR = REPO_ROOT / "data" / "processed"
PAGES = [
    "🏠  Overview",
    "💰  Unit Economics",
    "❓  12 Questions",
    "🧪  Experiment",
    "🛡️  Data Quality",
    "🚀  Bonus & AI",
]


# ---------------------------------------------------------------------------
# Cached Data Loaders (precomputed data/processed/ for instant Cloud startup)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_orders_clean() -> pd.DataFrame:
    """Load M1 clean table (all statuses kept transparently for Data Quality & refunds)."""
    cols = ["order_id", "city", "status", "is_delivered", "is_cancelled", "is_refund_row", "is_night", "is_launch_period", "gmv"]
    return pd.read_parquet(OUTPUT_DIR / "orders_clean.parquet", columns=cols)


@st.cache_data(show_spinner=False)
def load_orders_econ() -> pd.DataFrame:
    """Load M2 delivered order-level unit economics for fast interactive filtering."""
    cols = [
        "order_id", "customer_id", "store_id", "city", "date_ist", "hour_ist",
        "hour_band", "week_num", "exp_week", "is_launch_period", "is_night",
        "night_enabled", "experiment_group", "is_delivered", "gmv", "discount",
        "delivery_fee", "promo_code", "on_time", "delivered_minutes", "has_refund",
        "refund_gmv_linked", "net_revenue", "rider_cost", "packaging_cost",
        "store_night_cost_alloc", "variable_cm", "contribution_margin",
        "contribution_margin_after_refund",
    ]
    df = pd.read_parquet(OUTPUT_DIR / "orders_economics.parquet", columns=cols)
    return df.loc[df["is_delivered"]].copy()


@st.cache_data(show_spinner=False)
def load_summary_tables() -> dict:
    """Load all compact precomputed CSV/JSON tables with safe caching."""
    with open(OUTPUT_DIR / "questions_12_detail.json", "r", encoding="utf-8") as f:
        q12_detail = json.load(f)
    with open(OUTPUT_DIR / "bonus_forecast_meta.json", "r", encoding="utf-8") as f:
        fc_meta = json.load(f)
    return {
        "margin_summary": pd.read_csv(OUTPUT_DIR / "margin_summary.csv"),
        "breakeven": pd.read_csv(OUTPUT_DIR / "margin_breakeven.csv"),
        "ledger": pd.read_csv(OUTPUT_DIR / "store_night_ledger.csv"),
        "m3_table": pd.read_csv(OUTPUT_DIR / "m3_answer_table.csv"),
        "q12_detail": q12_detail,
        "exp_summary": pd.read_csv(OUTPUT_DIR / "experiment_summary.csv"),
        "exp_balance": pd.read_csv(OUTPUT_DIR / "experiment_balance.csv"),
        "exp_weekly": pd.read_csv(OUTPUT_DIR / "experiment_weekly.csv"),
        "exp_city": pd.read_csv(OUTPUT_DIR / "experiment_city.csv"),
        "m1_audit": pd.read_csv(OUTPUT_DIR / "m1_audit_log.csv"),
        "halo": pd.read_csv(OUTPUT_DIR / "bonus_halo.csv"),
        "halo_weekly": pd.read_csv(OUTPUT_DIR / "bonus_halo_weekly.csv"),
        "forecast": pd.read_csv(OUTPUT_DIR / "bonus_forecast.csv"),
        "forecast_meta": fc_meta,
    }


def is_safe_select(sql: str) -> tuple[bool, str]:
    """Allow strictly single read-only SELECT / WITH queries against in-memory DuckDB."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        return False, "Query is empty."
    if ";" in cleaned:
        return False, "Only a single SQL statement is allowed."
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        return False, "Only read-only SELECT / WITH queries are permitted."
    blocked = (
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|ATTACH|DETACH|"
        r"COPY|EXPORT|IMPORT|PRAGMA|CALL|LOAD|INSTALL|READ_CSV|READ_PARQUET|"
        r"READ_JSON|GLOB|HTTPFS)\b"
    )
    if re.search(blocked, cleaned, flags=re.IGNORECASE):
        return False, "Query contains a forbidden write or system keyword."
    return True, cleaned


# ---------------------------------------------------------------------------
# Load Data Once (cached)
# ---------------------------------------------------------------------------
clean_df = load_orders_clean()
orders_df = load_orders_econ()
tables = load_summary_tables()

# ---------------------------------------------------------------------------
# Fixed Left Navigation Rail + Accessible Global Filters
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="sb-brand-top">
          <div class="sb-logo">Z</div>
          <div>
            <div class="sb-brand-name">ZIPPTO</div>
            <div class="sb-brand-tag">Night Owl Analytics</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio("Navigation", PAGES, label_visibility="collapsed", index=0, key="nav_radio")
    st.divider()

    cities_all = sorted(orders_df["city"].unique())
    bands_present = [b for b in BAND_SHORT if b in orders_df["hour_band"].unique()]
    exp_all = sorted(orders_df["experiment_group"].unique())

    with st.expander("🎛️ Global Filters", expanded=False):
        sel_cities = st.multiselect("City", cities_all, default=cities_all)
        sel_bands = st.multiselect(
            "Hour Band (IST)",
            bands_present,
            default=bands_present,
            format_func=lambda b: BAND_SHORT.get(b, b),
        )
        sel_weeks = st.slider("Weeks (1–8 Pre, 9–16 Launch)", 1, 16, (9, 16))
        sel_exp = st.multiselect(
            "Experiment Group",
            exp_all,
            default=exp_all,
            format_func=lambda x: "Free (₹0)" if x == "free_delivery" else "Control (₹25)",
        )
        cm_mode = st.radio("Margin Basis", ["Gross (cost_sheet)", "Net of Refunds (22%)"], index=0)

    cm_col = "contribution_margin" if cm_mode.startswith("Gross") else "contribution_margin_after_refund"

    st.markdown(
        """
        <div class="sb-badge-footer">
          <div class="sb-badge-z">Z</div>
          <div class="sb-badge-src">v1.1 · Since 2026-09-28 IST</div>
          <div class="sb-badge-meta">316,981 delivered · 4 cities</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Hero Header Banner + Top-Right Filter Dropdown Pill
# ---------------------------------------------------------------------------
h_left, h_right = st.columns([3.85, 1.35], gap="small", vertical_alignment="top")
with h_left:
    with st.container(border=True, key="hero_card"):
        st.markdown(
            """
            <div class="hero-banner">
              <div>
                <div class="hero-kicker-red">ZIPPTO</div>
                <div class="hero-title">Night Owl Analytics Dashboard</div>
                <div class="hero-subtitle">Late-Night Unit Economics &amp; Experiment Readout &nbsp;·&nbsp; 00:00–03:59 IST</div>
              </div>
              <div class="hero-pill-tag">Do Not Roll Out Free Delivery</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
with h_right:
    with st.container(border=True, key="window_pill"):
        quick_view = st.selectbox(
            "Window / Arm",
            [
                "Since Launch · All Arms",
                "Since Launch · Control (₹25)",
                "Since Launch · Free (₹0)",
                "All 16 Weeks · All Arms",
            ],
            index=0,
        )

# Apply top-right pill shortcut cleanly on top of sidebar global filters
if quick_view.startswith("All 16"):
    eff_weeks = (1, 16)
    eff_exp = sel_exp
elif "Control" in quick_view:
    eff_weeks = (9, 16)
    eff_exp = ["control"]
elif "Free" in quick_view:
    eff_weeks = (9, 16)
    eff_exp = ["free_delivery"]
else:
    eff_weeks = sel_weeks
    eff_exp = sel_exp

f_df = orders_df.loc[
    orders_df["city"].isin(sel_cities)
    & orders_df["hour_band"].isin(sel_bands)
    & orders_df["week_num"].between(eff_weeks[0], eff_weeks[1])
    & orders_df["experiment_group"].isin(eff_exp)
].copy()

if f_df.empty:
    st.warning("No delivered orders match the selected filters. Broaden City, Hour Band, or Week.")
    st.stop()

f_night = f_df.loc[f_df["is_night"]]
f_day = f_df.loc[~f_df["is_night"]]

# Official benchmark metrics for headline KPI strip (always anchored to verified v1.1 outputs)
total_16w_delivered = len(orders_df)
launch_delivered = int((orders_df["is_launch_period"]).sum())
night_cm_val = float(f_night[cm_col].mean()) if not f_night.empty else float("nan")
day_cm_val = float(f_day[cm_col].mean()) if not f_day.empty else float("nan")
night_ot = 100.0 * float(f_night["on_time"].mean()) if not f_night.empty else float("nan")
day_ot = 100.0 * float(f_day["on_time"].mean()) if not f_day.empty else float("nan")
exp_lift = float(tables["exp_summary"].loc[tables["exp_summary"]["metric"].str.contains("Night orders / assigned user"), "rel_lift_pct"].iloc[0])

# ===========================================================================
# PAGE 1: OVERVIEW (Exact Reference 4-KPI + 3-Col + 3-Col Bento Layout)
# ===========================================================================
if page == PAGES[0]:
    # --- Top KPI Strip: 4 Equal Cards (icon right, delta below) ---
    k1, k2, k3, k4 = st.columns(4, gap="small")
    with k1:
        render_kpi_card(
            "Delivered Orders",
            f"{total_16w_delivered:,}",
            f"Since launch: {launch_delivered:,} (filtered: {len(f_df):,})",
            "📦",
            "pos",
        )
    with k2:
        ncm_txt = f"₹{night_cm_val:+.2f}" if np.isfinite(night_cm_val) else "—"
        dcm_txt = f"vs Day ₹{day_cm_val:+.2f}" if np.isfinite(day_cm_val) else "Night filtered"
        render_kpi_card("Night CM / Order", ncm_txt, dcm_txt, "📉" if night_cm_val < 0 else "📈", "neg" if night_cm_val < 0 else "pos")
    with k3:
        not_txt = f"{night_ot:.2f}%" if np.isfinite(night_ot) else "—"
        dot_txt = f"vs Day {day_ot:.2f}% (15m vs 10m SLA)" if np.isfinite(day_ot) else "Night filtered"
        render_kpi_card("On-Time % (Night)", not_txt, dot_txt, "⏱️", "pos")
    with k4:
        render_kpi_card(
            "Experiment Lift",
            f"{exp_lift:+.2f}%",
            "Night ord/user · Wk 8 decayed to −0.03%",
            "🧪",
            "pos",
        )

    # --- Middle Row: 3 Columns (Horizontal Bar | Donut | Donut) ---
    m1, m2, m3 = st.columns([1.15, 1.0, 1.0], gap="small")

    with m1:
        with st.container(border=True, height=236):
            panel_title("Net GMV by City (Ranked, ₹ Cr)")
            city_net = (
                f_df.assign(net_gmv=f_df["gmv"] + f_df["refund_gmv_linked"])
                .groupby("city", as_index=False)
                .agg(net_gmv=("net_gmv", "sum"))
                .sort_values("net_gmv", ascending=True)
            )
            colors_rank = [CRIMSON if i == len(city_net) - 1 else CRIMSON_DARK for i in range(len(city_net))]
            fig_net = go.Figure(
                go.Bar(
                    y=city_net["city"],
                    x=city_net["net_gmv"] / 1e7,
                    orientation="h",
                    marker=dict(color=colors_rank),
                    text=city_net["net_gmv"].map(lambda v: f"₹{v/1e7:.2f} Cr"),
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10.5),
                )
            )
            fig_net.update_xaxes(range=[0, float(city_net["net_gmv"].max() / 1e7) * 1.30])
            st.plotly_chart(style_chart(fig_net, 180, margin=dict(l=4, r=14, t=4, b=18)), width="stretch", config=PLOT_CFG)

    with m2:
        with st.container(border=True, height=236):
            panel_title("Night vs Day Order Share")
            n_cnt = int(len(f_night))
            d_cnt = int(len(f_day))
            n_pct = 100.0 * n_cnt / len(f_df)
            st.plotly_chart(
                make_donut(
                    ["Night (00–03)", "Day (Other)"],
                    [n_cnt, d_cnt],
                    [CRIMSON, SLATE_MID],
                    f"{n_pct:.1f}%",
                    "Night Share",
                    180,
                ),
                width="stretch",
                config=PLOT_CFG,
            )

    with m3:
        with st.container(border=True, height=236):
            panel_title("Experiment Split (Night Orders)")
            exp_src = f_night if not f_night.empty else f_df
            ec = (
                exp_src.groupby("experiment_group", as_index=False)
                .agg(orders=("order_id", "count"))
                .sort_values("orders", ascending=False)
            )
            e_labels = ["Free (₹0)" if g == "free_delivery" else "Control (₹25)" for g in ec["experiment_group"]]
            st.plotly_chart(
                make_donut(
                    e_labels,
                    ec["orders"].tolist(),
                    [CRIMSON, SLATE_DARK],
                    f"{len(exp_src)/1000:.1f}k",
                    "Orders",
                    180,
                ),
                width="stretch",
                config=PLOT_CFG,
            )

    # --- Bottom Row: 3 Columns (Vertical Bar | Line Trend | Key Insights Card) ---
    b1, b2, b3 = st.columns([1.0, 1.15, 1.0], gap="small")

    with b1:
        with st.container(border=True, height=236):
            panel_title("Night CM / Order by City")
            src_c = f_night if not f_night.empty else f_df
            ccm = src_c.groupby("city", as_index=False).agg(cm=(cm_col, "mean")).sort_values("cm", ascending=False)
            worst_city = ccm.iloc[-1]["city"] if not ccm.empty else ""
            bar_clrs = [CRIMSON if c == worst_city else (EMERALD if v >= 0 else CRIMSON_MUTED) for c, v in zip(ccm["city"], ccm["cm"])]
            y_lo = min(float(ccm["cm"].min()) * 1.30, -5.0)
            y_hi = max(float(ccm["cm"].max()) * 1.30, 6.0)
            fig_ccm = go.Figure(
                go.Bar(
                    x=ccm["city"],
                    y=ccm["cm"],
                    marker=dict(color=bar_clrs),
                    text=ccm["cm"].map(lambda v: f"₹{v:+.2f}"),
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=10),
                )
            )
            fig_ccm.add_hline(y=0, line_color="#475569", line_width=1)
            fig_ccm.update_yaxes(range=[y_lo, y_hi])
            st.plotly_chart(style_chart(fig_ccm, 180, margin=dict(l=6, r=8, t=6, b=20)), width="stretch", config=PLOT_CFG)

    with b2:
        with st.container(border=True, height=236):
            panel_title("Weekly Night Order Trend (Since Launch)")
            tr_src = orders_df.loc[
                orders_df["is_night"] & orders_df["city"].isin(sel_cities) & orders_df["experiment_group"].isin(eff_exp)
            ]
            wk = tr_src.groupby("exp_week", as_index=False).agg(orders=("order_id", "count")).sort_values("exp_week")
            fig_wk = go.Figure(
                go.Scatter(
                    x=wk["exp_week"].map(lambda w: f"W{int(w)}"),
                    y=wk["orders"],
                    mode="lines+markers+text",
                    line=dict(color=CRIMSON, width=2.8),
                    marker=dict(size=7.5, color=CRIMSON, line=dict(color="#FFFFFF", width=1.2)),
                    text=wk["orders"].map(lambda v: f"{v:,}"),
                    textposition="top center",
                    textfont=dict(color="#F8FAFC", size=9.5),
                )
            )
            if not wk.empty:
                fig_wk.update_yaxes(range=[float(wk["orders"].min()) * 0.89, float(wk["orders"].max()) * 1.13])
            st.plotly_chart(style_chart(fig_wk, 180, margin=dict(l=8, r=10, t=8, b=20)), width="stretch", config=PLOT_CFG)

    with b3:
        with st.container(border=True, height=236, key="insights_card"):
            st.markdown(
                """
                <div class="insights-inner">
                  <div class="insights-head">💡 Key Insights</div>
                  <ul>
                    <li><span class="hl">CFO Decision:</span> Do NOT roll out free night delivery — keep selective <span class="hl">₹25 fee</span> ops (Bengaluru +₹10.67, Mumbai +₹4.52).</li>
                    <li><span class="hl">Refund Gap:</span> Night GMV refund rate is <span class="hl">2.72%</span> vs <span class="hl">1.81%</span> day (after fixing +6h lag).</li>
                    <li><span class="hl">Hyderabad Drag:</span> Most negative city at <span class="hl">−₹52.14/ord</span> (4 stores · 22.6 ord/night); consolidate to 2 hubs.</li>
                    <li><span class="hl">Novelty Decay:</span> Headline <span class="hl">+14.85%</span> lift dropped from +36.6% (W1) to <span class="hl">−0.03% (W8)</span> while costing ₹24.73/ord.</li>
                  </ul>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ===========================================================================
# PAGE 2: UNIT ECONOMICS (M2 Drill-Down)
# ===========================================================================
elif page == PAGES[1]:
    st.markdown(
        """
        <div class="verdict-strip">
          <b>M2 Verdict:</b> Late-night orders are <b>margin-negative overall (−₹21.52/order gross; −₹24.36 net of refunds)</b>
          vs Day <b>+₹97.17/order</b> since launch. Variable CM is <b>+₹48.71/order</b> before ₹2,300/store-night fixed cost
          (896 store-nights = ₹20,60,800 exact, 0 zero-order nights).
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        render_kpi_card("Variable CM (Night)", "₹+48.71", "Before fixed store-night cost", "⚙️", "pos")
    with c2:
        render_kpi_card("Fixed Cost / Order", "₹70.23", "₹2,300 × 16 × 56 nights", "🏬", "neg")
    with c3:
        render_kpi_card("Worst City (Night)", "−₹52.14", "Hyderabad (5,061 orders)", "📍", "neg")
    with c4:
        render_kpi_card("100% Refund Stress", "−₹34.44", "If Zippto absorbs full refund", "⚠️", "neg")

    col_l, col_r = st.columns(2, gap="small")
    with col_l:
        with st.container(border=True, height=350):
            panel_title("Contribution Margin per Order by Hour (IST)")
            hourly = f_df.groupby("hour_ist", as_index=False).agg(cm=(cm_col, "mean"), is_night=("is_night", "first")).sort_values("hour_ist")
            hourly["Period"] = np.where(hourly["is_night"], "Night (00–03)", "Day (06–23)")
            fig_h = px.bar(
                hourly, x="hour_ist", y="cm", color="Period",
                color_discrete_map={"Night (00–03)": CRIMSON, "Day (06–23)": SLATE_LIGHT},
                labels={"hour_ist": "Hour (IST)", "cm": "CM / Order (₹)"},
            )
            fig_h.add_hline(y=0, line_dash="dash", line_color="#475569")
            st.plotly_chart(style_chart(fig_h, 290, show_legend=True, margin=dict(l=8, r=8, t=22, b=26)), width="stretch", config=PLOT_CFG)

    with col_r:
        with st.container(border=True, height=350):
            panel_title("Night CM / Order by City & Fee Regime")
            be = tables["breakeven"].copy()
            be["Regime"] = be["pricing_regime"].str.replace("Rs ", "₹", regex=False)
            fig_be = px.bar(
                be, x="city", y="cm_per_order_at_current_vol", color="Regime", barmode="group",
                color_discrete_map={"Control (₹25 fee)": EMERALD, "Blended (actual)": AMBER, "Free Delivery (₹0 fee)": CRIMSON},
                labels={"cm_per_order_at_current_vol": "CM / Order (₹)", "city": "City"},
            )
            fig_be.add_hline(y=0, line_dash="dash", line_color="#475569")
            st.plotly_chart(style_chart(fig_be, 290, show_legend=True, margin=dict(l=8, r=8, t=22, b=26)), width="stretch", config=PLOT_CFG)

    with st.container(border=True):
        panel_title("Store-Night Economics (16 Night-Enabled Stores)")
        night_all = orders_df.loc[orders_df["is_night"] & orders_df["night_enabled"] & orders_df["city"].isin(sel_cities)]
        st_agg = (
            night_all.groupby(["store_id", "city"], as_index=False)
            .agg(
                night_orders=("order_id", "count"),
                orders_per_night=("order_id", lambda s: len(s) / 56.0),
                aov=("gmv", "mean"),
                cm_per_order=(cm_col, "mean"),
                total_cm=(cm_col, "sum"),
                on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
            )
            .sort_values("orders_per_night", ascending=False)
        )
        st.dataframe(
            st_agg.rename(
                columns={"store_id": "Store ID", "city": "City", "night_orders": "Night Orders",
                         "orders_per_night": "Ord / Night", "aov": "AOV", "cm_per_order": "CM / Ord",
                         "total_cm": "Total CM", "on_time_pct": "On-Time %"}
            ).style.format(
                {"Night Orders": "{:,}", "Ord / Night": "{:.2f}", "AOV": "₹{:.0f}",
                 "CM / Ord": "₹{:+.2f}", "Total CM": "₹{:,.0f}", "On-Time %": "{:.1f}%"}
            ),
            width="stretch", hide_index=True, height=590,
        )

    with st.expander("Official margin_summary.csv (City × Hour Band)"):
        st.dataframe(tables["margin_summary"], width="stretch", hide_index=True)

# ===========================================================================
# PAGE 3: 12 BUSINESS QUESTIONS (Official M3 Answer Table + DuckDB SQL)
# ===========================================================================
elif page == PAGES[2]:
    m3 = tables["m3_table"]
    with st.container(border=True):
        panel_title("Official M3 Answer Table — sql/m3_12_questions.sql (aligned to questions.md)")
        rows_html = "".join(
            f"<tr><td class='q12-id'>{r['id']}</td><td class='q12-cat'>{r['category']}</td>"
            f"<td>{r['question']}</td><td class='q12-hl'>{r['headline_metric']}</td>"
            f"<td>{str(r['answer']).replace('`', '')}</td></tr>"
            for _, r in m3.iterrows()
        )
        st.markdown(
            f"""
            <div class="q12-wrap">
              <table class="q12-tbl">
                <thead><tr><th>ID</th><th>Category</th><th>Question</th><th>Headline</th><th>Answer</th></tr></thead>
                <tbody>{rows_html}</tbody>
              </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        panel_title("Inspect Reproducible DuckDB SQL & Result Table")
        q_pick = st.selectbox(
            "Select Question:",
            options=m3["id"].tolist(),
            format_func=lambda qid: f"{qid} — {tables['q12_detail'][qid]['category']}: {tables['q12_detail'][qid]['question']}",
        )
        qd = tables["q12_detail"][q_pick]
        st.markdown(f"<div class='note-strip'><b>{qd['headline_metric']}</b> — {qd['answer']}</div>", unsafe_allow_html=True)
        with st.expander("DuckDB SQL Query", expanded=True):
            st.code(qd["sql"], language="sql")
        st.dataframe(pd.DataFrame(qd["rows"]), width="stretch", hide_index=True)

# ===========================================================================
# PAGE 4: EXPERIMENT READOUT (M4)
# ===========================================================================
elif page == PAGES[3]:
    ew, es, eb = tables["exp_weekly"], tables["exp_summary"], tables["exp_balance"]

    e1, e2, e3, e4 = st.columns(4, gap="small")
    with e1:
        render_kpi_card("SRM Check (50/50)", "PASS", "p = 0.339 (20,902 vs 21,098)", "✅", "pos")
    with e2:
        render_kpi_card("Overall Order Lift", "+14.85%", "0.6501 → 0.7467 / user (p < 1e-9)", "📈", "pos")
    with e3:
        render_kpi_card("Week 8 Lift", "−0.03%", "Novelty decayed (p = 0.994)", "📉", "neg")
    with e4:
        render_kpi_card("Var CM / Order", "−₹24.73", "₹61.99 → ₹37.26 (−39.9%)", "🔥", "neg")

    with st.container(border=True, height=340):
        panel_title("Novelty Effect Cliff — Weekly Lift % with 95% CI (Slope −4.26 pp/wk, p = 0.0022)")
        x_lbls = ew["exp_week"].map(lambda w: f"Wk {int(w)}").tolist()
        fig_nov = go.Figure()
        fig_nov.add_trace(
            go.Scatter(
                x=x_lbls, y=ew["rel_lift_pct"], mode="lines+markers",
                line=dict(color=CRIMSON, width=3.0),
                marker=dict(size=8.5, color=CRIMSON, line=dict(color="#FFFFFF", width=1.3)),
                error_y=dict(
                    type="data", symmetric=False,
                    array=ew["ci_95_high_pct"] - ew["rel_lift_pct"],
                    arrayminus=ew["rel_lift_pct"] - ew["ci_95_low_pct"],
                    color="rgba(251,113,133,0.62)", thickness=1.6, width=5,
                ),
            )
        )
        fig_nov.add_trace(
            go.Scatter(
                x=x_lbls, y=ew["ci_95_high_pct"] + 4.2, mode="text",
                text=ew["rel_lift_pct"].map(lambda v: f"{v:+.2f}%" if abs(v) < 0.1 else f"{v:+.1f}%"),
                textfont=dict(color="#F8FAFC", size=10),
            )
        )
        fig_nov.add_hline(y=0, line_dash="dash", line_color=SLATE_LIGHT, line_width=1.2)
        fig_nov.add_annotation(
            x="Wk 1", y=0, yshift=-14, xanchor="left", showarrow=False,
            text="0% lift (null baseline)", font=dict(size=9.5, color=SLATE_LIGHT), bgcolor="#141418", borderpad=2,
        )
        fig_nov.update_yaxes(range=[-15, 56])
        st.plotly_chart(style_chart(fig_nov, 282, margin=dict(l=8, r=12, t=8, b=24)), width="stretch", config=PLOT_CFG)

    with st.container(border=True):
        panel_title("Treatment Effects (Intent-to-Treat, All 42,000 Users)")
        es_disp = es.copy()
        es_disp["metric"] = es_disp["metric"].str.replace("Rs", "₹", regex=False)
        es_disp["Lift / Δ"] = np.where(
            es_disp["control_mean"] < 0,
            es_disp["diff"].map(lambda v: f"₹{v:+.2f} (wider loss)"),
            es_disp["rel_lift_pct"].map(lambda v: f"{v:+.2f}%"),
        )
        es_disp["95% CI"] = es_disp.apply(lambda r: f"[{r['ci_95_low']:.3f}, {r['ci_95_high']:.3f}]", axis=1)
        st.dataframe(
            es_disp.rename(
                columns={"metric": "Metric", "control_mean": "Control", "free_delivery_mean": "Free Delivery",
                         "p_value": "p-value", "significant_5pct": "Sig (5%)"}
            )[["Metric", "Control", "Free Delivery", "Lift / Δ", "95% CI", "p-value", "Sig (5%)"]].style.format(
                {"Control": "{:.3f}", "Free Delivery": "{:.3f}", "p-value": "{:.2e}"}
            ),
            width="stretch", hide_index=True, height=495,
        )
        st.caption("*SUTVA caveat: Allocated CM shares ₹2,300 store-night fixed cost across arms; use Variable CM for clean causal lift.")

    with st.container(border=True):
        panel_title("SRM & Pre-Launch Randomization Balance Checks")
        eb_disp = eb.copy()
        eb_disp["check"] = eb_disp["check"].str.replace("Rs", "₹", regex=False)
        st.dataframe(
            eb_disp.rename(
                columns={"check": "Check", "control_value": "Control", "free_delivery_value": "Free Delivery",
                         "test": "Test", "stat": "Stat / Δ", "p_value": "p-value", "passed": "Pass"}
            ),
            width="stretch", hide_index=True, height=282,
        )
        st.caption("Balance nuance: tenure (p=0.009, −3d) and pre-active rate (p=0.002, +1.0 pp) differ slightly; pre-launch orders, GMV & CM are balanced (p > 0.48).")

    with st.container(border=True):
        panel_title("City-Level Experiment Results")
        ec_disp = tables["exp_city"].copy()
        ec_disp.columns = [
            "City", "Ctrl N", "Free N", "Ctrl Ord", "Free Ord", "Lift %",
            "Ord p-val", "Ctrl Var CM", "Free Var CM", "Δ CM/User", "CM p-val",
        ]
        st.dataframe(
            ec_disp.style.format(
                {"Ctrl N": "{:,}", "Free N": "{:,}", "Ctrl Ord": "{:,}", "Free Ord": "{:,}",
                 "Lift %": "{:+.1f}%", "Ord p-val": "{:.4f}",
                 "Ctrl Var CM": "₹{:,.0f}", "Free Var CM": "₹{:,.0f}",
                 "Δ CM/User": "₹{:+.2f}", "CM p-val": "{:.4f}"}
            ),
            width="stretch", hide_index=True,
        )

# ===========================================================================
# PAGE 5: DATA QUALITY (M1 Audit & Status Transparency)
# ===========================================================================
elif page == PAGES[4]:
    d1, d2, d3, d4 = st.columns(4, gap="small")
    with d1:
        render_kpi_card("Raw UTC Rows", "102,224", "30.04% legacy_pos ISO Z", "🕒", "neu")
    with d2:
        render_kpi_card("TZ Bugs Fixed", "17,710", "UTC → Asia/Kolkata shift", "🌐", "pos")
    with d3:
        render_kpi_card("Duplicates Dropped", "3,685", "After test filter (app > pos)", "🧹", "neu")
    with d4:
        render_kpi_card("Refund Lag Caught", "1,357", "Night refunds shifted +6 hrs", "↩️", "pos")

    with st.container(border=True):
        panel_title("M1 Audit Trail — data/processed/m1_audit_log.csv")
        m1_rows_html = "".join(
            f"<tr><td class='q12-id'>{r['step']}</td>"
            f"<td>{int(r['rows_before']):,}</td><td>{int(r['rows_after']):,}</td>"
            f"<td>{int(r['rows_delta']):+,}</td><td>{int(r['unique_order_ids_after']):,}</td>"
            f"<td>{str(r['detail']).replace('`', '')}</td></tr>"
            for _, r in tables["m1_audit"].iterrows()
        )
        st.markdown(
            f"""
            <div class="q12-wrap">
              <table class="q12-tbl">
                <thead><tr><th>Step</th><th>Rows Before</th><th>Rows After</th><th>Delta</th><th>Unique IDs</th><th>Detail</th></tr></thead>
                <tbody>{m1_rows_html}</tbody>
              </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    q_l, q_r = st.columns(2, gap="small")
    with q_l:
        with st.container(border=True, height=308):
            panel_title("Clean Table Status Breakdown (orders_clean.parquet)")
            st_cnt = clean_df.groupby("status", as_index=False).agg(rows=("order_id", "count")).sort_values("rows", ascending=False)
            tot_r = float(st_cnt["rows"].sum())
            st_labels = [f"{r['status']} ({100*r['rows']/tot_r:.2f}%)" for _, r in st_cnt.iterrows()]
            st.plotly_chart(
                make_donut(
                    st_labels,
                    st_cnt["rows"].tolist(),
                    [CRIMSON, AMBER, SLATE_MID],
                    f"{len(clean_df)/1000:.1f}k",
                    "Clean Rows",
                    242,
                    show_slice_pct=False,
                ),
                width="stretch", config=PLOT_CFG,
            )
    with q_r:
        with st.container(border=True, height=308):
            panel_title("Cleaning Rules Summary")
            st.markdown(
                """
                - **Timezones:** `legacy_pos` ISO UTC `Z` + `app` `YYYY-MM-DD HH:MM:SS` IST → both converted to `Asia/Kolkata` (`0 NaT`).
                - **Cities:** `13` raw spellings standardized into `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` (`0` mismatches vs `stores.csv`).
                - **Test orders:** Removed `917` rows (`GMV = ₹1.0`, absent from `customers.csv`).
                - **Deduplication:** Dropped **`3,685`** duplicate rows after test filter (`3,702` raw incl. `17` test dups), preferring `app > legacy_pos`.
                - **Refunds & cancels:** Kept `10,005` `REFUNDED` (`-R`) and `8,661` `CANCELLED` rows transparently; linked refunds to parent orders.
                """
            )

# ===========================================================================
# PAGE 6: BONUS & AI (Halo DiD, 4-Wk Forecast, Safe SQL & M7 AI Judgment)
# ===========================================================================
elif page == PAGES[5]:
    b1, b2 = st.columns([1.05, 1.15], gap="small")
    with b1:
        with st.container(border=True, height=295):
            panel_title("Day-Order Halo / Cannibalization (DiD)")
            st.dataframe(
                tables["halo"][["metric", "night_user_delta", "non_night_delta", "did_estimate", "p_value"]].rename(
                    columns={"metric": "Metric", "night_user_delta": "Night Δ", "non_night_delta": "Non-Night Δ",
                             "did_estimate": "DiD", "p_value": "p-val"}
                ),
                width="stretch", hide_index=True,
            )
            st.caption("Night adopters shifted −0.053 day orders/user vs non-adopters (p = 0.089, borderline NS). No daytime halo.")
    with b2:
        with st.container(border=True, height=295):
            panel_title("Parallel Trends — Weekly Day Orders / User")
            hw = tables["halo_weekly"]
            fig_hw = px.line(
                hw, x="week_num", y="orders_per_user", color="segment",
                color_discrete_map={"Night User": CRIMSON, "Non-Night User": SLATE_LIGHT},
                markers=True, labels={"week_num": "Week Number", "orders_per_user": "Day Orders / User"},
            )
            fig_hw.add_vline(x=8.5, line_dash="dash", line_color=AMBER, annotation_text="Launch", annotation_font_size=9.5)
            st.plotly_chart(style_chart(fig_hw, 236, show_legend=True, margin=dict(l=8, r=8, t=20, b=24)), width="stretch", config=PLOT_CFG)

    with st.container(border=True, height=320):
        fc, fcm = tables["forecast"], tables["forecast_meta"]
        panel_title(
            f"4-Week Night Demand Forecast (2026-11-23 → 2026-12-20): "
            f"{fcm['forecast_4wk_total_orders']:,} orders (~{fcm['forecast_4wk_avg_per_night']:.0f}/night | MAPE {fcm['in_sample_mape_pct']}%)"
        )
        fc_h, fc_f = fc.loc[~fc["is_forecast"]], fc.loc[fc["is_forecast"]]
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=fc_h["date_ist"], y=fc_h["actual_orders"], name="Actual", line=dict(color=SLATE_LIGHT, width=2)))
        fig_fc.add_trace(go.Scatter(x=fc_f["date_ist"], y=fc_f["forecast_orders"], name="Forecast", line=dict(color=CRIMSON, width=2.8, dash="dash")))
        fig_fc.add_trace(
            go.Scatter(
                x=pd.concat([fc_f["date_ist"], fc_f["date_ist"][::-1]]),
                y=pd.concat([fc_f["ci_95_high"], fc_f["ci_95_low"][::-1]]),
                fill="toself", fillcolor="rgba(229,9,20,0.16)", line=dict(color="rgba(0,0,0,0)"), name="95% PI",
            )
        )
        st.plotly_chart(style_chart(fig_fc, 260, show_legend=True, margin=dict(l=8, r=8, t=20, b=26)), width="stretch", config=PLOT_CFG)

    m7_l, m7_r = st.columns(2, gap="small")
    with m7_l:
        with st.container(border=True, height=235):
            panel_title("M7 — AI Usage & Verification")
            st.markdown(
                """
                - **AI Helped:** Vectorized TZ parsing, DuckDB SQL (`sql/m3_12_questions.sql`), Welch/z-tests, OLS forecast, and FPDF memo.
                - **Verified:** Inline asserts (`0` NaT, `0` unmapped cities, `₹20,60,800` exact fixed cost) + pandas vs DuckDB exact match.
                - **Full log:** See `docs/ai_judgment.md`.
                """
            )
    with m7_r:
        with st.container(border=True, height=235):
            panel_title("M7 — Key Mistakes & Traps Caught")
            st.markdown(
                """
                1. **6-hr refund lag:** Linked `1,357` night refunds back to parent orders (`2.72%` vs `1.81%` GMV).
                2. **Dup count check:** Verified exact **`3,685`** after test filter (`3,702` raw), not `3,691`.
                3. **SUTVA dilution:** Reported **Variable CM** (`₹61.99 → ₹37.26`) alongside allocated CM.
                4. **Date format drift:** Auto-detected `v1.1` ISO timestamps vs Excel-reformatted `v1`.
                """
            )

    with st.container(border=True):
        panel_title("Ask the Data — Safe Read-Only DuckDB SQL")
        presets = {
            "Night vs Day CM Summary": """SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*) AS orders, ROUND(AVG(gmv), 2) AS aov,
       ROUND(AVG(variable_cm), 2) AS var_cm,
       ROUND(AVG(contribution_margin), 2) AS full_cm
FROM orders GROUP BY 1""",
            "City Night Margin by Promo": """SELECT city, promo_code, COUNT(*) AS orders,
       ROUND(AVG(discount), 2) AS avg_disc,
       ROUND(AVG(contribution_margin), 2) AS cm_per_order
FROM orders WHERE is_night GROUP BY 1, 2 ORDER BY 1, 3 DESC""",
            "Top 10 Night Power Users": """SELECT customer_id, city, experiment_group,
       COUNT(*) AS night_orders, ROUND(SUM(gmv), 0) AS night_gmv,
       ROUND(SUM(contribution_margin), 0) AS total_cm
FROM orders WHERE is_night GROUP BY 1, 2, 3 ORDER BY night_orders DESC LIMIT 10""",
        }
        choice = st.selectbox("Sample Question:", list(presets.keys()))
        sql_in = st.text_area("Read-only SQL over `orders` (max 200 rows):", value=presets[choice], height=120)
        if st.button("Run Safe Query", type="primary"):
            ok, msg = is_safe_select(sql_in)
            if not ok:
                st.error(f"Blocked: {msg}")
            else:
                try:
                    con = duckdb.connect(database=":memory:")
                    con.register("orders", orders_df)
                    res = con.execute(f"SELECT * FROM ({msg}) AS _q LIMIT 200").df()
                    con.close()
                    st.success(f"Returned {len(res)} row(s).")
                    st.dataframe(res, width="stretch", hide_index=True)
                except Exception as exc:
                    st.error(f"SQL error: {exc}")
