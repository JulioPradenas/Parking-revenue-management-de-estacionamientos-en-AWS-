# Guía de entrevista — Data Analyst (AWS / Redshift / Gemini / Tableau + parking)

Guía corta y accionable. Basada en este repo y tu stack (Python, SQL, pandas, ML, Tableau). Reemplaza años/empresas por tus datos reales de CV; no inventar métricas que no puedas defender.

## 1. Preparación general de entrevista

### Cómo mapear tu perfil a la oferta
| Requisito de la oferta | Qué demostrar | Evidencia concreta |
|---|---|---|
| SQL avanzado | CTEs, agregaciones, joins, fechas, quality checks; saber explicar window functions | Modelos dbt con CTEs, `TIMESTAMP_TRUNC`, tests `not_null/unique`; practicar `ROW_NUMBER`, `LAG`, `SUM() OVER` |
| Dashboards / KPIs | Elegir gráfico según pregunta y contar la historia | Tableau Public: heatmap, tendencia, forecast p50, escenarios de tarifa, ingresos y duración |
| Patrones y oportunidades | Convertir datos en decisión, no solo graficar | Heatmap detecta picos/valles; escenarios muestran trade-off precio-ocupación-ingreso |
| AWS / Redshift | S3 + IAM role + COPY + Redshift Serverless + dbt-redshift | Terraform, `aws_load.py`, `dbt/parking_redshift`; aclarar que está listo pero no desplegado por costos |
| Levantar requerimientos | Traducir pregunta de negocio a métricas y supuestos | Pregunta original de parking → KPIs → forecast → escenarios → dashboard |
| Calidad y confiabilidad | Tests, validaciones, determinismo, guardarraíles | dbt tests, limpieza de sesiones inválidas, seed 42, guardarraíles SQL/Gemini |
| IA generativa | Uso aplicado con límites y evaluación honesta | Gemini text-to-SQL solo lectura, rechazo DML/DDL, `LIMIT 1000`, evaluación de 20 preguntas |
| Tableau | Fuentes, campos calculados, standalone vs extract, diseño | 6 hojas + dashboard publicado; Tableau Public no tiene conector BigQuery gratuito → export CSV |
| Agile / Jira / Confluence | Cómo trabajarías el backlog y documentación | Repo con docs, plan, commits por tarea, README; preparar un ejemplo real de ceremonia/entrega |
| Plus parking | Lenguaje de negocio y regulación | Ocupación, rotación, duración, abonados, elasticidad, Ley 20.967 |

### Tres historias STAR que debes tener listas (1 min cada una)
1. **Calidad de datos/pipeline:** problema → construcción de ingesta + dbt + tests → resultado verificable (filas, tests PASS).
2. **Dashboard para decisión:** pregunta de negocio → métrica/dashboard → cómo cambió la lectura o decisión; si es este proyecto, di que es demo de portafolio.
3. **IA con guardarraíles:** riesgo de SQL generado → validación y límites → evaluación y limitaciones.

### Checklist técnico SQL (repasar antes de la entrevista)
- Joins, `NULL`, duplicados, deduplicación con `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)`.
- Window functions: ranking, `LAG/LEAD`, acumulados, medias móviles.
- CTEs vs subqueries; `GROUP BY` + `HAVING`.
- Optimización: filtrar temprano, seleccionar columnas necesarias, particiones/clustering en BigQuery, `EXPLAIN`/dry run, costo en bytes procesados.
- Traducir BigQuery ↔ Redshift: `SAFE_DIVIDE` vs `CASE`, `TIMESTAMP_DIFF` vs `DATEDIFF`, `GENERATE_DATE_ARRAY` vs `WITH RECURSIVE`.

### Preguntas que conviene hacer al entrevistador
- ¿Cómo se define el éxito del rol en los primeros 3-6 meses?
- ¿Qué dashboards/decisiones son prioritarios y quién los consume?
- ¿Qué parte del stack AWS/Redshift/Gemini ya está implementada y qué se viene?
- ¿Cómo trabajan requerimientos y priorización (Jira/Confluence, sprints)?

---

## 2. Traducción GCP → AWS (respuesta corta y natural)

