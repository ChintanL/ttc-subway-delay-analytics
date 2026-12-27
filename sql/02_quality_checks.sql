-- FAIL stops the pipeline. INFO is reported so readers can see what was cleaned or left out.
WITH n AS (
    SELECT (SELECT count(*) FROM stg_delays) AS staged,
           (SELECT count(*) FROM deduped)    AS kept,
           (SELECT count(*) FROM fact_delay) AS fact
), months AS (
    SELECT count(DISTINCT year * 100 + month) AS have,
           date_diff('month', min(date), max(date)) + 1 AS want
    FROM v_delay
)
SELECT 'Fact rows equal deduplicated rows' AS check_name, abs(kept - fact) AS value,
       CASE WHEN kept = fact THEN 'PASS' ELSE 'FAIL' END AS status FROM n
UNION ALL SELECT 'Delay minutes reconcile to staging after duplicates',
       abs((SELECT sum(min_delay) FROM deduped) - (SELECT sum(min_delay) FROM fact_delay)),
       CASE WHEN (SELECT sum(min_delay) FROM deduped) = (SELECT sum(min_delay) FROM fact_delay)
            THEN 'PASS' ELSE 'FAIL' END
UNION ALL SELECT 'Months with no records', want - have, CASE WHEN want = have THEN 'PASS' ELSE 'FAIL' END FROM months
UNION ALL SELECT 'Negative delay or gap values', count(*), CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'FAIL' END
       FROM fact_delay WHERE min_delay < 0 OR min_gap < 0
UNION ALL SELECT 'Raw rows', staged, 'INFO' FROM n
UNION ALL SELECT 'Exact duplicate rows removed', staged - kept, 'INFO' FROM n
UNION ALL SELECT 'Raw station spellings', count(DISTINCT raw_station), 'INFO' FROM stg_delays
UNION ALL SELECT 'Rows with a location that could not be mapped', count(*), 'INFO' FROM v_delay WHERE location_type = 'Unmapped'
UNION ALL SELECT 'Rows with an unknown line', count(*), 'INFO' FROM v_delay WHERE line = 'Unknown'
UNION ALL SELECT 'Rows with a code missing from the published list', count(*), 'INFO' FROM v_delay WHERE description = 'Not in the published code list'
UNION ALL SELECT 'Rows logged with zero delay minutes', count(*), 'INFO' FROM fact_delay WHERE min_delay = 0;
