{{ config(materialized='view') }}

SELECT
    CAST(sourceelementkey AS STRING) AS blockface_id,
    CAST(paidparkingarea AS STRING) AS zone_name,
    CAST(occupancydatetime AS TIMESTAMP) AS occupancy_ts,
    CAST(paidoccupancy AS FLOAT64) AS paid_occupancy,
    CAST(parkingspacecount AS INT64) AS parking_space_count,
    CASE
        WHEN CAST(parkingspacecount AS FLOAT64) > 0
            THEN SAFE_DIVIDE(
                CAST(paidoccupancy AS FLOAT64),
                CAST(parkingspacecount AS FLOAT64)
            )
        ELSE NULL
    END AS occupancy_rate,
    CAST(blockfacename AS STRING) AS blockface_name,
    CAST(sideofstreet AS STRING) AS side_of_street
FROM {{ source('bronze_parking', 'seattle_occupancy_raw') }}
WHERE occupancydatetime IS NOT NULL
