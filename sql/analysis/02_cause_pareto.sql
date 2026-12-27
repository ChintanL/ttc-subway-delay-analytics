-- Which codes cost the most time? Last 24 months, with the running share of all minutes lost.
WITH recent AS (
    SELECT * FROM v_delay
    WHERE date > (SELECT max(date) - INTERVAL 24 MONTH FROM v_delay) AND is_delay = 1
), by_code AS (
    SELECT code, description, cause_group, count(*) AS delays, sum(min_delay) AS minutes_lost,
           round(avg(min_delay), 1) AS avg_delay, round(100 * avg(is_long_delay), 1) AS long_delay_pct
    FROM recent GROUP BY ALL
)
SELECT ROW_NUMBER() OVER w AS rank, *,
       round(100.0 * minutes_lost / sum(minutes_lost) OVER (), 1) AS share_pct,
       round(100.0 * sum(minutes_lost) OVER (w ROWS UNBOUNDED PRECEDING) / sum(minutes_lost) OVER (), 1) AS running_share_pct
FROM by_code
WINDOW w AS (ORDER BY minutes_lost DESC, code)
ORDER BY rank;
