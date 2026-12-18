# Parking Revenue Management MVP (BigQuery Sandbox + Tableau Public)

> **Estado:** pipeline local y ruta gratuita BigQuery Sandbox implementados; deploy AWS/Redshift queda como alternativa opt-in no usada por defecto.

MVP de portafolio basado en datos públicos de estacionamientos (Seattle y San Francisco) con contexto regulatorio chileno (Ley 20.967). Demuestra ingesta, calidad de datos, modelado con dbt/BigQuery, pronóstico probabilístico de ocupación, simulación de tarifas y visualización en Tableau Public, todo **sin gastos y sin tarjeta de crédito** usando BigQuery Sandbox.

## Por qué BigQuery Sandbox

- No requiere tarjeta ni cuenta de facturación: **no puede generar cargos**.
- Límites gratuitos: 10 GiB de almacenamiento (límite de por vida del sandbox), 1 TiB de consultas procesadas al mes.
- Limitaciones: sin DML (`INSERT/UPDATE/DELETE/MERGE`), sin streaming, sin Transfer Service; las tablas, vistas y particiones expiran a los 60 días.
- Nuestro pipeline cumple esas reglas: ingesta local a Parquet, carga batch a `bronze_parking` y transformaciones dbt con `CREATE OR REPLACE TABLE AS SELECT` / vistas.
- Visualización: **Tableau Public** (no Looker Studio). Tableau Public no tiene conector nativo a BigQuery en la versión gratuita, así que exportamos las tablas gold a CSV UTF-8 con `export-tableau`; opcionalmente Tableau Desktop Free Edition puede conectarse a BigQuery y publicar el `.twbx` en Tableau Public.

## Alcance del MVP

- **Seattle Paid Parking Occupancy (`7c2e-uany`):** últimos ~90 días disponibles; por volumen y tiempos de Socrata se recomienda sample de 30 días y 10 blockfaces en 5 áreas tarifarias (~200 mil filas).
- **SFMTA Meter Transactions (`imvp-dq3v`) + inventario `8vzz-qzz9`:** últimos ~6 meses, 100–150 parquímetros en 5 barrios; join por `post_id`.
- **Local:** Parquet raw y agregados en `data/` (ignorado por git).
- **BigQuery Sandbox:** datasets `bronze_parking`, `silver_parking`, `gold_parking`; sin cargar históricos masivos.
- **dbt-bigquery:** staging → intermediate → marts y tests de calidad.
- **Forecast:** cuantílico zona-hora por día y hora; LightGBM cuantílico si está instalado, baseline determinístico en caso contrario; backtesting temporal de 14 días.
- **Pricing:** reglas `per_minute` y `blocks` (mínimo 30 min, tramos de 10 min) y escenarios de elasticidad explícita; sin claim causal.
- **Gemini:** text-to-SQL opcional con guardarraíles (solo SELECT/WITH, sin comentarios, sin DML/DDL, LIMIT 1000) y evaluación acotada.
- **Tableau Public:** extractos CSV UTF-8 de tablas gold.

## Arquitectura

```mermaid
flowchart LR
  A[Socrata API filtrada] --> B[Python ingesta local]
  B --> C[Parquet local raw + agregados]
  C --> D[BigQuery Sandbox: bronze_parking]
  D --> E[dbt-bigquery: silver_parking / gold_parking]
  E --> F[Forecast cuantílico zona-hora]
  F --> G[Escenarios tarifarios Ley 20.967]
  E --> H[Gemini text-to-SQL]
  E --> I[Export CSV / Tableau Public]
```

## Estructura del repositorio

- `src/parking_mvp/config.py`: `Settings` y `load_settings` desde variables de entorno.
- `src/parking_mvp/socrata.py`, `selection.py`: cliente SoQL con paginación/retry y selección determinística (seed 42).
- `src/parking_mvp/pipeline.py`: orquesta descarga Socrata, selección estratificada y escritura Parquet.
- `src/parking_mvp/ingest.py`, `aggregate.py`: Parquet, subida S3 opcional y agregados horarios.
- `src/parking_mvp/bigquery_store.py`: carga por lotes de Parquet a BigQuery Sandbox y export de gold a CSV.
- `dbt/parking/`: modelos dbt-bigquery y tests de calidad; `sql/bigquery/00_datasets.sql`.
- `src/parking_mvp/forecast.py`: features sin fuga, backtesting temporal y métricas (MAE, pinball, cobertura).
- `src/parking_mvp/pricing.py`: reglas de cobro y escenarios de tarifa.
- `src/parking_mvp/text_to_sql.py`, `export_tableau.py`: guardarraíles Gemini y export CSV.
- `infra/terraform/`, `src/parking_mvp/warehouse.py`, `aws_load.py`, `scripts/teardown.sh`: espejo AWS/Redshift opt-in (S3 + Redshift Serverless + Budgets).
- `dbt/parking_redshift/`: modelos dbt-redshift equivalentes a los de BigQuery.

## Instalación

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev,bigquery,dbt]"
source .venv/bin/activate
cp .env.example .env
python -m parking_mvp.cli status
pytest -q
ruff check src tests
```

Extras opcionales: `".[ml]"` (LightGBM), `".[pricing]"` (OR-Tools), `".[gemini]"` (google-genai).

## Flujo completo gratuito

```bash
# 1. Ingesta local desde Socrata (sin credenciales)
python -m parking_mvp.cli ingest --output-dir data

# 2. Cargar Parquet raw a BigQuery Sandbox (requiere gcloud auth application-default login)
python -m parking_mvp.cli load-bigquery --project TU_PROJECT_ID

