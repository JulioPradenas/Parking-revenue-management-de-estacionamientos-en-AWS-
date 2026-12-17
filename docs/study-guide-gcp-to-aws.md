# Guía de estudio: explicar el proyecto y traducir GCP → AWS en entrevistas

Objetivo: que puedas explicar con naturalidad el proyecto de parking (construido y ejecutado en GCP con BigQuery Sandbox + Tableau Public) y también cualquier otro proyecto que tengas en GCP, traduciéndolo a AWS si te preguntan "¿cómo lo harías en AWS?".

## 1. Guion de 2–3 minutos para explicar este proyecto

> "Construí un MVP de revenue management para estacionamientos públicos usando datos abiertos de Seattle y San Francisco. El problema de negocio es entender ocupación e ingresos por zona y hora, pronosticar ocupación con incertidumbre y evaluar escenarios de tarifa compatibles con fasos regulatorios chilenos como la Ley 20.967.
>
> En la práctica, la arquitectura tiene cinco capas. Primero, ingesta en Python desde la API Socrata: selecciono una muestra reproducible con semilla fija, unos 30 días y 10 blockfaces en Seattle y 6 meses y 150 parquímetros en San Francisco, y la guardo como Parquet local. Segundo, cargo esos Parquet por lotes a BigQuery Sandbox sin cuenta de facturación, en datasets separados por capa: bronze, silver y gold. Tercero, transformo con dbt: staging tipado, agregación horaria por blockface, joins con dimensiones de calendario y zona, y tests de calidad; todo corre sin DML usando CREATE TABLE AS SELECT y vistas, que es lo que permite el sandbox gratuito. Cuarto, sobre gold corro un forecast cuantílico por zona-hora con p10, p50 y p90, backtesting temporal de 14 días y métricas MAE, pinball loss y cobertura; además genero escenarios de tarifa con elasticidad supuesta explícita, sin claim causal, y una tabla de recomendación por máxima utilidad esperada. Quinto, exporto las tablas gold a CSV UTF-8 y armo el dashboard en Tableau Public.
>
> La decisión clave fue separar la lógica de negocio de la plataforma: la ingesta, los contratos de datos, dbt, forecast y pricing son portables. BigQuery Sandbox fue la ejecución gratuita para poder demostrar el flujo completo sin tarjeta; la misma arquitectura queda lista para desplegar en AWS con S3, Redshift Serverless, dbt-redshift y un rol IAM para COPY, controlado con presupuesto y teardown."

### Frases que conviene tener fluidas
- "Diguemos por capas: bronze es crudo conformado, silver es limpio y tipado, gold es el modelo de negocio."
- "El forecast es probabilístico por cuantiles, no solo un punto; evalúo con split temporal y no con shuffle."
- "La elasticidad es un supuesto de escenario, no evidencia causal: los datos no traen variación histórica de tarifas suficiente para identificarla."
- "La Ley 20.967 la modelo como restricción de reglas de cobro parametrizadas, no como asesoría legal."
- "Todo corre offline con tests y mocks; las integraciones cloud son opt-in."

## 2. Mapa GCP → AWS (servicios)

| Necesidad | GCP | AWS equivalente | Comentario para entrevista |
|---|---|---|---|
| Data warehouse serverless | BigQuery | Redshift Serverless | BigQuery separa cómputo/storage; Redshift Serverless cobra por RPU-hora y se pausa por inactividad |
| Data lake / archivos | Cloud Storage (GCS) | Amazon S3 | Bucket + prefijos + lifecycle; en AWS la ingesta raw suele vivir primero en S3 |
| Carga desde archivos | BigQuery load job / `bq load` | `COPY FROM S3` con IAM role | Redshift necesita rol IAM y formato explícito (Parquet/CSV) |
| Transformación SQL | dbt-bigquery | dbt-redshift | Mismos modelos lógicos; cambia el dialecto SQL |
| Autenticación local | OAuth / ADC (`gcloud auth application-default login`) | IAM user + access key o SSO + perfil CLI (`AWS_PROFILE`) | Nunca access keys de root |
| Permisos | IAM de Google Cloud (roles/miembros) | AWS IAM (usuarios, roles, políticas) | En AWS el cómputo asume roles; en GCP las cuentas de servicio son el equivalente |
| Cómputo serverless | Cloud Functions / Cloud Run | Lambda / ECS Fargate / App Runner | Cloud Run ↔ Fargate/App Runner; Functions ↔ Lambda |
| Orquestación | Cloud Composer (Airflow) | MWAA | Para MVP evitar ambos; scripts/CLI o Step Functions |
| DAG simple / paso a paso | Workflows / Cloud Composer | Step Functions | Step Functions expresa estados y reintentos; EventBridge para triggers |
| Colas / eventos | Pub/Sub | SNS + SQS / EventBridge / Kinesis | Pub/Sub ↔ SNS/SQS; Kinesis para streaming tipo Dataflow |
| Streaming / ETL gestionado | Dataflow | Glue Streaming / EMR / Kinesis Analytics | En MVP no se usa |
| Secrets | Secret Manager | Secrets Manager / SSM Parameter Store | Nunca secretos en el repo |
| Scheduler | Cloud Scheduler | EventBridge Scheduler | Queries programadas en BigQuery ↔ scheduled queries o EventBridge+Step Functions |
| BI | Looker / Looker Studio | Tableau (o QuickSight en AWS puro) | La capa visual es independiente del warehouse |
| Logs/monitoreo | Cloud Logging / Monitoring | CloudWatch | Alarmas de presupuesto con AWS Budgets |
| IAM de datos | BigQuery Data Editor/User | Permisos Redshift + IAM + Lake Formation si aplica | En Redshift el acceso a S3 es vía IAM role y policies |
| Redes | VPC / Private Service Connect | VPC / PrivateLink | Redshift y S3 permiten endpoints privados; el MVP no los exige |
| Contenedores | Artifact Registry + GKE/Cloud Run | ECR + EKS/Fargate | Pregunta común de arquitectura |

