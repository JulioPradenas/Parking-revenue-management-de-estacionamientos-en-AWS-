# Parking Revenue Management MVP — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Execution method chosen: **native** (inline, one task at a time).

**Goal:** Construir el MVP AWS-native de parking revenue management con datos mínimos, desde ingesta hasta forecast probabilístico, escenarios tarifarios, Gemini acotado y extractos Tableau Public.

**Architecture:** Python recolecta muestra filtrada de Socrata y la guarda en S3/Parquet; Redshift Serverless recibe agregados horarios con COPY; dbt-redshift construye silver/gold; LightGBM y OR-Tools generan forecast y escenarios; Tableau Public consume extractos. Todo corre local/mockeado por defecto y el deploy AWS es opt-in.

**Tech Stack:** Python 3.11+, pandas, pyarrow, requests, boto3, pytest, dbt-redshift, SQL, LightGBM, OR-Tools (opcional), Terraform, GitHub Actions, Tableau Public.

**Spec:** `docs/superpowers/specs/2026-12-17-parking-mvp-design.md`

## Global Constraints

- No cargar históricos completos: Seattle ~90 días y 30–40 blockfaces; SF ~6 meses y 100–150 parquímetros.
- Schema Redshift: `bronze_parking`, `silver_parking`, `gold_parking`.
- Defaults: `seattle_days=90`, `seattle_blockfaces=40`, `sf_months=6`, `sf_meters=150`, `random_seed=42`.
- Tests offline por defecto, sin credenciales; integración AWS opt-in.
- No MWAA, SageMaker, Redshift ML, QuickSight ni credenciales en el repo.
- Gemini opcional; pipeline funciona sin `GEMINI_API_KEY`.
- Documentación en español; identificadores en inglés snake_case.
- Cada tarea termina con tests verdes y commit propio.

## Review Focus

- Muestra menor a 2 blockfaces o meses sin filas debe fallar con error claro, no generar marts vacío.
- Paginación Socrata con respuesta vacía o 429/5xx no debe duplicar filas ni entrar en loop infinito.
- Fechas/zonas sin datos en holdout no deben filtrarse al entrenamiento; split temporal.
- Reglas de cobro: minutos 0, negativos, 30, 35, 40 y 60 con precio 0 o tarifa válida.
- SQL de Gemini debe rechazar DML/DDL, múltiples sentencias y comentarios maliciosos; aplicar LIMIT si falta.
- Si `S3_BUCKET` o `AWS_PROFILE` están vacíos, modo local no debe intentar conexiones AWS.

---

### Task 1: Scaffold, configuración y CLI base

**Files:**
- Create: `pyproject.toml`, `src/parking_mvp/__init__.py`, `src/parking_mvp/config.py`, `src/parking_mvp/cli.py`, `tests/test_config.py`
- Modify: `.env.example`, `README.md`

**Interfaces:**
- Produces: `Settings` dataclass con `aws_region: str`, `aws_profile: str | None`, `s3_bucket: str | None`, `s3_prefix: str`, `redshift_workgroup: str | None`, `redshift_database: str`, `seattle_days: int`, `seattle_blockfaces: int`, `sf_months: int`, `sf_meters: int`, `random_seed: int`.
- Produces: `load_settings(environ: Mapping[str, str] | None = None) -> Settings`; valida `30 <= seattle_days <= 120`, `10 <= seattle_blockfaces <= 80`, `2 <= sf_months <= 12`, `20 <= sf_meters <= 300`; lanza `ValueError`.
- CLI: `python -m parking_mvp.cli status` imprime configuración no secreta.

- [ ] **Step 1:** `tests/test_config.py` con `test_defaults()` (90/40/6/150/42), `test_rejects_out_of_range()` para `SEATTLE_DAYS="0"`, `test_bucket_is_optional()` (`S3_BUCKET` vacío → `None`).
- [ ] **Step 2:** Ejecutar `pytest tests/test_config.py -v`; falla por módulo inexistente.
- [ ] **Step 3:** Implementar `config.py` y `cli.py`; dependencias en `pyproject.toml`.
- [ ] **Step 4:** `pytest tests/test_config.py -v` y `python -m parking_mvp.cli status` pasan.
- [ ] **Step 5:** Commit `chore: scaffold parking mvp config`.

### Task 2: Cliente Socrata y selección determinística de muestra

**Files:**
- Create: `src/parking_mvp/socrata.py`, `src/parking_mvp/selection.py`, `tests/test_socrata.py`, `tests/test_selection.py`

**Interfaces:**
- `SocrataClient(domain: str, dataset_id: str, app_token: str | None = None, timeout: float = 30.0, session=None)` con `count(where=None) -> int` y `pages(where=None, select=None, order=None, limit=50_000) -> Iterator[list[dict]]`.
- `select_ids(ids: Sequence[str], n: int, seed: int) -> list[str]` (orden estable, sin duplicados, error si `n > len(ids)`).
- `build_where(id_column, ids, time_column, start, end) -> str` con comillas escapadas y rango `>=`/`<`.

