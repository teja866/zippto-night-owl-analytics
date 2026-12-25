"""
Reusable Obsidian & Crimson theme, CSS, and Plotly helper builders for `streamlit/app.py`.

Why split this out?
- Keeps `streamlit/app.py` concise and focused on data logic & storytelling during a 20-minute walkthrough.
- Centralizes colors, card heights, and responsive rules in one place (no CSS sprawl).
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Color Palette (matches reference dark obsidian + vivid crimson aesthetic)
# ---------------------------------------------------------------------------
BG_DARK = "#0B0B0D"
RAIL_BG = "#0E0E11"
CARD_BG = "#141418"
CARD_BORDER = "#2A2A32"

CRIMSON = "#E50914"
CRIMSON_DARK = "#991B1B"
CRIMSON_MUTED = "#7F1D1D"
EMERALD = "#22C55E"
AMBER = "#F59E0B"
SLATE_LIGHT = "#94A3B8"
SLATE_MID = "#64748B"
SLATE_DARK = "#334155"
PLOT_BG = "rgba(0,0,0,0)"
GRID_COLOR = "rgba(255,255,255,0.06)"
PLOT_CFG = {"displayModeBar": False}

BAND_SHORT = {
    "00:00-01:59 (Early Night)": "00–02 Night",
    "02:00-03:59 (Late Night)": "02–04 Night",
    "06:00-11:59 (Morning)": "06–12 Morn",
    "12:00-16:59 (Afternoon)": "12–17 Aftn",
    "17:00-21:59 (Evening Peak)": "17–22 Eve",
    "22:00-23:59 (Late Evening)": "22–24 Late",
}


def inject_theme() -> None:
    """Inject a single, conflict-free stylesheet for the whole app."""
    st.markdown(
        """
        <style>
          /* ---- Cross-browser full-viewport canvas (overflow-x: clip preserves sticky!) ---- */
          *, *::before, *::after { box-sizing: border-box; }
          html, body, #root, .stApp, div[data-testid="stAppViewContainer"] {
            background-color: #0B0B0D !important;
            width: 100% !important;
            max-width: 100% !important;
            min-height: 100vh !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow-x: clip !important;
          }
          .stApp {
            background:
              radial-gradient(ellipse 58% 30% at 46% -8%, rgba(229, 9, 20, 0.16) 0%, transparent 72%),
              linear-gradient(180deg, #0B0B0D 0%, #09090B 100%) !important;
            color: #F8FAFC;
          }
          section[data-testid="stMain"],
          main#stMain {
            flex: 1 1 0% !important;
            width: 100% !important;
            min-width: 0 !important;
            max-width: none !important;
            margin: 0 !important;
            overflow-x: clip !important;
            outline: none !important;
          }
          section[data-testid="stMain"]:focus,
          section[tabindex]:focus,
          div[data-testid="stMainBlockContainer"]:focus {
            outline: none !important;
            box-shadow: none !important;
          }
          div[data-testid="stMainBlockContainer"],
          .block-container {
            max-width: 100% !important;
            width: 100% !important;
            min-width: 0 !important;
            padding: 0.85rem clamp(0.9rem, 1.4vw, 1.65rem) 1.0rem clamp(0.9rem, 1.4vw, 1.65rem) !important;
            margin: 0 !important;
          }
          div[data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"],
          div[data-testid="stMainBlockContainer"] > div > div[data-testid="stVerticalBlock"] {
            gap: 0.90rem !important;
          }
          div[data-testid="stHorizontalBlock"] {
            width: 100% !important;
            min-width: 0 !important;
            align-items: stretch !important;
            gap: 0.85rem !important;
          }
          div[data-testid="stMainBlockContainer"] div[data-testid="stExpander"] {
            margin-top: 8px !important;
          }
          div[data-testid="stColumn"] { min-width: 0 !important; }
          div[data-testid="stPlotlyChart"],
          div[data-testid="stPlotlyChart"] > div,
          div[data-testid="stPlotlyChart"] iframe {
            width: 100% !important;
            max-width: 100% !important;
          }

          /* Slim dark scrollbars */
          ::-webkit-scrollbar { width: 6px; height: 6px; }
          ::-webkit-scrollbar-track { background: transparent; }
          ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.14); border-radius: 99px; }
          ::-webkit-scrollbar-thumb:hover { background: rgba(229,9,20,0.55); }

          /* Collapse empty top chrome; keep Deploy & Menu hidden */
          header[data-testid="stHeader"],
          .stAppHeader {
            height: 0 !important;
            min-height: 0 !important;
            background: transparent !important;
            border: none !important;
            overflow: visible !important;
            pointer-events: none !important;
          }
          div[data-testid="stAppDeployButton"],
          div[data-testid="stMainMenu"],
          span[data-testid="stMainMenu"] {
            display: none !important;
          }

          /* ---- Fixed Left Navigation Rail (#0E0E11) ---- */
          section[data-testid="stSidebar"] {
            background: #0E0E11 !important;
            border-right: 1px solid #222229 !important;
          }
          @media (min-width: 769px) {
            section[data-testid="stSidebar"] {
              position: sticky !important;
              top: 0 !important;
              height: 100vh !important;
              flex: 0 0 262px !important;
              width: 262px !important;
              min-width: 262px !important;
              max-width: 262px !important;
              transform: none !important;
              visibility: visible !important;
              margin: 0 !important;
              overflow-y: auto !important;
              overflow-x: hidden !important;
              z-index: 100 !important;
            }
            header[data-testid="stHeader"] button,
            div[data-testid="stSidebarCollapseButton"],
            button[data-testid="stSidebarCollapseButton"],
            div[data-testid="stExpandSidebarButton"],
            button[data-testid="stExpandSidebarButton"],
            div[data-testid="collapsedControl"] {
              display: none !important;
            }
          }
          section[data-testid="stSidebar"] > div:first-child {
            padding: 1.05rem 0.85rem 1.0rem 0.85rem !important;
          }
          section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.72rem !important;
          }
          section[data-testid="stSidebar"] hr {
            margin: 0.75rem 0 !important;
            border-color: #26262E !important;
          }

          /* Nav pills (active = crimson gradient; radio dots visually hidden, a11y kept) */
          .st-key-nav_radio div[role="radiogroup"] { gap: 7px !important; }
          .st-key-nav_radio div[role="radiogroup"] label {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 9px;
            padding: 8px 12px !important;
            margin: 0 !important;
            width: 100% !important;
            display: flex !important;
            align-items: center !important;
            cursor: pointer;
            transition: background 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
          }
          .st-key-nav_radio div[role="radiogroup"] label:hover {
            background: rgba(255,255,255,0.05);
            border-color: #2A2A32;
          }
          .st-key-nav_radio div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(90deg, #E50914 0%, #B91C1C 100%);
            border-color: rgba(252,165,165,0.5);
            box-shadow: 0 2px 16px rgba(229,9,20,0.38);
          }
          .st-key-nav_radio div[role="radiogroup"] label p {
            font-size: 0.87rem !important;
            font-weight: 500 !important;
            color: #CBD5E1 !important;
            margin: 0 !important;
            line-height: 1.25 !important;
          }
          .st-key-nav_radio div[role="radiogroup"] label:has(input:checked) p {
            color: #FFFFFF !important;
            font-weight: 700 !important;
          }
          .st-key-nav_radio div[role="radiogroup"] label > span:first-child {
            position: absolute !important;
            width: 1px !important;
            height: 1px !important;
            margin: -1px !important;
            padding: 0 !important;
            overflow: hidden !important;
            clip: rect(0,0,0,0) !important;
            border: 0 !important;
          }
          .st-key-nav_radio div[role="radiogroup"] label > div > div:first-child {
            display: none !important;
          }
          .st-key-nav_radio div[role="radiogroup"] label:focus-within:not(:has(input:checked)) {
            outline: 1.5px solid rgba(248,113,113,0.65) !important;
            outline-offset: 2px !important;
          }
          .st-key-nav_radio div[role="radiogroup"] label:has(input:checked):focus-within {
            outline: none !important;
          }

          /* Compact filter expander inside sidebar (crisp gaps, zero chip truncation) */
          section[data-testid="stSidebar"] div[data-testid="stExpander"] {
            margin-top: 4px !important;
          }
          section[data-testid="stSidebar"] div[data-testid="stExpander"] details {
            background: rgba(255,255,255,0.025) !important;
            border: 1px solid #26262E !important;
            border-radius: 11px !important;
          }
          section[data-testid="stSidebar"] div[data-testid="stExpander"] details > div {
            padding: 0.65rem 0.60rem 0.75rem 0.60rem !important;
          }
          section[data-testid="stSidebar"] div[data-testid="stExpander"] [data-testid="stVerticalBlock"] {
            gap: 0.80rem !important;
          }
          section[data-testid="stSidebar"] span[data-baseweb="tag"] {
            height: 22px !important;
            font-size: 0.70rem !important;
            padding: 0 7px !important;
            margin: 2px !important;
            max-width: none !important;
          }
          section[data-testid="stSidebar"] span[data-baseweb="tag"] span {
            max-width: none !important;
            overflow: visible !important;
            text-overflow: unset !important;
          }
          section[data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p {
            font-size: 0.73rem !important;
            font-weight: 600 !important;
            color: #94A3B8 !important;
            margin-bottom: 4px !important;
          }

          .sb-brand-top {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 2px 4px 12px 4px;
            margin-bottom: 12px;
            border-bottom: 1px solid #26262E;
          }
          .sb-logo {
            width: 32px;
            height: 32px;
            border-radius: 8px;
            background: linear-gradient(135deg, #E50914 0%, #991B1B 100%);
            color: #FFFFFF;
            font-weight: 900;
            font-size: 1.12rem;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 14px rgba(229,9,20,0.38);
            flex-shrink: 0;
          }
          .sb-brand-name { font-size: 0.96rem; font-weight: 800; color: #FFFFFF; letter-spacing: 0.06em; line-height: 1.1; }
          .sb-brand-tag  { font-size: 0.68rem; color: #94A3B8; line-height: 1.2; }

          .sb-badge-footer {
            background: #141418;
            border: 1px solid #2A2A32;
            border-radius: 11px;
            padding: 12px 10px;
            margin-top: 14px;
            text-align: center;
          }
          .sb-badge-z {
            font-size: 1.55rem;
            font-weight: 900;
            color: #E50914;
            line-height: 1.0;
            text-shadow: 0 0 16px rgba(229,9,20,0.40);
          }
          .sb-badge-src {
            font-size: 0.70rem;
            font-weight: 600;
            color: #E2E8F0;
            margin-top: 4px;
          }
          .sb-badge-meta {
            font-size: 0.65rem;
            color: #94A3B8;
            margin-top: 2px;
          }

          /* ---- Hero Header Banner + Top-Right Filter Pill (Matched 84px) ---- */
          .st-key-hero_card,
          .st-key-hero_card > div[data-testid="stVerticalBlockBorderWrapper"] {
            height: 84px !important;
            min-height: 84px !important;
            max-height: 84px !important;
            margin: 0 0 8px 0 !important;
            padding: 0 !important;
            border: none !important;
            background: transparent !important;
            box-shadow: none !important;
            overflow: hidden !important;
          }
          .st-key-hero_card div[data-testid="stVerticalBlock"],
          .st-key-hero_card div[data-testid="stElementContainer"] {
            margin: 0 !important;
            padding: 0 !important;
            gap: 0 !important;
          }
          .hero-banner {
            background:
              radial-gradient(circle at 8% 50%, rgba(229,9,20,0.28) 0%, transparent 44%),
              radial-gradient(circle at 92% 45%, rgba(229,9,20,0.14) 0%, transparent 38%),
              linear-gradient(100deg, #160A0C 0%, #141418 48%, #0B0B0D 100%);
            border: 1px solid #2A2A32;
            border-radius: 14px;
            padding: 10px 24px;
            height: 84px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.06), 0 6px 22px rgba(0,0,0,0.40);
          }
          .hero-kicker-red {
            font-size: 1.55rem;
            font-weight: 900;
            color: #E50914;
            letter-spacing: 0.08em;
            line-height: 1.0;
            text-shadow: 0 0 22px rgba(229,9,20,0.45);
          }
          .hero-title {
            font-size: clamp(1.00rem, 1.15vw, 1.24rem);
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: -0.01em;
            line-height: 1.12;
            margin-top: 2px;
          }
          .hero-subtitle {
            font-size: clamp(0.75rem, 0.82vw, 0.86rem);
            color: #9CA3AF;
            margin-top: 4px;
            line-height: 1.2;
          }
          .hero-pill-tag {
            background: rgba(229,9,20,0.14);
            border: 1px solid rgba(229,9,20,0.48);
            color: #FCA5A5;
            font-size: 0.70rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            padding: 6px 12px;
            border-radius: 999px;
            white-space: nowrap;
          }

          .st-key-window_pill,
          .st-key-window_pill > div[data-testid="stVerticalBlockBorderWrapper"] {
            height: 84px !important;
            min-height: 84px !important;
            max-height: 84px !important;
            margin: 0 0 8px 0 !important;
            background: #141418 !important;
            border: 1px solid #2A2A32 !important;
            border-radius: 14px !important;
            padding: 8px 14px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            overflow: hidden !important;
          }
          .st-key-window_pill div[data-testid="stVerticalBlock"] { gap: 0 !important; }
          .st-key-window_pill label p {
            font-size: 0.68rem !important;
            font-weight: 700 !important;
            color: #94A3B8 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            margin-bottom: 3px !important;
          }
          .st-key-window_pill div[data-baseweb="select"] * { font-size: 0.84rem !important; }

          /* ---- Top KPI Strip (4 Equal Cards, Icon on RIGHT, Delta Below) ---- */
          .kpi-card {
            background: linear-gradient(155deg, #17171C 0%, #141418 100%);
            border: 1px solid #2A2A32;
            border-radius: 14px;
            padding: 12px 17px;
            height: 96px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.04), 0 6px 18px rgba(0,0,0,0.34);
            transition: border-color 0.16s ease;
          }
          .kpi-card:hover { border-color: rgba(229,9,20,0.52); }
          .kpi-left { min-width: 0; flex: 1; }
          .kpi-label {
            font-size: 0.74rem;
            font-weight: 600;
            color: #9CA3AF;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
          }
          .kpi-value {
            font-size: clamp(1.50rem, 1.85vw, 1.95rem);
            font-weight: 800;
            color: #FFFFFF;
            line-height: 1.15;
            margin-top: 3px;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
          }
          .kpi-delta-pos, .kpi-delta-neg, .kpi-delta-neu {
            font-size: 0.74rem;
            font-weight: 600;
            margin-top: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
          }
          .kpi-delta-pos { color: #22C55E; }
          .kpi-delta-neg { color: #FB7185; }
          .kpi-delta-neu { color: #94A3B8; }
          .kpi-icon-right {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background: rgba(229,9,20,0.12);
            border: 1px solid rgba(229,9,20,0.32);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.32rem;
            flex-shrink: 0;
          }

          /* ---- Dark Bento Panel Cards ---- */
          div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #141418 !important;
            border: 1px solid #2A2A32 !important;
            border-radius: 14px !important;
            padding: 12px 14px 10px 14px !important;
            margin-bottom: 10px !important;
            overflow: hidden !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.04), 0 6px 20px rgba(0,0,0,0.32) !important;
          }
          .panel-title {
            font-size: 0.88rem;
            font-weight: 700;
            color: #F3F4F6;
            margin: 0 0 4px 0;
            display: flex;
            align-items: center;
            gap: 8px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
          }
          .panel-bar {
            width: 3.5px;
            height: 14px;
            border-radius: 2px;
            background: #E50914;
            display: inline-block;
            flex-shrink: 0;
          }

          /* ---- Key Insights Crimson-Tinted Callout Card ---- */
          .st-key-insights_card,
          .st-key-insights_card > div[data-testid="stVerticalBlockBorderWrapper"] {
            background: linear-gradient(155deg, rgba(185,28,28,0.30) 0%, #170C0E 52%, #110D10 100%) !important;
            border: 1px solid rgba(229,9,20,0.62) !important;
            border-radius: 14px !important;
            box-shadow: inset 0 1px 0 rgba(255,150,160,0.12), 0 0 24px rgba(229,9,20,0.18) !important;
          }
          .insights-inner {
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding: 2px 4px;
          }
          .insights-head {
            font-size: 0.96rem;
            font-weight: 800;
            color: #FFFFFF;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 7px;
          }
          .insights-inner ul { list-style: none; padding: 0; margin: 0; }
          .insights-inner li {
            font-size: clamp(0.73rem, 0.78vw, 0.82rem);
            line-height: 1.38;
            color: #E5E7EB;
            margin-bottom: 7px;
            padding-left: 14px;
            position: relative;
          }
          .insights-inner li:last-child { margin-bottom: 0; }
          .insights-inner li::before {
            content: "";
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #E50914;
            position: absolute;
            left: 0;
            top: 0.45em;
          }
          .hl { color: #FF6B74; font-weight: 700; }

          /* ---- Callout Strips & Wrapped M3 Table ---- */
          .verdict-strip {
            background: linear-gradient(95deg, rgba(229,9,20,0.18), rgba(20,20,24,0.96));
            border: 1px solid rgba(229,9,20,0.45);
            border-left: 4px solid #E50914;
            border-radius: 11px;
            padding: 12px 16px;
            margin: 2px 0 12px 0;
            font-size: 0.86rem;
            line-height: 1.48;
            color: #F3F4F6;
          }
          .note-strip {
            background: #141418;
            border: 1px solid #2A2A32;
            border-left: 4px solid #E50914;
            border-radius: 10px;
            padding: 10px 14px;
            margin: 4px 0 10px 0;
            font-size: 0.85rem;
            line-height: 1.45;
          }
          .q12-wrap { overflow-x: auto; border-radius: 10px; border: 1px solid #26262E; }
          .q12-tbl { width: 100%; border-collapse: collapse; font-size: 0.82rem; background: #101014; }
          .q12-tbl th {
            background: #18181F; color: #94A3B8; font-size: 0.70rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.04em; text-align: left;
            padding: 10px 11px; border-bottom: 1px solid #2A2A32;
          }
          .q12-tbl td {
            padding: 9px 11px; color: #E5E7EB; border-bottom: 1px solid #1E1E25;
            vertical-align: top; line-height: 1.42;
          }
          .q12-tbl tr:hover td { background: rgba(229,9,20,0.06); }
          .q12-id { color: #FF6B74; font-weight: 700; white-space: nowrap; }
          .q12-cat { color: #94A3B8; font-weight: 600; white-space: nowrap; }
          .q12-hl { color: #FFFFFF; font-weight: 600; }

          /* ---- Mobile Responsive (<= 768px) ---- */
          @media (max-width: 768px) {
            header[data-testid="stHeader"] button {
              display: inline-flex !important;
              align-items: center !important;
              justify-content: center !important;
              visibility: visible !important;
              opacity: 1 !important;
              pointer-events: auto !important;
              position: fixed !important;
              top: 9px !important;
              left: 10px !important;
              width: 34px !important;
              height: 34px !important;
              z-index: 999999 !important;
              background: rgba(20,20,24,0.96) !important;
              border: 1px solid rgba(229,9,20,0.65) !important;
              border-radius: 9px !important;
              color: #FFFFFF !important;
            }
            section[data-testid="stSidebar"][aria-expanded="true"] {
              flex: 0 0 256px !important; width: 256px !important;
              min-width: 256px !important; max-width: 256px !important;
            }
            section[data-testid="stSidebar"][aria-expanded="false"] {
              flex: 0 0 0px !important; width: 0px !important;
              min-width: 0px !important; max-width: 0px !important;
              margin: 0 !important; padding: 0 !important; border: none !important; overflow: hidden !important;
            }
            div[data-testid="stMainBlockContainer"], .block-container {
              padding: 3.35rem 0.75rem 1.0rem 0.75rem !important;
            }
            div[data-testid="stHorizontalBlock"] {
              flex-direction: column !important;
              gap: 0.65rem !important;
            }
            div[data-testid="stColumn"] { width: 100% !important; flex: 1 1 100% !important; }
            .st-key-hero_card, .st-key-hero_card > div[data-testid="stVerticalBlockBorderWrapper"],
            .st-key-window_pill, .st-key-window_pill > div[data-testid="stVerticalBlockBorderWrapper"],
            .hero-banner { height: auto !important; min-height: 76px !important; max-height: none !important; }
            .hero-banner { flex-direction: column; align-items: flex-start; gap: 8px; padding: 12px 14px; }
            .kpi-card { height: auto; min-height: 92px; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def panel_title(text: str) -> None:
    """Consistent red accent bar heading inside every bento panel."""
    st.markdown(f'<div class="panel-title"><span class="panel-bar"></span>{text}</div>', unsafe_allow_html=True)


def render_kpi_card(label: str, value: str, delta: str, icon: str, tone: str = "neu") -> None:
    """Render one reference-style dark KPI card with icon on the right & delta below."""
    cls = {"pos": "kpi-delta-pos", "neg": "kpi-delta-neg"}.get(tone, "kpi-delta-neu")
    st.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-left">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="{cls}">{delta}</div>
          </div>
          <div class="kpi-icon-right">{icon}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_chart(
    fig: go.Figure,
    height: int = 196,
    show_legend: bool = False,
    margin: dict | None = None,
) -> go.Figure:
    """Apply clean dark obsidian layout to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        margin=margin or dict(l=6, r=8, t=6, b=20),
        font=dict(family="sans-serif", size=11, color="#E5E7EB"),
        showlegend=show_legend,
        legend_title_text="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
    )
    fig.update_xaxes(gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, tickfont=dict(size=10, color="#9CA3AF"))
    fig.update_yaxes(gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, tickfont=dict(size=10, color="#9CA3AF"))
    return fig


def make_donut(
    labels: list[str],
    values: list[float],
    colors: list[str],
    center_top: str,
    center_sub: str,
    height: int = 196,
    show_slice_pct: bool = True,
) -> go.Figure:
    """Thick donut chart with center callout & non-overlapping right vertical legend."""
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.56,
            domain=dict(x=[0.0, 0.56], y=[0.03, 0.97]),
            marker=dict(colors=colors, line=dict(color=CARD_BG, width=2)),
            textinfo="percent" if show_slice_pct else "none",
            textposition="inside",
            insidetextorientation="horizontal",
            textfont=dict(color="#FFFFFF", size=10),
            sort=False,
        )
    )
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        margin=dict(l=0, r=2, t=2, b=2),
        showlegend=True,
        legend=dict(
            orientation="v",
            x=0.60,
            y=0.50,
            xanchor="left",
            yanchor="middle",
            font=dict(size=10.5, color="#E5E7EB"),
        ),
        annotations=[
            dict(
                text=f"<b>{center_top}</b><br><span style='font-size:10px;color:#9CA3AF'>{center_sub}</span>",
                x=0.28,
                y=0.50,
                xanchor="center",
                yanchor="middle",
                showarrow=False,
                font=dict(size=13, color="#FFFFFF"),
            )
        ],
    )
    return fig
