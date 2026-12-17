{{ config(materialized='table') }}

WITH RECURSIVE dates (date_day) AS (
    SELECT CAST('2024-01-01' AS DATE)
    UNION ALL
    SELECT DATEADD(day, 1, date_day)
    FROM dates
    WHERE date_day < CAST('2031-12-31' AS DATE)
)

SELECT
    date_day,
    EXTRACT(year FROM date_day) AS year,
    EXTRACT(month FROM date_day) AS month,
    EXTRACT(day FROM date_day) AS day,
    EXTRACT(dow FROM date_day) AS day_of_week,
    CASE WHEN EXTRACT(dow FROM date_day) IN (0, 6) THEN TRUE ELSE FALSE END AS is_weekend
FROM dates
