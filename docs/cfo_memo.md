# MEMORANDUM — Zippto Night Owl: Strategic Recommendation

**TO:** Chief Financial Officer  
**FROM:** Data Analytics (Round 2 Submission — Dataset v1.1)  
**WINDOW:** 3 Aug – 22 Nov 2026 (`Asia/Kolkata`, Launch: 28 Sep 2026)  
**SCOPE:** `335,647` clean unique rows (`316,981` delivered orders; `29,343` Night Owl)

---

## DECISION

> **Do NOT roll out Free Night Delivery.** Transition Night Owl to **selective, ₹25-fee operations**: keep Bengaluru & Mumbai live (margin-positive at ₹25 fee), and consolidate dark stores (`4 → 2` per city) or tighten hours/MOV in Gurugram & Hyderabad.

## 3 Quantified Pieces of Evidence

1. **Night Owl is margin-negative overall (−₹21.52/order; −₹6.32 L in 8 weeks), driven by fixed store cost — not variable loss.**
   - Variable CM *before* fixed cost is **+₹48.71/order** (`₹113.71` net revenue − `₹58.00` rider − `₹7.00` packaging).
   - Fixed store-night cost (`₹2,300 × 16 stores × 56 nights = ₹20,60,800`, 0 zero-order nights, `₹70.23/order`) flips blended CM to **−₹21.52/order** vs **Daytime +₹97.17/order** since launch (**−₹24.36** after 22% refund reversal; **−₹34.44** if Zippto absorbs 100% of refunds).
   - At the **₹25 control fee**, **Bengaluru (+₹10.67/order, 45.0 vs 37.2 BE)** and **Mumbai (+₹4.52/order, 40.1 vs 37.1 BE)** are profitable, whereas **Gurugram (−₹37.26)** and **Hyderabad (−₹38.52; blended −₹52.14 — worst city)** bleed heavily.

2. **Free Night Delivery destroyed ₹24.73/order in variable margin while its order lift evaporated by Week 8.**
   - Randomized A/B test passed SRM (`p = 0.339`; `20,902` control vs `21,098` free_delivery) and pre-launch orders/GMV/CM balance (`p > 0.48`).
   - **Zero** conversion lift (`21.5%` vs `21.2%`, `p = 0.377`) and **zero** AOV lift (`₹475.5` vs `₹474.5`, `p = 0.707`).
   - Headline **+14.85%** order lift (`0.7467` vs `0.6501` night orders/assigned user, `p < 1e-9`) was a **novelty effect**: decayed linearly at **−4.26 pp/week** (`R² = 0.81, p = 0.0022`) from **+36.6% (Wk 1)** → **+7.5% (Wk 7, NS)** → **−0.03% (Wk 8, p = 0.994)**.
   - SUTVA-clean variable CM plunged from **₹61.99 → ₹37.26/order (−39.9%, p ≈ 0)** and **₹40.30 → ₹27.82/assigned user**.

3. **Demand is genuinely sticky (85.72% repeat), with NO daytime halo and higher refund/cancel friction.**
   - `8,968` unique users adopted Night Owl; **85.72%** (`7,687`) ordered 2+ times, and `1,971` power users (`5+`) drive **38.75%** of night orders.
   - DiD halo check shows slight, borderline-NS daytime cannibalization (**−0.053 day orders/user, `p = 0.089`**; ~`−₹44k` day CM over 8 weeks).
   - Night refund rate (**2.72%** of GMV / `4.62%` of orders vs Day **1.81%** / `3.01%`) and cancel rate (`4.10%` vs `2.51%`) are ~50–63% higher than daytime (after linking `1,357` night refunds shifted +6 hrs into `06:00–09:59` IST).

## Key Risks & Mitigations

| Risk | Evidence / Impact | Mitigation |
|---|---|---|
| Power-user churn on fee return | 1,971 power users drive 38.75% of volume | Replace blanket free delivery with **MOV > ₹699** or **Night Owl Pass (₹99/mo)** |
| Thin-city fixed cost drag | Gurugram + Hyderabad burn ₹5.29 L in 8 wks | Consolidate `4 → 2` hub dark stores per city or trim `02:00–03:59` low-volume window |
| Refund & promo leakage | 2.72% GMV refund rate; `NIGHT15` CM is −₹32.91/ord | Fix SKU stockouts/quality, cap `NIGHT15` to baskets ≥ ₹550, fix 6-hr refund lag in BI |
| Balance / forecast caveats | Tenure (`p=0.009`) & pre-active (`p=0.002`) slight diff | Run CUPED-adjusted check in next test; re-run 4-wk OLS forecast (~13,766 orders) weekly |
