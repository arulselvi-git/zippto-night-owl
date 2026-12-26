-- Q12: night orders per ASSIGNED user; LEFT JOIN keeps users with zero orders
WITH per_user AS (
    SELECT a.customer_id, a.experiment_group, COUNT(o.order_id) AS night_orders
    FROM assignments a
    LEFT JOIN orders o
           ON o.customer_id = a.customer_id AND o.is_night AND o.since_launch
    GROUP BY a.customer_id, a.experiment_group
),
groups AS (
    SELECT experiment_group, COUNT(*) AS assigned_users,
           SUM(night_orders) AS night_orders,
           AVG(night_orders) AS per_user
    FROM per_user
    GROUP BY experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
       ROUND(per_user, 6) AS night_orders_per_user,
       ROUND(100.0 * (per_user / (SELECT per_user FROM groups
                                  WHERE experiment_group = 'control') - 1), 4) AS lift_pct
FROM groups
ORDER BY experiment_group DESC;
