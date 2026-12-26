-- Q4: average order value (GMV, before discount and refunds)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       COUNT(*) AS orders,
       ROUND(AVG(gmv), 2) AS aov_inr
FROM orders
WHERE since_launch
GROUP BY period
ORDER BY period DESC;
