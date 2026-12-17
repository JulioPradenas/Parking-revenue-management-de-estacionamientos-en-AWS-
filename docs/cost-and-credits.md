# Costos, créditos y teardown

## Supuestos

- Cuenta AWS nueva/elegible en Free plan: hasta US$200 de créditos por 6 meses.
- Crédito Redshift Serverless: hasta US$300 por 90 días cuando aplique.
- No se garantiza costo cero: el objetivo es mantener el gasto dentro de créditos y evitar recursos encendidos 24/7.

## Servicios usados

| Servicio | Uso | Control de costo |
|---|---|---|
| S3 | Parquet raw y detalle < 1–2 GB | Lifecycle opcional; borrar con teardown |
| Redshift Serverless | Namespace/workgroup solo en sesiones de trabajo | `create_redshift=false` por defecto; borrar workgroup/namespace al terminar |
| AWS Budgets | Alerta mensual (por defecto US$20, umbral 80%) | Ajustar `monthly_budget_usd` y `alert_emails` |
| IAM | Rol de lectura S3 para COPY | Permisos acotados al bucket/prefijo |

No se usan MWAA, SageMaker, Redshift ML, QuickSight ni Glue jobs grandes en la ruta crítica.

## Flujo de sesión de trabajo

1. Aplicar Terraform con `create_redshift=true` solo cuando se vaya a ejecutar COPY/dbt.
2. Ejecutar ingesta, COPY y `dbt build`.
3. Exportar marts y detener/borrar el workgroup al terminar.
4. Opcional: destructor completo con confirmación.

```bash
export AWS_REGION=us-east-1
export S3_BUCKET="parking-mvp-<account-id>"
export REDSHIFT_WORKGROUP="parking-mvp-wg"
export REDSHIFT_NAMESPACE="parking-mvp-ns"
./scripts/teardown.sh
```

## Reglas

- Nunca guardar claves, tokens ni credenciales en el repositorio.
- No dejar el workgroup encendido sin necesidad.
- Revisar Cost Explorer y Budgets semanalmente.
- Si la cuenta ya existía, no asumir créditos de Free plan.
