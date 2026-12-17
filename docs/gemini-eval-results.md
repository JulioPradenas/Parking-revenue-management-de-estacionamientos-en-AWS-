# Resultados evaluación Gemini text-to-SQL

Fecha: 2026-12-17T15:56:25
Preguntas: 20 · Guardarraíl OK: 13 · Ejecutadas OK: 12

| # | Pregunta | Guardarraíl | Ejecución | Filas | SQL |
|---|---|---|---|---|---|
| 1 | ¿Cuántas zonas hay en total? | pass | ok | 1 | `SELECT COUNT(DISTINCT zone_id) AS total_zones FROM gold_parking.dim_zone LIMIT 1000` |
| 2 | ¿Qué zonas son de Seattle? | pass | ok | 0 | `SELECT zone_id, zone_name FROM gold_parking.dim_zone WHERE city = 'Seattle' LIMIT 1000` |
| 3 | ¿Cuál es la ocupación promedio por hora en Seattle? | pass | ok | 0 | `SELECT     EXTRACT(HOUR FROM f.hour_ts) AS hour,     AVG(f.occupancy_rate) AS avg_occupancy_rate FROM gold_parking.f_occupancy_hourly f JOIN gold_parking.dim_zone z     ON f.zone_id = z.zone_id WHERE z.city = 'Seattle' GROUP BY EXTRACT(HOUR FROM f.hour_ts) ORDER BY hour LIMIT 1000` |
| 4 | ¿Qué blockface tiene mayor ocupación promedio? | pass | ok | 1 | `SELECT blockface_id, AVG(occupancy_rate) AS avg_occupancy_rate FROM gold_parking.f_occupancy_hourly GROUP BY blockface_id ORDER BY avg_occupancy_rate DESC LIMIT 1` |
| 5 | ¿Cuántas filas de ocupación hay por zona? | pass | ok | 5 | `SELECT zone_id, COUNT(*) AS total_filas FROM gold_parking.f_occupancy_hourly GROUP BY zone_id LIMIT 1000` |
| 6 | ¿Cuál es el ingreso total de SF por barrio? | pass | ok | 5 | `SELECT      z.zone_name,     SUM(s.revenue_usd) AS total_revenue FROM gold_parking.f_sf_sessions s JOIN gold_parking.dim_zone z ON s.zone_id = z.zone_id GROUP BY z.zone_name ORDER BY total_revenue DESC LIMIT 1000` |
| 7 | ¿Cuál es la duración promedio de sesión en SF? | pass | ok | 1 | `SELECT AVG(duration_min) AS avg_duration_min FROM gold_parking.f_sf_sessions LIMIT 1000` |
| 8 | ¿Qué parquímetros generan más ingresos? | pass | ok | 32 | `SELECT      meter_id,      SUM(revenue_usd) AS total_revenue FROM gold_parking.f_sf_sessions GROUP BY meter_id ORDER BY total_revenue DESC LIMIT 1000` |
| 9 | ¿Cómo varía el ingreso por hora del día? | pass | ok | 18 | `SELECT      EXTRACT(HOUR FROM hour_ts) AS hour_of_day,     SUM(revenue_usd) AS total_revenue FROM gold_parking.f_sf_sessions GROUP BY EXTRACT(HOUR FROM hour_ts) ORDER BY hour_of_day LIMIT 1000` |
| 10 | ¿Qué día de la semana tiene más sesiones? | pass | ok | 1 | `SELECT     c.day_of_week,     COUNT(*) AS total_sessions FROM gold_parking.f_sf_sessions s JOIN gold_parking.dim_calendar c     ON CAST(s.hour_ts AS DATE) = c.date_day GROUP BY c.day_of_week ORDER BY total_sessions DESC LIMIT 1` |
| 11 | ¿Cuánto revenue total hay por mes? | pass | error | - | `SELECT     DATE_TRUNC('month', hour_ts) AS mes,     SUM(revenue_usd) AS total_revenue FROM gold_parking.f_sf_sessions GROUP BY DATE_TRUNC('month', hour_ts) ORDER BY mes LIMIT 1000` |
| 12 | ¿Qué zonas tienen ocupación sobre 50%? | fail | n/a | - | `` |
| 13 | ¿Cuál es la ocupación máxima registrada? | pass | ok | 1 | `SELECT MAX(occupancy_rate) AS max_occupancy_rate FROM gold_parking.f_occupancy_hourly LIMIT 1000` |
| 14 | ¿Cuántos días hay en el calendario? | fail | n/a | - | `` |
| 15 | ¿Qué fines de semana hay en 2025? | fail | n/a | - | `` |
| 16 | ¿Qué zona tiene mayor ingreso promedio por sesión? | fail | n/a | - | `` |
| 17 | ¿Cuántas muestras promedio por blockface-hora hay? | pass | ok | 1 | `SELECT AVG(samples) AS avg_samples_per_blockface_hour FROM gold_parking.f_occupancy_hourly LIMIT 1000` |
| 18 | ¿Cuál es el precio multiplicador recomendado por zona? | fail | n/a | - | `` |
| 19 | ¿Cuál es la ocupación esperada p50 en el holdout? | fail | n/a | - | `` |
| 20 | Lista las 10 zonas con más sesiones en SF | fail | n/a | - | `` |

## Errores
- #11: BadRequest: 400 A valid date part name is required but found hour_ts at [2:25]; reason: invalidQuery, location: query, message: A valid date part name is required but found hour_ts at [2:25]

Location: US
Job ID: 9ef89165-2cf9-4650-9707-2ba255df545c

- #12: ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
- #14: RemoteProtocolError: Server disconnected without sending a response.
- #15: ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
- #16: ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
- #18: ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to: https://aistudio.google.com/rate-limit. \n* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: gemini-3.8-flash, description: Generate content requests per day limit exceeded on Free Tier. See https://aistudio.google.com/docs/rate-limits.\nPlease retry in 13h3m46.494731149s.', 'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': 'type.googleapis.com/google.rpc.Help', 'links': [{'description': 'Learn more about Gemini API quotas', 'url': 'https://aistudio.google.com/docs/rate-limits'}]}, {'@type': 'type.googleapis.com/google.rpc.QuotaFailure', 'violations': [{'description': 'Generate content requests per day limit exceeded on Free Tier. See https://aistudio.google.com/docs/rate-limits.', 'quotaMetric': 'generativelanguage.googleapis.com/generate_content_free_tier_requests', 'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier', 'quotaDimensions': {'model': 'gemini-3.8-flash', 'location': 'global'}, 'quotaValue': '20'}]}, {'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '47026s'}]}}
- #19: ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
- #20: ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
