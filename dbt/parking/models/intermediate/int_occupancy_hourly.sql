{{ config(materialized='table') }}

WITH base AS (
    SELECT
        blockface_id,
        zone_name,
        TIMESTAMP_TRUNC(occupancy_ts, HOUR) AS hour_ts,
        occupancy_rate,
        paid_occupancy
    FROM {{ ref('stg_seattle_occupancy') }}
    WHERE occupancy_rate IS NOT NULL
)

SELECT
    blockface_id,
    ANY_VALUE(zone_name) AS zone_name,
    hour_ts,
    AVG(occupancy_rate) AS occupancy_rate,
    AVG(paid_occupancy) AS paid_spaces,
    COUNT(*) AS samples
FROM base
GROUP BY blockface_id, hour_ts
