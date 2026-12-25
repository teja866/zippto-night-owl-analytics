-- ============================================================================
-- M3: Zippto Night Owl — The 12 Official Business Questions (DuckDB SQL)
-- Source definitions: data/raw/questions.md (v1.1)
--
-- Shared definitions:
--   * Night        = orders placed 00:00–03:59 IST (`is_night = TRUE`).
--   * Day          = all other hours (`is_night = FALSE`).
--   * Since launch = `date_ist >= '2026-09-28'` (Week 9+, 56 nights).
--   * Core table   = `orders` (`data/processed/orders_economics.parquet`):
--       cleaned, test removed, deduplicated (app > legacy_pos),
--       canonical cities, IST timestamps, linked `-R` refund rows.
--   * Audit table  = `m1_audit` (`data/processed/m1_audit_log.csv`) for raw counts.
--   * Ledger table = `store_night_ledger` (`data/processed/store_night_ledger.csv`)
--       for Rs 2,300/store-night fixed cost incl. zero-order store-nights.
--   * Exp users    = `experiment_users` (`data/raw/experiment_assignment.csv`, 42k).
-- ============================================================================

-- Q01: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders_all_16_wks
FROM orders
WHERE is_delivered;

-- Q02: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
WITH deliv_gmv AS (
    SELECT city, SUM(gmv) AS gross_gmv_inr
    FROM orders
    WHERE is_delivered AND is_launch_period
    GROUP BY city
),
refunds_linked AS (
    SELECT city, SUM(refund_gmv_linked) AS refund_gmv_inr
    FROM orders
    WHERE is_delivered AND is_launch_period
    GROUP BY city
)
SELECT
    RANK() OVER (ORDER BY (d.gross_gmv_inr + r.refund_gmv_inr) DESC) AS city_rank,
    d.city,
    ROUND(d.gross_gmv_inr, 2) AS gross_gmv_inr,
    ROUND(r.refund_gmv_inr, 2) AS refund_gmv_inr,
    ROUND(d.gross_gmv_inr + r.refund_gmv_inr, 2) AS net_gmv_inr
FROM deliv_gmv d
JOIN refunds_linked r USING (city)
ORDER BY city_rank;

-- Q03: What share of orders since launch are night orders (%)?
SELECT
    COUNT(*) FILTER (WHERE is_night) AS night_orders,
    COUNT(*) FILTER (WHERE NOT is_night) AS day_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_night) / COUNT(*), 2) AS night_order_share_pct
FROM orders
WHERE is_delivered AND is_launch_period;

-- Q04: What is the average order value (GMV) of night orders and of day orders since launch?
SELECT
    CASE WHEN is_night THEN 'Night (00:00-03:59 IST)' ELSE 'Day (Other Hours IST)' END AS period,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr
FROM orders
WHERE is_delivered AND is_launch_period
GROUP BY 1
ORDER BY 1 DESC;

-- Q05: What is the on-time % (delivered within promised minutes) for night and day orders since launch?
SELECT
    CASE WHEN is_night THEN 'Night (00:00-03:59 IST)' ELSE 'Day (Other Hours IST)' END AS period,
    COUNT(*) AS delivered_orders,
    COUNT(*) FILTER (WHERE on_time = 1) AS on_time_orders,
    ROUND(100.0 * AVG(on_time), 2) AS on_time_pct,
    ROUND(AVG(promised_minutes), 1) AS avg_promised_min,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min
FROM orders
WHERE is_delivered AND is_launch_period
GROUP BY 1
ORDER BY 1 DESC;

-- Q06: What is the contribution margin per order for night and for day orders since launch
--      (net revenue after discounts - rider - packaging - night store cost incl. zero-order nights)?
WITH fixed_store AS (
    SELECT SUM(fixed_cost_inr) AS total_night_store_cost_inr,
           COUNT(*) AS total_store_nights,
           SUM(CASE WHEN is_zero_order_night THEN 1 ELSE 0 END) AS zero_order_nights
    FROM store_night_ledger
),
period_agg AS (
    SELECT
        is_night,
        COUNT(*) AS delivered_orders,
        AVG(net_revenue) AS avg_net_rev,
        AVG(rider_cost) AS avg_rider_cost,
        AVG(packaging_cost) AS avg_pkg_cost,
        SUM(variable_cm) AS total_variable_cm
    FROM orders
    WHERE is_delivered AND is_launch_period
    GROUP BY is_night
)
SELECT
    CASE WHEN p.is_night THEN 'Night (00:00-03:59 IST)' ELSE 'Day (Other Hours IST)' END AS period,
    p.delivered_orders,
    ROUND(p.avg_net_rev, 2) AS avg_net_rev_inr,
    ROUND(p.avg_rider_cost, 2) AS avg_rider_cost_inr,
    ROUND(p.avg_pkg_cost, 2) AS avg_pkg_cost_inr,
    ROUND(CASE WHEN p.is_night THEN f.total_night_store_cost_inr / p.delivered_orders ELSE 0.0 END, 2) AS avg_store_cost_incl_zero_inr,
    ROUND(p.total_variable_cm / p.delivered_orders, 2) AS variable_cm_per_order_inr,
    ROUND((p.total_variable_cm - CASE WHEN p.is_night THEN f.total_night_store_cost_inr ELSE 0.0 END) / p.delivered_orders, 2) AS cm_per_order_inr,
    ROUND(p.total_variable_cm - CASE WHEN p.is_night THEN f.total_night_store_cost_inr ELSE 0.0 END, 2) AS total_cm_inr,
    CASE WHEN p.is_night THEN f.zero_order_nights ELSE 0 END AS zero_order_store_nights
