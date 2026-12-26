-- Q2: net GMV (GMV - refunds) by city since launch, ranked.
-- refund_amount is already attached once per order, so no join can double it.
SELECT RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS city_rank,
       city,
       ROUND(SUM(gmv), 2) AS gmv,
       ROUND(SUM(refund_amount), 2) AS refunds,
       ROUND(SUM(gmv - refund_amount), 2) AS net_gmv
FROM orders
WHERE since_launch
GROUP BY city
ORDER BY city_rank;
