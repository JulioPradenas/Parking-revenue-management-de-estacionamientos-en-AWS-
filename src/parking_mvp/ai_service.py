"""Service layer for the optional Gemini text-to-SQL demo."""

from __future__ import annotations

from typing import Any

from parking_mvp.text_to_sql import generate_sql

GOLD_SCHEMA = "\n".join(
    [
        (
            "gold_parking.dim_zone(zone_id STRING, zone_name STRING, city STRING; "
            "city usa valores 'seattle' y 'san_francisco' en minusculas)"
        ),
        (
            "gold_parking.dim_calendar(date_day DATE, year INT64, month INT64, "
            "day INT64, day_of_week INT64, is_weekend BOOL)"
        ),
        (
            "gold_parking.f_occupancy_hourly(blockface_id STRING, zone_id STRING, "
            "hour_ts TIMESTAMP, occupancy_rate FLOAT64, paid_spaces FLOAT64, samples INT64)"
        ),
        (
            "gold_parking.f_sf_sessions(meter_id STRING, zone_id STRING, "
            "hour_ts TIMESTAMP, duration_min FLOAT64, revenue_usd FLOAT64)"
        ),
        (
            "gold_parking.occupancy_forecast(zone_id STRING, hour_ts TIMESTAMP, "
            "p10 FLOAT64, p50 FLOAT64, p90 FLOAT64)"
        ),
        (
            "gold_parking.price_scenarios(zone_id STRING, hour_ts TIMESTAMP, "
            "price_multiplier FLOAT64, expected_occupancy FLOAT64, expected_revenue FLOAT64)"
        ),
        (
            "gold_parking.price_recommendations(zone_id STRING, hour_ts TIMESTAMP, "
            "price_multiplier FLOAT64, expected_occupancy FLOAT64, expected_revenue FLOAT64)"
        ),
    ]
)

SUGGESTED_QUESTIONS = [
    "¿Cuántas zonas hay en total?",
    "¿Qué zonas son de Seattle?",
    "¿Cuál es el ingreso total de SF por barrio?",
    "¿Cuál es la duración promedio de sesión en SF?",
    "¿Cuál es la ocupación máxima registrada?",
    "¿Cuál es la ocupación esperada p50 en el holdout?",
    "¿Cuál es el precio multiplicador recomendado por zona?",
    "Lista las 10 zonas con más sesiones en SF",
]

DEFAULT_MAX_BYTES_BILLED = 50 * 1024 * 1024


def answer_question(
    question: str,
    project: str,
    schema: str = GOLD_SCHEMA,
    client: Any = None,
    max_bytes_billed: int = DEFAULT_MAX_BYTES_BILLED,
) -> dict[str, Any]:
    if not project:
        raise ValueError("BigQuery project is required (BIGQUERY_PROJECT)")
    sql = generate_sql(question, schema, client=None)
    try:
        from google.cloud import bigquery
    except ImportError:
        bigquery = None
    if client is None:
        if bigquery is None:
            raise RuntimeError(
                'google-cloud-bigquery is not installed; run: pip install -e ".[bigquery]"'
            )
        client = bigquery.Client(project=project)
    if bigquery is not None:
        job_config: Any = bigquery.QueryJobConfig(
            maximum_bytes_billed=max_bytes_billed
        )
        result = client.query(sql, job_config=job_config).result()
    else:
        result = client.query(sql).result()
    rows = [dict(row) for row in result]
    bytes_processed = int(getattr(result, "total_bytes_processed", 0) or 0)
    return {
        "question": question,
        "sql": sql,
        "rows": rows,
        "row_count": len(rows),
        "bytes_processed": bytes_processed,
    }