**Nota:** consultar metadatos de datasets (Seattle `7c2e-uany`, SF `imvp-dq3v`) para fijar columnas reales; si difieren, actualizar constantes y no tests.

- [ ] **Step 1:** Tests: `test_socrata_pagination_uses_app_token`, `test_retry_on_429`, `test_select_ids_is_deterministic`, `test_build_where_quotes_strings_and_dates`.
- [ ] **Step 2:** `pytest tests/test_socrata.py tests/test_selection.py -v`; falla.
- [ ] **Step 3:** Implementar cliente con `requests` y backoff acotado; selección y constructor SoQL.
- [ ] **Step 4:** Tests verdes sin red.
- [ ] **Step 5:** Commit `feat: add socrata client and deterministic sample selection`.

### Task 3: Ingesta raw a S3/Parquet y agregación horaria

**Files:**
- Create: `src/parking_mvp/ingest.py`, `src/parking_mvp/aggregate.py`, `tests/test_ingest.py`, `tests/test_aggregate.py`

**Interfaces:**
- `write_parquet(rows: Iterable[Mapping[str, Any]], path: Path) -> int`.
- `upload_file(local_path: Path, bucket: str | None, key: str, s3_client=None) -> None` (boto3 lazy; no llamada si bucket vacío/None).
- `aggregate_seattle_hourly(df) -> pd.DataFrame` devuelve `blockface_id`, `hour_ts`, `occupancy_rate`, `paid_spaces`, `samples`.
- `aggregate_sf_sessions(df, meters) -> pd.DataFrame` devuelve `meter_id`, `zone_id`, `hour_ts`, `duration_min`, `revenue_usd`.

- [ ] **Step 1:** Tests con DataFrames pequeños y tmp_path: `test_write_parquet_returns_row_count`, `test_seattle_aggregation_grain` (2 filas mismo blockface/hora → 1 fila, promedio, samples==2), `test_sf_duration_and_revenue` (30 min y 2.5 → `duration_min==30`, `revenue_usd==2.5`).
- [ ] **Step 2:** Ejecutar y verificar fallo.
- [ ] **Step 3:** Implementar con pandas/pyarrow; validar columnas/tipos; sin AWS en tests.
- [ ] **Step 4:** Tests verdes y `pytest -q`.
- [ ] **Step 5:** Commit `feat: add raw ingestion and hourly aggregation`.

### Task 4: Proyecto dbt-redshift, schemas y contratos

**Files:**
- Create: `dbt/parking/dbt_project.yml`, `dbt/parking/profiles.yml.example`
- Create: `dbt/parking/models/staging/{stg_seattle_occupancy.sql,stg_sf_transactions.sql,schema.yml}`
- Create: `dbt/parking/models/intermediate/{int_occupancy_hourly.sql,suite.yml}`
- Create: `dbt/parking/models/marts/{f_occupancy_hourly.sql,f_sf_sessions.sql,dim_calendar.sql,dim_zone.sql,schema.yml}`
- Create: `sql/redshift/00_schemas.sql`, `tests/test_dbt_contracts.py`

**Interfaces:**
- `dbt build --project-dir dbt/parking --profiles-dir dbt/parking --target redshift` (cuando exista perfil real).
- Modelos staging views; intermediate/marts tablas; schemas `bronze_parking`, `silver_parking`, `gold_parking`.
- `test_dbt_contracts.py` verifica archivos, modelos, claves y tests de calidad en YAML/SQL.

- [ ] **Step 1:** `test_dbt_contracts.py` con asserts de archivos/keys y `test_schema_names`.
- [ ] **Step 2:** Ejecutar; fallo.
- [ ] **Step 3:** Implementar modelos dbt y `00_schemas.sql`; documentar que CI no ejecuta contra Redshift.
- [ ] **Step 4:** Tests verdes; si `dbt` está instalado, `dbt parse`; si no, nota.
- [ ] **Step 5:** Commit `feat: add redshift dbt models and contracts`.

### Task 5: Cliente Redshift Data API, Terraform AWS y teardown

**Files:**
- Create: `src/parking_mvp/warehouse.py`, `tests/test_warehouse.py`
- Create: `infra/terraform/{versions.tf,providers.tf,variables.tf,main.tf,outputs.tf}`
- Create: `scripts/teardown.sh`, `tests/test_terraform_contracts.py`

**Interfaces:**
- `execute_statement(sql: str, workgroup: str, database: str, region: str, client=None, sleep=1.0) -> list[dict]` con `boto3.client("redshift-data")`; polling acotado; error explícito.
- Terraform: S3 bucket, IAM role lectura S3, namespace/workgroup Redshift Serverless con `create_redshift` (default `false` para evitar costos accidentales) y AWS Budgets.
- `scripts/teardown.sh` con confirmación para borrar workgroup/namespace/vaciar bucket.

- [ ] **Step 1:** Tests con boto3 mockeado: `test_execute_statement_polls_until_finished`, `test_raises_on_failed_statement`; asserts de recursos/variables `.tf`.
- [ ] **Step 2:** Fallo.
- [ ] **Step 3:** Implementar `warehouse.py`, Terraform mínimo y teardown; sin `terraform apply` en tests.
- [ ] **Step 4:** Tests verdes; validar `terraform fmt -check` si está instalado.
- [ ] **Step 5:** Commit `feat: add redshift data api helper and terraform scaffold`.

