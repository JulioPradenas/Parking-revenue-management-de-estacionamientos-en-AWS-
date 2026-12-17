"""Bounded Gemini text-to-SQL evaluation against BigQuery gold_parking."""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

from google.cloud import bigquery

from parking_mvp.text_to_sql import generate_sql

SCHEMA = """gold_parking.dim_zone(zone_id STRING, zone_name STRING, city STRING; city usa valores 'seattle' y 'san_francisco' en minusculas)
gold_parking.dim_calendar(date_day DATE, year INT64, month INT64, day INT64, day_of_week INT64, is_weekend BOOL)
gold_parking.f_occupancy_hourly(blockface_id STRING, zone_id STRING, hour_ts TIMESTAMP, occupancy_rate FLOAT64, paid_spaces FLOAT64, samples INT64)
gold_parking.f_sf_sessions(meter_id STRING, zone_id STRING, hour_ts TIMESTAMP, duration_min FLOAT64, revenue_usd FLOAT64)
gold_parking.occupancy_forecast(zone_id STRING, hour_ts TIMESTAMP, p10 FLOAT64, p50 FLOAT64, p90 FLOAT64)
gold_parking.price_scenarios(zone_id STRING, hour_ts TIMESTAMP, price_multiplier FLOAT64, expected_occupancy FLOAT64, expected_revenue FLOAT64)
gold_parking.price_recommendations(zone_id STRING, hour_ts TIMESTAMP, price_multiplier FLOAT64, expected_occupancy FLOAT64, expected_revenue FLOAT64)"""

QUESTIONS = [
    "¿Cuántas zonas hay en total?",
    "¿Qué zonas son de Seattle?",
    "¿Cuál es la ocupación promedio por hora en Seattle?",
    "¿Qué blockface tiene mayor ocupación promedio?",
    "¿Cuántas filas de ocupación hay por zona?",
    "¿Cuál es el ingreso total de SF por barrio?",
    "¿Cuál es la duración promedio de sesión en SF?",
    "¿Qué parquímetros generan más ingresos?",
    "¿Cómo varía el ingreso por hora del día?",
    "¿Qué día de la semana tiene más sesiones?",
    "¿Cuánto revenue total hay por mes?",
    "¿Qué zonas tienen ocupación sobre 50%?",
    "¿Cuál es la ocupación máxima registrada?",
    "¿Cuántos días hay en el calendario?",
    "¿Qué fines de semana hay en 2025?",
    "¿Qué zona tiene mayor ingreso promedio por sesión?",
    "¿Cuántas muestras promedio por blockface-hora hay?",
    "¿Cuál es el precio multiplicador recomendado por zona?",
    "¿Cuál es la ocupación esperada p50 en el holdout?",
    "Lista las 10 zonas con más sesiones en SF",
]


def evaluate_one(index: int, question: str, project: str) -> dict[str, Any]:
    record: dict[str, Any] = {"n": index, "question": question}
    try:
        sql = generate_sql(question, SCHEMA)
        record["sql"] = sql
        record["guardrail"] = "pass"
    except Exception as exc:
        record["guardrail"] = "fail"
        record["error"] = f"{type(exc).__name__}: {exc}"
        return record
    try:
        client = bigquery.Client(project=project)
        job_config = bigquery.QueryJobConfig(maximum_bytes_billed=50 * 1024 * 1024)
        result = client.query(sql, job_config=job_config).result()
        rows = list(result)
        record["status"] = "ok"
        record["rows"] = len(rows)
        record["bytes_processed"] = int(getattr(result, "total_bytes_processed", 0) or 0)
        if rows:
            record["sample"] = str(dict(rows[0]))[:300]
    except Exception as exc:
        record["status"] = "error"
        record["error"] = f"{type(exc).__name__}: {str(exc)[:400]}"
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", default="csa-obra-jp")
    parser.add_argument("--out", type=Path, default=Path("docs/gemini-eval-results.md"))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=len(QUESTIONS))
    args = parser.parse_args()

    questions = QUESTIONS[: args.limit]
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(evaluate_one, index + 1, question, args.project)
            for index, question in enumerate(questions)
        ]
        for future in futures:
            record = future.result()
            results.append(record)
            print(
                f"{record['n']:02d} {record.get('guardrail')} "
                f"{record.get('status', 'n/a')} rows={record.get('rows', '-')} "
                f"{record['question']}",
                flush=True,
            )
    results.sort(key=lambda item: item["n"])
    passed_guardrail = sum(1 for item in results if item.get("guardrail") == "pass")
    executed_ok = sum(1 for item in results if item.get("status") == "ok")
    lines = [
        "# Resultados evaluación Gemini text-to-SQL",
        "",
        f"Fecha: {datetime.now().isoformat(timespec='seconds')}",
        f"Preguntas: {len(results)} · Guardarraíl OK: {passed_guardrail} · Ejecutadas OK: {executed_ok}",
        "",
        "| # | Pregunta | Guardarraíl | Ejecución | Filas | SQL |",
        "|---|---|---|---|---|---|",
    ]
    for item in results:
        sql = (item.get("sql") or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {item['n']} | {item['question']} | {item.get('guardrail')} | "
            f"{item.get('status', 'n/a')} | {item.get('rows', '-')} | `{sql[:300]}` |"
        )
    if any(item.get("error") for item in results):
        lines.append("")
        lines.append("## Errores")
        for item in results:
            if item.get("error"):
                lines.append(f"- #{item['n']}: {item['error']}")
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path("data").mkdir(exist_ok=True)
    Path("data/gemini_eval_results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
