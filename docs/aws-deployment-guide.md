# Espejo AWS: guía de despliegue cuando tengas cuenta

Ruta principal gratuita: BigQuery Sandbox + Tableau Public. Esta guía deja el mismo proyecto listo para desplegar en AWS (S3 + Redshift Serverless + dbt-redshift + Tableau Public) cuando tengas cuenta o tarjeta habilitada. Nada de esto se ejecutó todavía; los tests y el parseo corren offline.

## Arquitectura equivalente

```
Socrata -> Python ingesta -> data/raw/*.parquet
  -> S3 s3://bucket/parking-mvp/raw/...
  -> COPY (IAM role) -> Redshift bronze_parking.tabla_raw
  -> dbt-redshift -> silver_parking -> gold_parking
  -> forecast/pricing Python -> CSV -> Tableau Public
```

## 1. Prerrequisitos AWS

1. Cuenta AWS activa (si usas la existente revisa Cost Explorer y activa MFA).
2. Usuario IAM `julio-admin` con MFA y access key, perfil CLI:
```bash
aws configure --profile parking-mvp
aws sts get-caller-identity --profile parking-mvp
```
3. No guardar credenciales en el repo. `.env` está en `.gitignore`.

## 2. Variables en `.env`

```env
AWS_REGION=us-east-1
AWS_PROFILE=parking-mvp
S3_BUCKET=parking-mvp-<TU_ACCOUNT_ID>
S3_PREFIX=parking-mvp
REDSHIFT_WORKGROUP=parking-mvp-wg
REDSHIFT_DATABASE=parking
REDSHIFT_NAMESPACE=parking-mvp-ns
REDSHIFT_IAM_ROLE=arn:aws:iam::<TU_ACCOUNT_ID>:role/parking-mvp-redshift-s3-read
REDSHIFT_HOST=<endpoint-del-workgroup>
REDSHIFT_USER=adminuser
REDSHIFT_PASSWORD=<password-admin>
REDSHIFT_PORT=5439
```

`S3_BUCKET` se conoce tras `terraform apply` (output `bucket_name`); `REDSHIFT_IAM_ROLE` es el output `redshift_role_arn`.

## 3. Terraform: S3 + IAM + Budgets primero

```bash
cd infra/terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan
terraform output bucket_name
terraform output redshift_role_arn
```

Por defecto `create_redshift=false`: solo crea bucket S3, rol IAM de lectura y presupuesto de US$5 con alerta al 80%. No genera costo relevante.

### Crear Redshift Serverless solo para sesiones de trabajo

```bash
terraform apply -var="create_redshift=true"
terraform output redshift_workgroup_name
```

Cada hora de cómputo activo cuesta aproximadamente US$2,88 con `base_capacity=8`. Al terminar la sesión:

```bash
./scripts/teardown.sh
```
Esto borra workgroup y namespace (no solo los pausa) y vacía el bucket si lo indicas. Los datos se pueden reconstruir con la ingesta.

## 4. Ingesta local y carga a S3 + Redshift

```bash
# si no tienes data/ local
python -m parking_mvp.cli ingest --output-dir data

# sube los 4 Parquet a S3 y ejecuta TRUNCATE + COPY a bronze_parking
python -m parking_mvp.cli load-redshift --data-dir data
```

Antes del primer COPY, aplica el DDL bronze en Redshift (schema `bronze_parking` y 4 tablas):

```bash
# usando Query Editor v2 o psql con REDSHIFT_HOST/USER/PASSWORD
# archivo: sql/redshift/01_bronze_tables.sql
```

El comando `load-redshift` crea el schema `bronze_parking` solo si ya aplicaste `00_schemas.sql`. Tablas esperadas:
- `bronze_parking.seattle_occupancy_raw`
- `bronze_parking.seattle_blockfaces_raw`
- `bronze_parking.sf_transactions_raw`
- `bronze_parking.sf_meters_raw`

## 5. dbt-redshift

```bash
cp dbt/parking_redshift/profiles.yml.example dbt/parking_redshift/profiles.yml
export REDSHIFT_HOST=...
export REDSHIFT_USER=adminuser
export REDSHIFT_PASSWORD=...
export REDSHIFT_DATABASE=parking
export REDSHIFT_PORT=5439
dbt build --project-dir dbt/parking_redshift --profiles-dir dbt/parking_redshift
```

Modelos equivalentes a BigQuery: staging (`stg_seattle_occupancy`, `stg_sf_transactions`, `stg_sf_meters`), intermediate (`int_occupancy_hourly`) y marts (`f_occupancy_hourly`, `f_sf_sessions`, `dim_calendar`, `dim_zone`) con los mismos tests de calidad.

## 6. Forecast, pricing y Tableau

```bash
python -m parking_mvp.cli analytics --data-dir data --export-dir exports/tableau --project ""
```

Los CSV para Tableau Public son exactamente los mismos que usa la ruta BigQuery (`exports/tableau/*.csv`).

## 7. Validación offline ya incluida

- Tests de contratos de `dbt/parking_redshift` (`tests/test_dbt_redshift_mirror.py`).
- Tests de generación SQL de COPY/TRUNCATE y carga S3 (`tests/test_aws_load.py`).
- `sql/redshift/00_schemas.sql` y `01_bronze_tables.sql`.
- Terraform: `terraform fmt -check -recursive infra/terraform`.

## 8. Checklist de sesión AWS

- [ ] Presupuesto US$5 creado y alertas activas.
- [ ] `create_redshift=true` solo cuando vayas a correr la sesión.
- [ ] `load-redshift` ejecutado sin errores.
- [ ] `dbt build` con tests verdes.
- [ ] CSV exportados para Tableau.
- [ ] `./scripts/teardown.sh` ejecutado al terminar.
- [ ] Revisar Cost Explorer al día siguiente.
