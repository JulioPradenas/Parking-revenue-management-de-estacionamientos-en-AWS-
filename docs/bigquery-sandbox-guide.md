# BigQuery Sandbox sin tarjeta ni gastos

## Qué es y qué incluye

BigQuery Sandbox permite usar BigQuery sin cuenta de facturación ni tarjeta de crédito. Google no puede cobrar porque el proyecto no tiene billing asociado.

| Recurso | Límite Sandbox |
|---|---|
| Almacenamiento | 10 GiB (límite de por vida del sandbox; borrar tablas no devuelve el cupo) |
| Consultas procesadas | 1 TiB al mes |
| Expiración | Tablas, vistas y particiones se eliminan a los 60 días |
| No soportado | DML (`INSERT/UPDATE/DELETE/MERGE`), streaming, BigQuery Data Transfer Service, consultas programadas |
| Sí soportado | DDL (`CREATE TABLE AS SELECT`, `CREATE VIEW`), cargas batch, `SELECT` |

Nuestro pipeline carga Parquet por lotes y dbt crea tablas con `CREATE OR REPLACE TABLE AS SELECT` y vistas. No usa DML ni streaming.

## Paso 1: crear el proyecto Sandbox

1. Entra a https://console.cloud.google.com/bigquery con tu cuenta de Google.
2. Acepta términos y elige país. No necesitas agregar método de pago.
3. Crea un proyecto, por ejemplo `parking-mvp-sandbox`, con **No organization** y ubicación `US`.
4. Verifica que aparezca el aviso de **BigQuery Sandbox** en la página de BigQuery.
5. No hagas clic en "Upgrade" ni vincules una cuenta de facturación.

## Paso 2: autenticar la CLI y Python

Instala Google Cloud CLI y autentica con tu usuario (OAuth, sin service account):

```bash
brew install --cask google-cloud-sdk
gcloud init
gcloud config set project parking-mvp-sandbox
gcloud auth application-default login
```

Si `gcloud init` no crea/activa el proyecto, hazlo antes desde la consola de BigQuery.

Verifica que la API de BigQuery esté habilitada en el proyecto (el sandbox normalmente la deja activa):

```bash
gcloud services enable bigquery.googleapis.com
```

No se necesita facturación para esta habilitación.

## Paso 3: instalar dependencias del proyecto

```bash
cd /Users/julio/Documents/parking
source .venv/bin/activate
uv pip install --python .venv/bin/python -e ".[dev,bigquery,dbt]"
cp .env.example .env
```

Edita `.env`:

```env
BIGQUERY_PROJECT=parking-mvp-sandbox
BIGQUERY_LOCATION=US
SEATTLE_DAYS=30
SEATTLE_BLOCKFACES=10
SF_MONTHS=6
SF_METERS=150
```

## Paso 4: ingesta local y carga a BigQuery

```bash
python -m parking_mvp.cli ingest --output-dir data
python -m parking_mvp.cli load-bigquery --project parking-mvp-sandbox
```

El loader crea el dataset `bronze_parking` y las tablas `seattle_occupancy_raw`, `seattle_blockfaces_raw`, `sf_transactions_raw` y `sf_meters_raw`. Revisa en BigQuery Studio los bytes cargados; el sample recomendado ocupa mucho menos de 1 GiB, lejos del límite de 10 GiB.

## Paso 5: construir silver/gold con dbt-bigquery

```bash
cp dbt/parking/profiles.yml.example dbt/parking/profiles.yml
export BIGQUERY_PROJECT=parking-mvp-sandbox
export BIGQUERY_LOCATION=US
dbt build --project-dir dbt/parking --profiles-dir dbt/parking
```

Esto crea los datasets `silver_parking` y `gold_parking` con `dim_calendar`, `dim_zone`, `f_occupancy_hourly` y `f_sf_sessions`, y ejecuta los tests de dbt.

Si aparece un error `billingNotEnabled`, significa que se intentó DML, streaming o una función no soportada. Nuestros modelos no usan DML; revisa el SQL del modelo que falló.

## Paso 6: exportar para Tableau Public

```bash
python -m parking_mvp.cli export-tableau --project parking-mvp-sandbox --out-dir exports/tableau
```

Genera `dim_calendar.csv`, `dim_zone.csv`, `f_occupancy_hourly.csv` y `f_sf_sessions.csv`. Luego sigue [la guía de Tableau](tableau-guide.md).

## Paso 7: verificar gratuidad

- En la consola de Google Cloud, **Billing** debe mostrar que el proyecto no tiene cuenta de facturación.
- En BigQuery Studio puedes revisar el uso de bytes procesados del mes.
- Evita subir los 90 días × 40 blockfaces completos: el sample recomendado de 30 días × 10 blockfaces mantiene el uso bajo (decenas de MB).
- Las tablas expiran a los 60 días; si quieres conservar resultados para el portafolio, guarda los CSV exportados en `exports/` fuera de git o compártelos en Tableau Public.
