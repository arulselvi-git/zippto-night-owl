-- Q3: share of delivered orders since launch placed 00:00-03:59 IST
SELECT COUNT(*) FILTER (WHERE is_night) AS night_orders,
       COUNT(*) AS all_orders,
       ROUND(100.0 * COUNT(*) FILTER (WHERE is_night) / COUNT(*), 4) AS night_share_pct
FROM orders
WHERE since_launch;
