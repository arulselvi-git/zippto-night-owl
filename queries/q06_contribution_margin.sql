-- Q6: contribution margin per order, night vs day, since launch
WITH params AS (SELECT * FROM cost_params),
-- contribution of every order before the fixed night store cost
order_margin AS (
    SELECT o.city, o.store_id, o.order_date_ist, o.is_night,
           p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee
           - r.rider_cost_per_order - p.packaging_cost_per_order AS margin
    FROM orders o
    JOIN rider_cost r ON r.hour = o.hour_ist
    CROSS JOIN params p
    WHERE o.since_launch
),
-- every night-enabled store x every night since launch, even with zero orders
store_nights AS (
    SELECT s.store_id, s.city, d.night_date
    FROM stores s
    CROSS JOIN (
        SELECT CAST(x AS DATE) AS night_date
        FROM generate_series(TIMESTAMP '2026-09-28',
                             (SELECT CAST(MAX(order_date_ist) AS TIMESTAMP) FROM orders),
                             INTERVAL 1 DAY) AS t(x)
    ) d
    WHERE s.night_enabled
),
totals AS (
    SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
           COUNT(*) AS orders, SUM(margin) AS margin_before_store_cost
    FROM order_margin
    GROUP BY period
),
night_fixed AS (
    SELECT COUNT(*) * MAX(p.night_store_cost_per_store_per_night_inr) AS store_cost
    FROM store_nights CROSS JOIN params p
)
SELECT t.period, t.orders,
       ROUND(t.margin_before_store_cost, 2) AS margin_before_store_cost,
       CASE WHEN t.period = 'night' THEN f.store_cost ELSE 0 END AS night_store_cost,
       ROUND((t.margin_before_store_cost
              - CASE WHEN t.period = 'night' THEN f.store_cost ELSE 0 END)
             / t.orders, 4) AS cm_per_order_inr
FROM totals t CROSS JOIN night_fixed f
ORDER BY t.period DESC;