### Task 6: Forecast probabilístico por zona-hora

**Files:**
- Create: `src/parking_mvp/forecast.py`, `tests/test_forecast.py`

**Interfaces:**
- `make_features(df) -> pd.DataFrame` requiere `zone_id`, `hour_ts`, `occupancy_rate`; añade `hour`, `dayofweek`, `is_weekend`, lags 1/24/168 sin fuga futura.
- `train_quantile_forecast(df, holdout_days=14, quantiles=(0.1,0.5,0.9), seed=42) -> tuple[pd.DataFrame, dict[str,float]]` devuelve `zone_id`, `hour_ts`, `p10`, `p50`, `p90` y métricas `mae`, `pinball_loss`, `coverage`.
- Si LightGBM no está, baseline determinístico por hora histórica.

- [ ] **Step 1:** Tests: `test_quantiles_are_ordered`, `test_holdout_uses_last_days`, `test_perfect_forecast_metrics`.
- [ ] **Step 2:** Fallo.
- [ ] **Step 3:** Implementar features, split temporal, modelo(s) y métricas.
- [ ] **Step 4:** `pytest tests/test_forecast.py -v` verde.
- [ ] **Step 5:** Commit `feat: add probabilistic occupancy forecasting`.

### Task 7: Reglas de cobro y escenarios tarifarios

**Files:**
- Create: `src/parking_mvp/pricing.py`, `tests/test_pricing.py`

**Interfaces:**
- `ChargeRule(mode: Literal["per_minute", "blocks"], unit_price: float, initial_minutes: int = 30, block_minutes: int = 10)`.
- `charge_for_minutes(minutes: int, rule: ChargeRule) -> float`: `per_minute` cobra minutos exactos; `blocks` aplica mínimo inicial y tramos; error para negativos/precio negativo.
- `simulate_price_scenarios(hourly_df, elasticity, price_multipliers) -> pd.DataFrame` con `zone_id`, `hour_ts`, `price_multiplier`, `expected_occupancy`, `expected_revenue`.
- `choose_best_price(scenarios) -> pd.DataFrame` elige mayor ingreso esperado por zona-hora.

- [ ] **Step 1:** Tests: `test_per_minute_charge_has_no_rounding`, `test_blocks_minimum_30_and_increment_10`, `test_simulation_revenue_formula`, `test_rejects_negative_inputs`.
- [ ] **Step 2:** Fallo.
- [ ] **Step 3:** Implementar reglas parametrizadas y documentar que es escenario, no asesoría legal; OR-Tools queda como extensión.
- [ ] **Step 4:** Tests verdes.
- [ ] **Step 5:** Commit `feat: add pricing rules and tariff scenarios`.

### Task 8: Guardarraíles Gemini, export Tableau, documentación y CI

**Files:**
- Create: `src/parking_mvp/text_to_sql.py`, `src/parking_mvp/export_tableau.py`
- Create: `tests/test_text_to_sql.py`, `tests/test_export_tableau.py`
- Create: `docs/gemini-eval.md`, `docs/tableau-guide.md`, `docs/cost-and-credits.md`, `.github/workflows/ci.yml`
- Modify: `README.md`

**Interfaces:**
- `validate_read_only_sql(sql: str) -> str`: solo `SELECT`/`WITH ... SELECT`; rechaza DML/DDL, múltiples sentencias, `COPY`, `UNLOAD`, `CALL`, `MERGE`; añade `LIMIT 1000` si falta.
- `export_tableau(df, out_dir: Path, name: str) -> Path`: escribe CSV UTF-8 en `exports/tableau`.
- `build_prompt(question: str, schema: str) -> str` y `generate_sql(question, schema, client=None)` (Gemini solo si hay key; sin key `RuntimeError`).
- CI: `pytest -q` y `ruff check` si está configurado; sin secretos.

- [ ] **Step 1:** Tests: `test_valid_select_gets_limit`, `test_cte_is_allowed`, `test_dml_and_multiple_statements_rejected`, `test_export_tableau_writes_csv`.
- [ ] **Step 2:** Fallo.
- [ ] **Step 3:** Implementar guardarraíles, export, documentación y workflow.
- [ ] **Step 4:** `pytest -q` completo verde y `git status` limpio.
- [ ] **Step 5:** Commit `feat: add sql guardrails, tableau export and docs`.

## Self-Review

**Cobertura vs spec:** ingesta (T2–T3), S3/Parquet (T3), Redshift/dbt (T4–T5), forecast (T6), tarifas/ley (T7), Gemini/Tableau/CI (T8), costos/README (T5/T8). El dashboard Tableau manual queda documentado en T8.

**Tipos/contratos:** `Settings` (T1) → selección/ingesta (T2–T3) → modelos dbt (T4) → forecast/pricing (T6–T7); columnas congeladas en spec e interfaces.

**Revisión de riesgos:** los cinco Review Focus tienen tests asignados en T2, T3, T6, T7 y T8.
