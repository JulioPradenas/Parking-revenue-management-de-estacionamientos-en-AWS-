# Costos y gratuidad

## Ruta principal: costo cero garantizado con BigQuery Sandbox

La ruta principal del MVP usa **BigQuery Sandbox** y **Tableau Public**, sin cuenta de facturación de Google Cloud ni tarjeta de crédito. Si el proyecto no tiene billing asociado, Google no puede realizar cargos.

| Recurso | Límite Sandbox | Uso esperado del MVP |
|---|---|---|
| Almacenamiento | 10 GiB de por vida del sandbox | Decenas de MB con sample recomendado |
| Consultas procesadas | 1 TiB al mes | Muy por debajo (datos de ~200 mil filas raw) |
| Expiración | 60 días para tablas/vistas/particiones | Se reconstruye con `load-bigquery` + `dbt build` |
| DML / streaming / scheduled queries | No soportado | No se usan |
| Costo | US$0 | US$0 |

Controles:
- No hacer clic en "Upgrade" ni vincular cuenta de facturación en el proyecto.
- Mantener `SEATTLE_DAYS=30` y `SEATTLE_BLOCKFACES=10` para no acercarse al límite de 10 GiB ni demorar horas en Socrata.
- `profiles.yml.example` define `maximum_bytes_billed: 1000000000` (1 GB por consulta) como guardarraíl adicional en dbt.
- Tableau Public es gratuito; los CSV se exportan localmente a `exports/tableau`.

## Ruta AWS/Redshift (opcional, no usada por defecto)

El repositorio conserva `infra/terraform/`, `src/parking_mvp/warehouse.py` y `scripts/teardown.sh` como alternativa opt-in. En una cuenta AWS existente sin créditos Free plan sí hay costos reales: S3 cuesta centavos al mes y Redshift Serverless puede costar ~US$2,88 por hora con `base_capacity=8`. Si algún día se usa esa ruta:
- Mantener `create_redshift=false` salvo sesiones puntuales.
- Configurar AWS Budgets y teardown con `./scripts/teardown.sh`.
- Nunca guardar credenciales en el repositorio.
