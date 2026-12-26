-- Q11: raw rows stamped in UTC (ISO format ending in Z, all from legacy_pos)
SELECT COUNT(*) AS utc_rows,
       COUNT(*) FILTER (WHERE source_system = 'legacy_pos') AS from_legacy_pos
FROM raw_orders
WHERE created_at LIKE '%Z';
