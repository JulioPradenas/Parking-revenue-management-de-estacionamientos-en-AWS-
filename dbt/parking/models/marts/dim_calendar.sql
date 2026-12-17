{{ config(materialized='table') }}

SELECT
    date_day,
    EXTRACT(YEAR FROM date_day) AS year,
    EXTRACT(MONTH FROM date_day) AS month,
    EXTRACT(DAY FROM date_day) AS day,
    MOD(EXTRACT(DAYOFWEEK FROM date_day) + 5, 7) AS day_of_week,
    EXTRACT(DAYOFWEEK FROM date_day) IN (1, 7) AS is_weekend
FROM UNNEST(
    GENERATE_DATE_ARRAY(DATE('2024-01-01'), DATE('2031-12-31'))
) AS date_day
