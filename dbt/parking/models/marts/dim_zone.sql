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
        CAST(analysis_neighborhood AS VARCHAR(128)) AS zone_id,
        CAST(analysis_neighborhood AS VARCHAR(128)) AS zone_name,
        'san_francisco' AS city
    FROM {{ source('bronze_parking', 'sf_meters_raw') }}
    WHERE analysis_neighborhood IS NOT NULL
)

SELECT
    zone_id,
    zone_name,
    city
FROM source_zones
