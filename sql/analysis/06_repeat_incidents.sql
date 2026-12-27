-- How often does the same code hit the same station again within 60 minutes? Repeats suggest an unfixed cause.
WITH seq AS (
    SELECT cause_group, code, min_delay, occurred_at,
           LAG(occurred_at) OVER (PARTITION BY location_key, code ORDER BY occurred_at, delay_id) AS previous_at
    FROM v_delay
    WHERE is_delay = 1 AND location_type = 'Station'
)
SELECT cause_group, count(*) AS delays,
       count(*) FILTER (WHERE occurred_at - previous_at <= INTERVAL 60 MINUTE) AS repeats,
       round(100.0 * repeats / count(*), 1) AS repeat_pct,
       sum(min_delay) FILTER (WHERE occurred_at - previous_at <= INTERVAL 60 MINUTE) AS repeat_minutes
FROM seq GROUP BY cause_group ORDER BY repeat_pct DESC;