# 3. Construir silver/gold con dbt-bigquery
cp dbt/parking/profiles.yml.example dbt/parking/profiles.yml
export BIGQUERY_PROJECT=TU_PROJECT_ID
dbt build --project-dir dbt/parking --profiles-dir dbt/parking

# 4. Exportar tablas gold a CSV para Tableau Public
python -m parking_mvp.cli export-tableau --project TU_PROJECT_ID --out-dir exports/tableau

# 5. Forecast probabilístico + escenarios de tarifa (local + carga a gold_parking + CSV)
python -m parking_mvp.cli analytics --data-dir data --export-dir exports/tableau
```

Guía paso a paso de BigQuery Sandbox sin tarjeta: [docs/bigquery-sandbox-guide.md](docs/bigquery-sandbox-guide.md).

### Hallazgos de la validación real (smoke test)

- **Seattle `7c2e-uany`:** datos 2025-01-02 a 2025-12-31 (dataset "2025 Paid Parking Occupancy"), observaciones por minuto (~660 filas por blockface-día). Con 90 días × 40 blockfaces se estiman ~2,4 M filas; usar `SEATTLE_DAYS=30` y `SEATTLE_BLOCKFACES=10` (~200 mil filas) para mantener tiempos y almacenamiento bajo control.
- **SFMTA `imvp-dq3v`:** 2017-01-01 a 2026-12-16; `data.sfgov.org` redirige a `data.sf.gov`. Inventario `8vzz-qzz9`: 38.873 parquímetros en 38 barrios.
- Smoke test real con 2 blockfaces × 2 días en Seattle (2.640 filas) y 5 parquímetros × 1 mes en SF (12 sesiones): pipeline completo hasta Parquet agregado sin errores.

### Corrida real en BigQuery Sandbox

Ejecutada sobre el proyecto `csa-obra-jp` sin billing, con datasets aislados `bronze_parking`, `silver_parking` y `gold_parking` (sin tocar los datasets existentes `csa_*`):

- Ingesta Seattle (30 días, 10 blockfaces, 5 áreas): 180.002 filas raw, 3.002 filas horarias.
- Ingesta SF (6 meses, 150 parquímetros, 5 barrios): 11.389 transacciones y 11.389 sesiones.
- `dbt build`: 3 vistas + 5 tablas + 23 tests, **31 PASS / 0 ERROR**.
- Almacenamiento BigQuery agregado: ~19,6 MB (`bronze_parking` 18,6 MB, `silver_parking` 0,16 MB, `gold_parking` 0,84 MB), muy por debajo del límite de 10 GiB del sandbox.
- Export Tableau generado en `exports/tableau/`: `dim_calendar.csv`, `dim_zone.csv`, `f_occupancy_hourly.csv`, `f_sf_sessions.csv`.
- Forecast (holdout 14 días, baseline por zona-hora): `occupancy_forecast` 661 filas, MAE 0.136, pinball loss 0.044, cobertura 0.732.
- Pricing: `price_scenarios` 6.004 filas (4 multiplicadores × 1.501 zona-hora, elasticidad 0.5, precio base ilustrativo US$3.0) y `price_recommendations` 1.501 filas; ambos cargados en `gold_parking`.
- Guía de armado del dashboard: [docs/tableau-public-quickstart.md](docs/tableau-public-quickstart.md).

## Dashboard publicado

- Tableau Public: https://public.tableau.com/views/ParkingRevenueManagement-SeattleSF/Dashboard1

## Capa IA Gemini (demo interactiva local)

Tableau Public no ejecuta código Python ni llamadas a APIs de LLM, por lo que la capa IA se muestra en un dashboard complementario en Streamlit:

```bash
make parking        # levanta Streamlit en segundo plano y abre http://localhost:8501
make parking-stop   # detiene la app
```

También se puede ejecutar en primer plano con:
```bash
source .venv/bin/activate
streamlit run app.py --server.port 8501
```

También por CLI:

```bash
python -m parking_mvp.cli ask "¿Cuántas zonas hay en total?"
```

La app tiene dos pestañas: **Dashboard Tableau** (embebe el dashboard público de Tableau Public) y **Capa IA Gemini** (pregunta, SQL generado, guardarraíles y tabla de resultados desde BigQuery Sandbox). Requiere `GEMINI_API_KEY` y `BIGQUERY_PROJECT` en `.env`.

## Documentación

- [Guía BigQuery Sandbox](docs/bigquery-sandbox-guide.md)
- [Guía Tableau Public](docs/tableau-guide.md)
- [Guía rápida dashboard Tableau Public](docs/tableau-public-quickstart.md)
- [Guía de despliegue AWS (espejo opt-in)](docs/aws-deployment-guide.md)
- [Guía de estudio GCP → AWS](docs/study-guide-gcp-to-aws.md)
- [Evaluación Gemini](docs/gemini-eval.md)
- [Costos y gratuidad](docs/cost-and-credits.md)
- [Diseño aprobado original](docs/superpowers/specs/2026-12-17-parking-mvp-design.md)
- [Plan de implementación](docs/superpowers/plans/2026-12-17-parking-mvp.md)

## Seguridad y límites

- No guardar claves, tokens ni archivos de servicio en el repositorio.
- No habilitar facturación en el proyecto BigQuery si quieres garantizar costo cero.
- Tablas del sandbox expiran a los 60 días; se pueden reconstruir con `load-bigquery` + `dbt build`.
- No afirmar causalidad en elasticidad sin variación histórica de tarifas que la identifique.
- La Ley 20.967 se modela como restricción de escenarios; no es asesoría legal.
- Los escenarios están en USD; no se convierten a CLP como si fueran datos reales.
