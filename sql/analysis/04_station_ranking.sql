-- Which stations carry the most lost time, and has their rank moved? Last 12 months vs the 12 before.
WITH last_day AS (SELECT max(date) AS d FROM v_delay),
p AS (
    SELECT location,
           sum(min_delay) FILTER (WHERE date >  d - INTERVAL 12 MONTH) AS minutes_now,
           sum(is_delay)  FILTER (WHERE date >  d - INTERVAL 12 MONTH) AS delays_now,
           sum(is_long_delay) FILTER (WHERE date > d - INTERVAL 12 MONTH) AS long_now,
           sum(min_delay) FILTER (WHERE date <= d - INTERVAL 12 MONTH) AS minutes_before
    FROM v_delay, last_day
    WHERE location_type = 'Station' AND date > d - INTERVAL 24 MONTH
    GROUP BY location
)
SELECT RANK() OVER (ORDER BY minutes_now DESC) AS rank_now,
       RANK() OVER (ORDER BY minutes_before DESC) AS rank_before,
       location, delays_now, long_now, minutes_now, minutes_before,
       round(minutes_now / delays_now, 1) AS avg_delay
FROM p WHERE minutes_now > 0 ORDER BY rank_now, location;
