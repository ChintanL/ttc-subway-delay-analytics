-- What explains the change in minutes lost from 2019 to 2024? Splits it into more delays vs longer delays.
WITH g AS (
    SELECT cause_group,
           count(*) FILTER (WHERE year = 2019)       AS n0, count(*) FILTER (WHERE year = 2024)       AS n1,
           sum(min_delay) FILTER (WHERE year = 2019) AS m0, sum(min_delay) FILTER (WHERE year = 2024) AS m1
    FROM v_delay WHERE is_delay = 1 GROUP BY cause_group
)
SELECT cause_group, n0 AS delays_2019, n1 AS delays_2024, m0 AS minutes_2019, m1 AS minutes_2024,
       m1 - m0                                            AS change_minutes,
       round((n1 - n0) * (m0 / n0 + m1 / n1) / 2)         AS from_more_delays,
       round((m1 / n1 - m0 / n0) * (n0 + n1) / 2)         AS from_longer_delays,
       round(100.0 * (m1 - m0) / sum(m1 - m0) OVER (), 1) AS share_of_change_pct
FROM g ORDER BY change_minutes DESC;
