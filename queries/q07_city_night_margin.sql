-- Q7: night contribution margin per order by city (most negative first)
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
night_orders AS (
    SELECT city, COUNT(*) AS orders, SUM(margin) AS margin
    FROM order_margin
    WHERE is_night
    GROUP BY city
),
night_fixed AS (
    SELECT n.city, COUNT(*) AS store_nights,
           COUNT(*) * MAX(p.night_store_cost_per_store_per_night_inr) AS store_cost
    FROM store_nights n CROSS JOIN params p
    GROUP BY n.city
)
SELECT f.city, o.orders AS night_orders, f.store_nights,
       ROUND((o.margin - f.store_cost) / o.orders, 4) AS cm_per_night_order_inr
FROM night_fixed f
JOIN night_orders o ON o.city = f.city
ORDER BY cm_per_night_order_inr;
