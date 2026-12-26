-- Q8: of customers with 1+ night order since launch, % with 2+
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,
       COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*), 4) AS repeat_rate_pct
FROM per_customer;
