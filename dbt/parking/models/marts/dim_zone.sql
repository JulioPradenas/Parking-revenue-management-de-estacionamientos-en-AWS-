{{ config(materialized='table') }}

WITH source_zones AS (
    SELECT DISTINCT
        zone_name AS zone_id,
        zone_name,
        'seattle' AS city
    FROM {{ ref('stg_seattle_occupancy') }}
    WHERE zone_name IS NOT NULL

    UNION ALL

    SELECT DISTINCT
        zone_id,
        zone_id AS zone_name,
        'san_francisco' AS city
    FROM {{ ref('stg_sf_meters') }}
    WHERE zone_id IS NOT NULL
)

SELECT
    zone_id,
    zone_name,
    city
FROM source_zones
