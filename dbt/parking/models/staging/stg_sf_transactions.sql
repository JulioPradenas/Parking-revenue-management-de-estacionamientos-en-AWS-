{{ config(materialized='view') }}

SELECT
    CAST(post_id AS VARCHAR(64)) AS meter_id,
    CAST(session_start_dt AS TIMESTAMP) AS session_start_ts,
    CAST(session_end_dt AS TIMESTAMP) AS session_end_ts,
    DATEDIFF(
        second,
        CAST(session_start_dt AS TIMESTAMP),
        CAST(session_end_dt AS TIMESTAMP)
    ) / 60.0 AS duration_min,
    CAST(gross_paid_amt AS DECIMAL(10, 2)) AS revenue_usd,
    CAST(meter_event_type AS VARCHAR(16)) AS meter_event_type
FROM {{ source('bronze_parking', 'sf_transactions_raw') }}
WHERE session_start_dt IS NOT NULL
  AND session_end_dt IS NOT NULL
