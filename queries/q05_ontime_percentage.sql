-- Q5: on time means delivered_minutes <= promised_minutes
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes) AS on_time_orders,
       ROUND(100.0 * COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes)
             / COUNT(*), 4) AS on_time_pct
FROM orders
WHERE since_launch
GROUP BY period
ORDER BY period DESC;
