-- Q10: surplus copies of (order_id, status) in the raw file.
-- Refund rows use their own id (ending -R), so they are not confused with orders.
SELECT COUNT(*) AS raw_rows,
       COUNT(DISTINCT (order_id, status)) AS unique_rows,
       COUNT(*) - COUNT(DISTINCT (order_id, status)) AS duplicate_rows_removed
FROM raw_orders;
