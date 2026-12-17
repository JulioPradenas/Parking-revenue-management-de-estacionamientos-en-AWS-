# Parking Revenue Management MVP (AWS + Redshift)

> **Estado:** MVP implementado en local/mock; deploy AWS opt-in pendiente de credenciales reales.

MVP de portafolio basado en datos públicos de estacionamientos (Seattle y San Francisco) con contexto regulatorio chileno (Ley 20.967). Demuestra ingesta, calidad de datos, modelado con dbt/Redshift, pronóstico probabilístico de ocupación, simulación de tarifas y visualización.

## Alcance del MVP

- **Seattle Paid Parking Occupancy (`7c2e-uany`):** últimos ~90 días disponibles, 30–40 blockfaces de 4–5 áreas tarifarias.
- **SFMTA Meter Transactions (`imvp-dq3v`) + inventario `8vzz-qzz9`:** últimos ~6 meses, 100–150 parquímetros de 4–5 barrios; join por `post_id`.
- **S3:** Parquet particionado (detalle minuto a minuto se queda en S3).
- **Redshift Serverless:** agregados horarios y marts; sin cargar cientos de millones de filas.
- **dbt-redshift:** staging → intermediate → marts (`bronze_parking`/`silver_parking`/`gold_parking`) y tests de calidad.
- **Forecast:** LightGBM cuantílico si está instalado; baseline determinístico por zona-hora en caso contrario; backtesting temporal.
- **Pricing:** reglas `per_minute` y `blocks` (mínimo 30 min, tramos de 10 min) y escenarios de elasticidad explícita; sin claim causal.
- **Gemini:** text-to-SQL con guardarraíles (solo SELECT/WITH, sin comentarios, sin DML/DDL, LIMIT 1000) y evaluación acotada.
- **Tableau Public:** extractos CSV UTF-8 de tablas gold.

No se usan MWAA, SageMaker, QuickSight ni Redshift ML obligatorio en la ruta crítica. Orquestación local (Python/CLI); Step Functions/EventBridge queda como extensión.

## Arquitectura

```mermaid
flowchart LR
  A[Socrata API filtrada] --> B[Python ingesta local/Fargate]
  B --> C[S3 Parquet raw particionado]
  C --> D[Redshift Serverless COPY]
  D --> E[dbt-redshift: stg/silver/gold]
  E --> F[Forecast cuantílico zona-hora]
  F --> G[Escenarios tarifarios Ley 20.967]
  E --> H[Gemini text-to-SQL y resumen]
  E --> I[Tableau Public / extractos CSV]
```

## Estructura del repositorio

- `src/parking_mvp/config.py`: `Settings` y `load_settings` desde variables de entorno.
- `src/parking_mvp/socrata.py`, `selection.py`: cliente SoQL con paginación/retry y selección determinística (seed 42).
- `src/parking_mvp/ingest.py`, `aggregate.py`: Parquet, subida S3 opcional y agregados horarios.
- `dbt/parking/`: modelos dbt-redshift y tests de calidad; `sql/redshift/00_schemas.sql`.
- `src/parking_mvp/warehouse.py`: helper Redshift Data API con polling acotado.
- `infra/terraform/`: S3, IAM, Redshift Serverless opt-in (`create_redshift=false` por defecto) y AWS Budgets.
- `src/parking_mvp/forecast.py`: features sin fuga, backtesting temporal y métricas (MAE, pinball, cobertura).
- `src/parking_mvp/pricing.py`: reglas de cobro y escenarios de tarifa.
- `src/parking_mvp/text_to_sql.py`, `export_tableau.py`: guardarraíles Gemini y export CSV.
- `scripts/teardown.sh`: borrado con confirmación de workgroup/namespace y vaciado de bucket.

## Instalación y ejecución local

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
source .venv/bin/activate
cp .env.example .env
python -m parking_mvp.cli status
pytest -q
ruff check src tests
```

Extras opcionales: `pip install -e ".[ml]"` (LightGBM), `".[pricing]"` (OR-Tools), `".[gemini]"` (google-genai).

## Ingesta local desde Socrata

```bash
python -m parking_mvp.cli ingest --output-dir data
# con S3_BUCKET configurado en .env: sube además raw y agregados a S3
python -m parking_mvp.cli ingest --output-dir data --upload
```

Salidas locales (ignoradas por git): `data/raw/seattle/{occupancy,blockfaces}.parquet`, `data/raw/sf/{transactions,meters}.parquet`, `data/aggregated/{seattle_occupancy_hourly,sf_sessions}.parquet`.

### Hallazgos de la validación real (smoke test)

- **Seattle `7c2e-uany`:** datos 2025-01-02 a 2025-12-31 (dataset "2025 Paid Parking Occupancy"), observaciones por minuto (~660 filas por blockface-día). Con los defaults 90 días × 40 blockfaces se estiman ~2,4 M filas, por sobre el objetivo de 1–2 M y con descargas lentas. Para el MVP usar `SEATTLE_DAYS=30` y `SEATTLE_BLOCKFACES=10` (~200 mil filas) hasta validar tiempos/costos.
- **SFMTA `imvp-dq3v`:** 2017-01-01 a 2026-12-16; `data.sfgov.org` redirige a `data.sf.gov` (requests sigue la redirección). Inventario `8vzz-qzz9`: 38.873 parquímetros en 38 barrios.
- Smoke test real con 2 blockfaces × 2 días en Seattle (2.640 filas) y 5 parquímetros × 1 mes en SF (12 sesiones): pipeline completo hasta Parquet agregado sin errores.

## Configuración AWS (opt-in)

1. Copiar `dbt/parking/profiles.yml.example` a `dbt/parking/profiles.yml` con credenciales fuera del repo.
2. Revisar `infra/terraform/variables.tf`; mantener `create_redshift=false` hasta ejecutar sesiones reales.
3. `terraform -chdir=infra/terraform init && terraform -chdir=infra/terraform apply`.
4. Para Redshift: `-var="create_redshift=true"`.
5. Al terminar: `./scripts/teardown.sh`.

Los tests corren offline por defecto; con `S3_BUCKET` y `AWS_PROFILE` vacíos no se intenta ninguna conexión AWS.

## Documentación

- [Diseño aprobado](docs/superpowers/specs/2026-12-17-parking-mvp-design.md)
- [Plan de implementación](docs/superpowers/plans/2026-12-17-parking-mvp.md)
- [Guía Tableau Public](docs/tableau-guide.md)
- [Evaluación Gemini](docs/gemini-eval.md)
- [Costos, créditos y teardown](docs/cost-and-credits.md)

## Seguridad y costos

- Usa una cuenta AWS nueva/elegible en Free plan y Redshift Serverless solo durante sesiones de trabajo.
- Configura AWS Budgets, límites de RPU-horas y borra el workgroup al terminar.
- Nunca guardes claves, tokens ni archivos de servicio en el repositorio.
- Los datos son públicos; no ingresar columnas sensibles innecesarias de transacciones.
- La Ley 20.967 se modela como restricción de escenarios; no es asesoría legal.
- Los escenarios están en USD; no se convierten a CLP como si fueran datos reales.
