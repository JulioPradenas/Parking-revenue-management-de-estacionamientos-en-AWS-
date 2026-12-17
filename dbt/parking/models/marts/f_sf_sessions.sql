{{ config(materialized='table') }}

SELECT
    t.meter_id,
    CAST(m.analysis_neighborhood AS VARCHAR(128)) AS zone_id,
    DATE_TRUNC('hour', t.session_start_ts) AS hour_ts,
    t.duration_min,
    t.revenue_usd
FROM {{ ref('stg_sf_transactions') }} AS t
INNER JOIN {{ source('bronze_parking', 'sf_meters_raw') }} AS m
    ON t.meter_id = CAST(m.post_id AS VARCHAR(64))
WHERE t.duration_min > 0
  AND t.revenue_usd >= 0
