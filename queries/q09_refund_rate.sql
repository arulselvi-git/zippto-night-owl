-- Q9: refunded GMV as % of GMV; refunds take the original order's night/day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       ROUND(SUM(gmv), 2) AS gmv,
       ROUND(SUM(refund_amount), 2) AS refunded,
       ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM orders
WHERE since_launch
GROUP BY period
ORDER BY period DESC;
