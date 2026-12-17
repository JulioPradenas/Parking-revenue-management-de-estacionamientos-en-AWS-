{{ config(materialized='table') }}

SELECT
    t.meter_id,
    m.zone_id,
    TIMESTAMP_TRUNC(t.session_start_ts, HOUR) AS hour_ts,
    t.duration_min,
    t.revenue_usd
FROM {{ ref('stg_sf_transactions') }} AS t
INNER JOIN {{ ref('stg_sf_meters') }} AS m
    ON t.meter_id = m.meter_id
WHERE t.duration_min > 0
  AND t.revenue_usd >= 0