## 3. Traducir este proyecto capa por capa

| Capa del proyecto | Implementación GCP actual | Equivalente AWS ya preparado |
|---|---|---|
| Ingesta Socrata | `src/parking_mvp/pipeline.py` | Igual, sin cambios; escribir Parquet local o directo a S3 |
| Selección determinística | `selection.py` seed 42 | Igual |
| Almacenamiento raw | BigQuery `bronze_parking` | S3 `s3://bucket/parking-mvp/raw/...` + `sql/redshift/01_bronze_tables.sql` |
| Carga | `load-bigquery` con `google-cloud-bigquery` | `load-redshift` (`src/parking_mvp/aws_load.py`) = upload S3 + `COPY` vía Redshift Data API |
| Seguridad | Google OAuth ADC | IAM user/role + `aws configure --profile parking-mvp` + Terraform IAM |
| Transformación | `dbt/parking` (BigQuery) | `dbt/parking_redshift` (mismos modelos/contratos/tests, SQL Redshift) |
| Costos | BigQuery Sandbox sin billing (gratis) | Terraform: S3, AWS Budgets US$5, Redshift opt-in `create_redshift=false`, `scripts/teardown.sh` |
| Forecast | `forecast.py` + `analytics` | Igual; el modelo no depende del warehouse |
| Pricing | `pricing.py` + `analytics` | Igual |
| Visualización | `export-tableau` → CSV → Tableau Public | Mismos CSV → Tableau Public |
| IA text-to-SQL | Gemini con guardarraíles | Igual; opcionalmente Bedrock (fuera del MVP) |

## 4. Diferencias técnicas que debes saber mencionar

### SQL dialectos
- **BigQuery**: `TIMESTAMP_TRUNC`, `TIMESTAMP_DIFF`, `SAFE_DIVIDE`, `GENERATE_DATE_ARRAY`, `UNNEST`, `ANY_VALUE`; tipos `INT64`, `FLOAT64`, `STRING`, `TIMESTAMP`.
- **Redshift**: `DATE_TRUNC`, `DATEDIFF`, `DATEADD`, `WITH RECURSIVE`, `VARCHAR`, `DECIMAL`; `COPY` desde S3 con `IAM_ROLE`.
- Evita afirmar que "el SQL es igual": la lógica es igual, el dialecto cambia. En entrevista: "los modelos están separados por adaptador para mantener los mismos contratos".
- BigQuery Sandbox no permite DML (`INSERT/UPDATE/DELETE/MERGE`), por eso usamos `CREATE OR REPLACE TABLE AS SELECT` y vistas. Redshift sí permite DML, pero en el espejo mantenemos el mismo estilo de materialización.

### Costos
- **BigQuery Sandbox**: 10 GiB de almacenamiento, 1 TiB de consultas/mes, expiración 60 días, sin billing ni tarjeta.
- **AWS**: S3 cobra por GB/mes y requests; Redshift Serverless cobra por RPU-hora (~US$0,36 × 8 RPU = ~US$2,88/h con base 8) mientras hay cómputo activo. Se controla con Budgets, límites de RPU-horas, `create_redshift=false` y teardown.
- Narrativa: "en GCP usé el sandbox para demostrar costo cero; en AWS lo diseñé opt-in para no dejar recursos encendidos".

