{{ config(materialized='view') }}

SELECT
    CAST(post_id AS VARCHAR(64)) AS meter_id,
    CAST(zone_id AS VARCHAR(128)) AS zone_id,
    CAST(street_name AS VARCHAR(128)) AS street_name,
    CAST(street_num AS VARCHAR(32)) AS street_num,
    CAST(active_meter_flag AS VARCHAR(16)) AS active_meter_flag
FROM {{ source('bronze_parking', 'sf_meters_raw') }}
WHERE post_id IS NOT NULL
