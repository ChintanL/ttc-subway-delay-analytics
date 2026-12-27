-- Star schema: one row in fact_delay per logged incident, exact duplicates removed.

-- Project assumption, not a TTC standard: a delay over 10 minutes is a "long" delay.
CREATE TABLE settings AS SELECT 10 AS long_delay_minutes;

CREATE TABLE deduped AS
SELECT * EXCLUDE (rn)
FROM (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY occurred_at, raw_station, code, min_delay, min_gap, bound, raw_line, vehicle
               ORDER BY source_file) AS rn
    FROM stg_delays)
WHERE rn = 1;

CREATE TABLE dim_date AS
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
       CAST(d AS DATE)                        AS date,
       year(d)                                AS year,
       quarter(d)                             AS quarter,
       month(d)                               AS month,
       strftime(d, '%b')                      AS month_name,
       isodow(d)                              AS weekday_number,
       dayname(d)                             AS weekday,
       isodow(d) >= 6                         AS is_weekend
FROM generate_series(
        (SELECT date_trunc('day', min(occurred_at)) FROM deduped),
        (SELECT date_trunc('day', max(occurred_at)) FROM deduped),
        INTERVAL 1 DAY) AS t(d);

CREATE TABLE dim_line AS
SELECT ROW_NUMBER() OVER (ORDER BY line) AS line_key,
       line,
       CASE line WHEN 'Line 1' THEN 'Yonge-University' WHEN 'Line 2' THEN 'Bloor-Danforth'
                 WHEN 'Line 3' THEN 'Scarborough RT (closed July 2023)' WHEN 'Line 4' THEN 'Sheppard'
                 ELSE line END AS line_name
FROM (SELECT DISTINCT line FROM deduped);

CREATE TABLE dim_location AS
SELECT ROW_NUMBER() OVER (ORDER BY location) AS location_key, location, location_type
FROM (SELECT DISTINCT location, location_type FROM deduped);

CREATE TABLE dim_cause AS
SELECT ROW_NUMBER() OVER (ORDER BY c.code) AS cause_key,
       c.code,
       COALESCE(r.description, 'Not in the published code list') AS description,
       COALESCE(r.cause_group, 'Other')                          AS cause_group
FROM (SELECT DISTINCT code FROM deduped) c
LEFT JOIN ref_codes r USING (code);

CREATE TABLE fact_delay AS
SELECT ROW_NUMBER() OVER (ORDER BY d.occurred_at, d.raw_station, d.code, d.vehicle, d.min_delay, d.min_gap,
                                   d.bound, d.raw_line)                   AS delay_id,
       CAST(strftime(d.occurred_at, '%Y%m%d') AS INTEGER) AS date_key,
       l.line_key, s.location_key, c.cause_key,
       d.occurred_at,
       hour(d.occurred_at)                                AS hour,
       d.min_delay, d.min_gap, d.bound, d.vehicle,
       CAST(d.min_delay > 0 AS INTEGER)                                   AS is_delay,
       CAST(d.min_delay > (SELECT long_delay_minutes FROM settings) AS INTEGER) AS is_long_delay
FROM deduped d
JOIN dim_line l     USING (line)
JOIN dim_location s USING (location, location_type)
JOIN dim_cause c    USING (code);

-- Flat view used by the analysis queries.
CREATE VIEW v_delay AS
SELECT f.*, dt.date, dt.year, dt.month, dt.weekday_number, dt.weekday, dt.is_weekend,
       l.line, s.location, s.location_type, c.code, c.description, c.cause_group
FROM fact_delay f
JOIN dim_date dt    USING (date_key)
JOIN dim_line l     USING (line_key)
JOIN dim_location s USING (location_key)
JOIN dim_cause c    USING (cause_key);