FROM period_agg p
CROSS JOIN fixed_store f
ORDER BY 1 DESC;

-- Q07: Which city has the most negative contribution margin per night order?
WITH city_fixed AS (
    SELECT city, SUM(fixed_cost_inr) AS fixed_cost_inr
    FROM store_night_ledger
    GROUP BY city
),
city_night AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(variable_cm) AS total_variable_cm
    FROM orders
    WHERE is_delivered AND is_launch_period AND is_night
    GROUP BY city
)
SELECT
    n.city,
    n.night_orders,
    ROUND(f.fixed_cost_inr / n.night_orders, 2) AS avg_store_cost_inr,
    ROUND(n.total_variable_cm / n.night_orders, 2) AS avg_variable_cm_inr,
    ROUND((n.total_variable_cm - f.fixed_cost_inr) / n.night_orders, 2) AS cm_per_night_order_inr,
    ROUND(n.total_variable_cm - f.fixed_cost_inr, 2) AS total_night_cm_inr
FROM city_night n
JOIN city_fixed f USING (city)
ORDER BY cm_per_night_order_inr ASC;

-- Q08: Night repeat rate — of customers with >=1 night order since launch, what % placed 2+?
WITH user_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE is_delivered AND is_launch_period AND is_night
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers_2plus,
    ROUND(100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*), 2) AS night_repeat_rate_pct
FROM user_night;

-- Q09: Refund rate (refunded GMV as % of GMV) for night and for day orders since launch.
SELECT
    CASE WHEN is_night THEN 'Night (00:00-03:59 IST)' ELSE 'Day (Other Hours IST)' END AS period,
    COUNT(*) AS delivered_orders,
    COUNT(*) FILTER (WHERE has_refund) AS refunded_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(SUM(ABS(refund_gmv_linked)), 2) AS refunded_gmv_inr,
    ROUND(100.0 * SUM(ABS(refund_gmv_linked)) / SUM(gmv), 2) AS refund_rate_gmv_pct
FROM orders
WHERE is_delivered AND is_launch_period
GROUP BY 1
ORDER BY 1 DESC;

-- Q10: How many duplicate order rows did you remove? (After removing is_test == True)
SELECT
    rows_before,
    rows_after,
    ABS(rows_delta) AS duplicate_rows_removed,
    detail
FROM m1_audit
WHERE step = '05_deduplicate_order_id';

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT
    rows_before AS total_raw_rows,
    CAST(regexp_extract(detail, 'Converted (\d+) legacy_pos UTC', 1) AS INT) AS raw_utc_rows,
    ROUND(100.0 * CAST(regexp_extract(detail, 'Converted (\d+) legacy_pos UTC', 1) AS INT) / rows_before, 2) AS utc_share_pct
FROM m1_audit
WHERE step = '02_fix_timezones_ist';

-- Q12: Experiment — night orders per assigned user (free_delivery vs control) since launch & % lift.
WITH arm_users AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM experiment_users
    GROUP BY experiment_group
),
arm_orders AS (
    SELECT experiment_group, COUNT(*) AS night_orders
    FROM orders
    WHERE is_delivered AND is_launch_period AND is_night
    GROUP BY experiment_group
),
combined AS (
    SELECT
        u.experiment_group,
        u.assigned_users,
        o.night_orders,
        o.night_orders * 1.0 / u.assigned_users AS orders_per_assigned_user
    FROM arm_users u
    JOIN arm_orders o USING (experiment_group)
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(orders_per_assigned_user, 4) AS orders_per_assigned_user,
    ROUND(100.0 * (
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN orders_per_assigned_user END) OVER ()
        / MAX(CASE WHEN experiment_group = 'control' THEN orders_per_assigned_user END) OVER () - 1.0
    ), 2) AS pct_lift_vs_control
FROM combined
ORDER BY experiment_group DESC;