### Tabla de equivalencias clave
| GCP | AWS |
|---|---|
| BigQuery | Redshift Serverless (o Athena/S3 si solo consultas) |
| Cloud Storage (GCS) | Amazon S3 |
| Cuenta de servicio / IAM GCP | Rol IAM / usuario IAM + políticas |
| OAuth / ADC local | AWS CLI profile / SSO / IAM role |
| dbt-bigquery | dbt-redshift |
| Cloud Composer (Airflow) | MWAA |
| Cloud Run | ECS Fargate / App Runner |
| Cloud Functions | Lambda |
| Pub/Sub | SNS + SQS / EventBridge / Kinesis |
| Cloud Scheduler | EventBridge Scheduler |
| Secret Manager | Secrets Manager / SSM Parameter Store |
| Cloud Logging/Monitoring | CloudWatch |
| Vertex AI / Gemini | Bedrock u otro LLM; Gemini sigue siendo API externa |
| Cloud SQL / AlloyDB | RDS / Aurora |
| GKE | EKS |

### Método para traducir cualquier proyecto GCP a AWS
1. **Inventario por función**: storage, cómputo, transformación, orquestación, mensajería, auth, secretos, BI, observabilidad.
2. **Datos**: definir raw/curado/servido; GCS→S3, BigQuery→Redshift/S3.
3. **Cómputo/orquestación**: decidir serverless vs contenedores vs jobs; no migrar herramientas, migrar responsabilidades.
4. **Seguridad y costos**: IAM mínimo privilegio, roles para cómputo, secretos, presupuestos y límites.
5. **Validar**: tests de contrato, `dbt parse`, `terraform plan`, prueba mínima end-to-end.

### Diferencias que debes mencionar
- **SQL:** BQ usa `SAFE_DIVIDE`, `TIMESTAMP_DIFF`, `UNNEST`, `GENERATE_DATE_ARRAY`; Redshift usa `DATEDIFF`, `DATEADD`, `WITH RECURSIVE`, `COPY` desde S3 con `IAM_ROLE`.
- **DML:** BigQuery Sandbox no permite DML; Redshift sí, pero el espejo mantiene materialización con vistas/tablas para facilitar portabilidad.
- **Costos:** Sandbox BigQuery: 10 GiB/1 TiB gratis, sin tarjeta, expira 60 días; Redshift Serverless cobra por RPU-hora (~$2,88/h con base 8), se controla con Budgets, `create_redshift=false` y teardown.
- **Seguridad:** ADC local en GCP; en AWS access keys solo en perfil local/IAM user con MFA, nunca en repo.
- **Frase de cierre:** "Separé la lógica portable (ingesta, contratos dbt, forecast, pricing, guardarraíles) de los adaptadores de plataforma; por eso el mismo proyecto corre en BigQuery Sandbox y queda listo para S3+Redshift."

---

## 3. Guía específica de este proyecto

### Pitch de 2 minutos
> "MVP de revenue management de estacionamientos con datos públicos de Seattle y San Francisco y contexto de la Ley 20.967. La pregunta de negocio es qué tarifa por zona, día y franja maximiza ingreso sin vaciar el estacionamiento. Ingiere Socrata en Python → Parquet; carga a BigQuery Sandbox en capas bronze/silver/gold con dbt y tests; pronostica ocupación por zona-hora con cuantiles p10/p50/p90 y backtesting temporal; simula escenarios tarifarios con elasticidad explícita y reglas de cobro; suma una capa opcional de Gemini text-to-SQL con guardarraíles; y visualiza en Tableau Public. La versión AWS está espejada con S3, Redshift Serverless, dbt-redshift, Terraform e IAM, sin desplegar recursos pagados."

### Arquitectura en 5 capas
1. **Ingesta:** Socrata (`7c2e-uany`, `imvp-dq3v`, `8vzz-qzz9`) → selección determinística seed 42 → Parquet local.
2. **Warehouse:** BigQuery Sandbox (`bronze_parking`, `silver_parking`, `gold_parking`) o AWS S3→Redshift con COPY.
3. **Transformación:** dbt: staging → intermediate → marts; tests de calidad.
4. **Analítica:** forecast cuantílico (`forecast.py`), pricing (`pricing.py`), `analytics.py`.
5. **Consumo:** Tableau Public (CSV) + Gemini text-to-SQL (Streamlit demo/CLI).

