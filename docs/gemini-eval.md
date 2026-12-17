# Evaluación Gemini text-to-SQL

## Objetivo

Permitir preguntas en lenguaje natural sobre las tablas gold (`gold_parking`) usando Gemini como generador de SQL de solo lectura (BigQuery Standard SQL, con tablas referenciadas como `proyecto.gold_parking.tabla`). Es una capacidad opcional: sin `GEMINI_API_KEY` el pipeline y los tests funcionan igual.

## Guardarraíles (`src/parking_mvp/text_to_sql.py`)

- `validate_read_only_sql(sql)` solo acepta sentencias que empiezan con `SELECT` o `WITH ... SELECT`.
- Rechaza DML/DDL y comandos peligrosos: `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`, `REVOKE`, `COPY`, `UNLOAD`, `CALL`, `MERGE`, `VACUUM`, `SET`, `INTO`, entre otros.
- Rechaza múltiples sentencias (`;`) y comentarios (`--`, `/* */`) para evitar inyección.
- Rechaza `LIMIT` mayor que 1000; si no existe `LIMIT`, agrega `LIMIT 1000`.
- Ignora el contenido de literales de texto al escanear palabras clave.
- Recomendado en producción: rol read-only en Redshift, ejecución vía `execute_statement` y `EXPLAIN` previo.

## Evaluación acotada (20 preguntas)

| # | Pregunta | Tabla esperada |
|---|---|---|
| 1 | ¿Cuántas zonas hay en total? | `dim_zone` |
| 2 | ¿Qué zonas son de Seattle? | `dim_zone` |
| 3 | ¿Cuál es la ocupación promedio por hora en Seattle? | `f_occupancy_hourly` |
| 4 | ¿Qué blockface tiene mayor ocupación promedio? | `f_occupancy_hourly` |
| 5 | ¿Cuántas filas de ocupación hay por zona? | `f_occupancy_hourly` |
| 6 | ¿Cuál es el ingreso total de SF por barrio? | `f_sf_sessions` |
| 7 | ¿Cuál es la duración promedio de sesión en SF? | `f_sf_sessions` |
| 8 | ¿Qué parquímetros generan más ingresos? | `f_sf_sessions` |
| 9 | ¿Cómo varía el ingreso por hora del día? | `f_sf_sessions` |
| 10 | ¿Qué día de la semana tiene más sesiones? | `f_sf_sessions`, `dim_calendar` |
| 11 | ¿Cuánto revenue total hay por mes? | `f_sf_sessions` |
| 12 | ¿Qué zonas tienen ocupación sobre 50%? | `f_occupancy_hourly` |
| 13 | ¿Cuál es la ocupación máxima registrada? | `f_occupancy_hourly` |
| 14 | ¿Cuántos días hay en el calendario? | `dim_calendar` |
| 15 | ¿Qué fines de semana hay en 2025? | `dim_calendar` |
| 16 | ¿Qué zona tiene mayor ingreso promedio por sesión? | `f_sf_sessions` |
| 17 | ¿Cuántas muestras promedio por blockface-hora hay? | `f_occupancy_hourly` |
| 18 | ¿Cuál es el precio multiplicador recomendado por zona? | `price_scenarios` |
| 19 | ¿Cuál es la ocupación esperada p50 en el holdout? | `occupancy_forecast` |
| 20 | Lista las 10 zonas con más sesiones en SF | `f_sf_sessions` |

Para cada pregunta registrar: SQL generado, si pasó `validate_read_only_sql`, si ejecutó en Redshift y si la respuesta es correcta a juicio manual. No usar la evaluación para afirmar cobertura legal ni causalidad.

## Uso local

```bash
export GEMINI_API_KEY="..."
python -c "from parking_mvp.text_to_sql import generate_sql; ..."
```
