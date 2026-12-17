{{ config(materialized='view') }}

SELECT
    CAST(sourceelementkey AS VARCHAR(64)) AS blockface_id,
    CAST(paidparkingarea AS VARCHAR(128)) AS zone_name,
    CAST(occupancydatetime AS TIMESTAMP) AS occupancy_ts,
    CAST(paidoccupancy AS DECIMAL(10, 2)) AS paid_occupancy,
    CAST(parkingspacecount AS INTEGER) AS parking_space_count,
    CASE
        WHEN CAST(parkingspacecount AS DECIMAL(10, 4)) > 0
            THEN CAST(paidoccupancy AS DECIMAL(10, 4))
                / CAST(parkingspacecount AS DECIMAL(10, 4))
        ELSE NULL
    END AS occupancy_rate,
    CAST(blockfacename AS VARCHAR(256)) AS blockface_name,
    CAST(sideofstreet AS VARCHAR(8)) AS side_of_street
FROM {{ source('bronze_parking', 'seattle_occupancy_raw') }}
WHERE occupancydatetime IS NOT NULL