### Números para memorizar
| Dato | Valor |
|---|---|
| Muestra Seattle | 30 días × 10 blockfaces (5 zonas), ~180.002 filas raw, 3.002 filas horarias |
| Muestra SF | 6 meses × 150 parquímetros (5 barrios), 11.389 transacciones/sesiones |
| dbt build | 31 PASS (5 tablas, 3 vistas, 23 data tests), 0 error |
| Forecast | holdout 14 días; 661 filas; MAE 0.136; pinball 0.044; cobertura 0.732 |
| Pricing | 6.004 escenarios (4 multiplicadores × 1.501 zona-hora); 1.501 recomendaciones; elasticidad supuesta 0.5 |
| Datasets BQ | bronze ~18,6 MB; silver 155 KB; gold 1,2 MB (muy bajo límite sandbox) |
| Gemini | 20 preguntas evaluadas: 13 pasan guardarraíl, 12 ejecutadas OK; fallos por cuota/503/dialecto y valores |

### Recorrido del dashboard
- **Heatmap zona × hora:** dónde y cuándo hay demanda.
- **Ocupación promedio por hora:** perfiles horarios y valles/picos.
- **Pronóstico p50:** expectativa central de ocupación (p10–p90 = rango de incertidumbre).
- **Escenarios de tarifa:** ingreso esperado vs ocupación esperada según multiplicador.
- **Ingresos SF por barrio:** contribución relativa por zona.
- **Duración promedio por barrio:** rotación/estadía, relevante para cobro por minuto/tramos.

### Decisiones y tradeoffs que debes saber defender
- **Por qué datos públicos:** no hay acceso a datos privados de Parque Arauco; Seattle/SF son proxy para demostrar método, no claim de negocio real.
- **Por qué BigQuery Sandbox:** ejecutar el flujo completo con costo cero; AWS queda como espejo desplazable.
- **Por qué forecast por cuantiles:** decisión de pricing necesita rango/riesgo, no solo un punto; split temporal sin shuffle evita fuga.
- **Por qué elasticidad es supuesta:** los datos no traen variación histórica de tarifas suficiente para causalidad; se reporta escenario y sensibilidad.
- **Por qué Gemini no decide tarifas:** el LLM solo traduce preguntas a SQL de solo lectura; reglas/forecast/escenarios son determinísticos.
- **Por qué Tableau Public:** pedido en la oferta; sin conector BigQuery gratuito, se exportan CSV; Tableau Desktop Free Edition podría conectar BigQuery pero no publicar en Public.

### Preguntas probables y respuesta corta
| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo aseguras calidad? | Selección determinística, filtros de sesiones inválidas, 23 tests dbt, tests Python con mocks, guardarraíles SQL |
| ¿Cómo evitas fuga en forecast? | Split temporal últimos 14 días; lags 1/24/168 y medias móviles solo con pasado |
| ¿P50? | Mediana pronosticada de ocupación; p10–p90 es el rango de incertidumbre (~80%) |
| ¿Riesgo de Gemini? | SQL no confiable → solo SELECT/WITH, sin DML/DDL/comentarios, LIMIT 1000 y evaluación honesta |
| ¿Cómo lo llevarías a Parque Arauco? | Reemplazar fuentes por ocupación/tickets/abonados reales; agregar zona×día×franja, capacidad, elasticidad estimada y piso de ocupación |
| ¿Limitación principal? | Datos proxy, USD, elasticidad supuesta, sin restricción explícita de ocupación mínima todavía; `expected_occupancy` ya está en la tabla |
| ¿Cómo lo desplegarías en AWS? | Terraform S3/IAM/Budgets, `load-redshift` con COPY, `dbt build --project-dir dbt/parking_redshift`, export CSV, teardown |

### Limitaciones que conviene reconocer sin que pregunten
- Seattle/SF no son Parque Arauco; montos en USD; no asesoría legal.
- `price_recommendations` maximiza ingreso esperado, pero aún no impone piso de ocupación ni optimiza con OR-Tools.
- Dashboard usa hora del día; día/tipo de día está en `dim_calendar` pero no explotado en las hojas actuales.
- Abonados y capacidad física no están modelados en el proxy público.
- Gemini tiene cuota gratuita y puede devolver 429/503; la evaluación inicial mostró fallas de cuota y ajustes de prompt.
