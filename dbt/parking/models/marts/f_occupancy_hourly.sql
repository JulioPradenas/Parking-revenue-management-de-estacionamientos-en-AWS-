{{ config(materialized='table') }}

SELECT
    o.blockface_id,
    z.zone_id,
    o.hour_ts,
    o.occupancy_rate,
    o.paid_spaces,
    o.samples
FROM {{ ref('int_occupancy_hourly') }} AS o
LEFT JOIN {{ ref('dim_zone') }} AS z
    ON z.city = 'seattle'
    AND z.zone_name = o.zone_name