### Seguridad e IAM
- GCP: cuenta de usuario + ADC para desarrollo local; en producción cuentas de servicio con roles mínimos.
- AWS: usuario IAM sin root, MFA, access keys locales en `~/.aws/credentials`; cargas a Redshift con rol IAM de lectura S3; nunca credenciales en el repo.
- Secretos: `.env` local ignorado por git; equivalentes Secret Manager / AWS Secrets Manager.

### Orquestación
- Ruta actual: CLI Python (`ingest`, `load-bigquery`, `dbt build`, `analytics`, `export-tableau`).
- En AWS: misma secuencia desde un runner; si crece, Step Functions/EventBridge Scheduler; Cloud Composer ↔ MWAA quedaría para varios DAGs complejos, no para el MVP.

## 5. Método para traducir cualquier proyecto GCP → AWS

1. **Inventario**: lista cada servicio GCP y su rol (storage, cómputo, mensajería, scheduler, auth, BI). No empieces por el servicio AWS; empieza por la función.
2. **Datos**: define dónde vive el dato crudo, curado y servido. GCS→S3, BigQuery→Redshift/S3+Athena, Dataproc→EMR/Glue.
3. **Cómputo y orquestación**: decide qué pasa a Lambda/Fargate/ECS, Step Functions, Glue, MWAA o EKS según duración, concurrencia y acoplamiento.
4. **Seguridad**: traduce identidades (cuentas de servicio→roles IAM), permisos mínimos, secretos, cifrado KMS y trazabilidad Cloud Logging→CloudWatch.
5. **Costos**: modelo de pago (por uso vs reservado), presupuestos, etiquetas/tags, límites y teardown.
6. **Validación**: tests de contrato, `dbt parse`/tests, `terraform plan`, y una prueba mínima end-to-end antes de escalar. En la entrevista menciona que separas lógica portable de adaptadores de plataforma.

## 6. Preguntas típicas de entrevista y cómo responderlas

**¿Por qué BigQuery Sandbox y no AWS?**
"Quería demostrar el flujo completo end-to-end sin costo ni tarjeta; el sandbox me daba BigQuery real con límites gratuitos. La arquitectura quedó portable: la versión AWS está preparada con Terraform, S3, COPY y dbt-redshift, pero no la encendí para no generar cargos."

**¿Cómo organizaste las capas?**
"Bronze guarda lo crudo conformado; silver tipa, limpia y agrega por hora; gold modela los hechos y dimensiones de negocio. dbt aplica tests de not_null, unique y contratos de columnas."

**¿Cómo evitas fuga de información en el forecast?**
"El split es temporal: últimos 14 días como holdout, sin shuffle; las features usan rezagos y medias móviles solo de valores pasados dentro de cada zona."

**¿La elasticidad es causal?**
"No. Los datos públicos no tienen variación histórica de tarifas que identifique causalidad. Reporto escenarios con elasticidad supuesta y sensibilidad explícita; no hago claims causales."

**¿Cómo aplicarías esto a una empresa con datos reales en AWS?**
"Reemplazaría Socrata por conectores a la fuente o CDC, subiría raw a S3 con lifecycle y cifrado KMS, cargaría con COPY o Glue a Redshift, mantendría dbt-redshift con tests y linaje, y publicaría marts en Tableau o QuickSight con control de acceso. Agregaría presupuestos, alarmas, límites de RPU y separación de ambientes."

**¿Qué diferencia BigQuery de Redshift para este caso?**
"BigQuery es serverless por query, escala de almacenamiento separada y muy cómodo para exploración; Redshift Serverless cobra por RPU-hora, se integra natural con S3/IAM y es común en empresas AWS. Para volumen pequeño ambos sobran; la decisión es más de ecosistema y gobierno que de performance."

## 7. Glosario natural inglés/español

- "ingesta por lotes" = batch ingestion
- "capa cruda / curada / de negocio" = bronze / silver / gold layers
- "pruebas de calidad de datos" = data quality tests
- "predicción por intervalos" = probabilistic forecast / quantile forecasting
- "sin fuga de datos" = no data leakage
- "escenarios de precio" = pricing scenarios
- "despliegue opt-in" = opt-in deployment
- "borrado de recursos" = teardown
- "presupuesto y alertas" = budget and alarms
- "cuentas de servicio vs roles" = service accounts vs IAM roles

## 8. Checklist de práctica

- [ ] Explicar el proyecto en 2 minutos sin leer.
- [ ] Dibujar la arquitectura GCP y la AWS en una pizarra.
- [ ] Decir de memoria 10 pares GCP↔AWS.
- [ ] Explicar por qué no hay claim causal en elasticidad.
- [ ] Explicar cómo controlas costos en ambos entornos.
- [ ] Contar una decisión de diseño y su tradeoff (sandbox gratuito vs Redshift Serverless).
- [ ] Practicar la traducción de un proyecto propio usando el método de 6 pasos.
