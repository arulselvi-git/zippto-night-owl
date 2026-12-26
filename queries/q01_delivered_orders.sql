-- Q1: delivered orders after cleaning, all 16 weeks
SELECT COUNT(DISTINCT order_id) AS delivered_orders
FROM orders;
