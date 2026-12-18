# Módulo 01 — Mapa GCP → AWS y relato de entrevista

## 1. La frase que abre la entrevista

> "Mi experiencia práctica está en GCP con BigQuery, dbt, Pub/Sub y Looker Studio, y en AWS conozco los equivalentes y los criterios de diseño: S3 como data lake, Redshift como warehouse columnar MPP, IAM para permisos y roles, Glue/Step Functions/MWAA para orquestación, QuickSight o Tableau para consumo y Bedrock para IA generativa. Mi proyecto de parking está ejecutado end-to-end en BigQuery Sandbox y tiene el espejo AWS listo con S3, Redshift Serverless, dbt-redshift, Terraform e IAM, validado offline. Puedo explicarte por qué cambiaría cada pieza y qué tradeoffs implicaría."

No pidas disculpas por no tener producción en AWS. Muestra criterio de traducción y honestidad.

## 2. Método para traducir cualquier proyecto: 5 preguntas por función

No empieces por el servicio AWS. Empieza por la responsabilidad:

1. **Almacenamiento:** ¿dónde vive el dato crudo, curado y servido? En GCP suele ser GCS + BigQuery; en AWS es S3 (raw) + Redshift (curado/marts) + Athena/Spectrum (exploración sobre S3).
2. **Cómputo y transformación:** ¿Python en tu máquina, jobs SQL, Spark, streaming? En AWS: Lambda/Fargate/Glue/Redshift SQL/Managed Flink/Kinesis.
3. **Orquestación y disparo:** ¿qué lo corre cada día y qué reintenta? En GCP: Cloud Scheduler + Workflows/Composer; en AWS: EventBridge Scheduler + Step Functions/MWAA.
4. **Identidad, seguridad y auditoría:** ¿quién lee qué y con qué credenciales? Cuentas de servicio y ADC se convierten en roles IAM asumidos (trust policy), KMS, Secrets Manager, CloudTrail.
5. **Consumo, costo y operación:** BI, formato de entrega, presupuesto, alarmas, etiquetas y teardown.

Frase útil: **"No migro herramientas, migro responsabilidades; después elijo el servicio AWS que mejor calza con costo, operación y gobierno."**

## 3. Mapa ampliado GCP → AWS

| Necesidad | GCP | AWS | Cuándo usar el equivalente y cuándo no |
|---|---|---|---|
| Data lake / archivos | Cloud Storage (GCS) | Amazon S3 | S3 siempre es la base; particiona por fecha y usa Parquet/compresión |
| Warehouse | BigQuery | Redshift Serverless (o provisionado) | Si necesitas JOINs complejos, cargas masivas y BI empresarial. Si solo consultas exploratorias sobre S3: Athena |
| Consulta serverless sobre archivos | BigQuery external tables | Athena / Redshift Spectrum | Athena es ad-hoc; Spectrum integra S3 con Redshift sin cargar |
| Catálogo de datos | BigQuery datasets / Dataplex | Glue Data Catalog + Lake Formation | Catálogo central y permisos de grano fino sobre el lago |
| Transformación SQL / ELT | dbt-bigquery | dbt-redshift | Misma lógica, distinto dialecto SQL |
| ETL gestionado | Dataflow / Dataproc | Glue (Spark serverless) / EMR | Glue para ETL estándar; EMR si necesitas control de clúster o motores específicos |
| Streaming ingest | Pub/Sub | Kinesis Data Streams / Data Firehose / MSK | Firehose si vas directo a S3/Redshift; Kinesis Streams si varios consumidores; MSK si Kafka nativo |
| Colas y eventos | Pub/Sub, Cloud Tasks | SQS, SNS, EventBridge | SQS para colas de trabajo y DLQ; SNS fan-out; EventBridge enrutamiento por eventos |
| Orquestación paso a paso | Workflows | Step Functions | Reintentos, esperas, ramas; ideal para pipelines con pocos pasos |
| Orquestación DAGs | Cloud Composer (Airflow) | MWAA | Muchos DAGs y equipo ya usa Airflow; para 1 pipeline prefiere Step Functions |
| Scheduler | Cloud Scheduler | EventBridge Scheduler | Triggers cron; también scheduled queries de Redshift |
| Cómputo serverless | Cloud Functions | Lambda | Tareas cortas, eventos, hasta 15 minutos |
| Contenedores / APIs | Cloud Run | ECS Fargate / App Runner / Lambda | Fargate si contenedor largo; App Runner para API simple; Lambda para eventos |
| Kubernetes | GKE | EKS | Solo si ya hay madurez Kubernetes; no para este MVP |
| Secretos | Secret Manager | Secrets Manager / SSM Parameter Store | Secrets Manager para rotación; SSM Parameter Store para configuración económica |
| Autenticación local | OAuth / ADC (`gcloud auth application-default login`) | Perfil AWS CLI / IAM Identity Center (SSO) / roles | Nunca access keys de root; en producción, roles temporales |
| Identidades de cómputo | Cuentas de servicio | Roles IAM (con trust policy) | Redshift asume un rol para leer S3; Lambda asume un rol de ejecución |
| Logs / métricas / alarmas | Cloud Logging / Monitoring | CloudWatch | Logs, métricas, alarmas y dashboards operativos |
| Auditoría de API | Cloud Audit Logs | CloudTrail | Quién hizo qué y cuándo, a nivel de API |
| BI | Looker Studio / Looker | QuickSight / Tableau | Tableau es la herramienta pedida en la oferta; QuickSight si el cliente quiere BI nativo AWS |
| Machine Learning | Vertex AI | SageMaker | Entrenamiento, despliegue, pipelines y monitoreo de modelos |
| LLM y RAG | Vertex AI / Gemini | Amazon Bedrock | Bedrock: modelos gestionados, Guardrails, Knowledge Bases |
| Bases relacionales | Cloud SQL / AlloyDB | RDS / Aurora | OLTP; Redshift no sirve para OLTP |
| Data warehouse ML | BigQuery ML | Redshift ML (SageMaker) | Modelos sencillos dentro del warehouse |
| Gobierno de PII | Sensitive Data Protection (DLP) | Amazon Macie | Detectar y clasificar datos sensibles en S3 |
| Presupuesto | Presupuestos y alertas de GCP | AWS Budgets + Cost Explorer | Alertas al 80%, etiquetas obligatorias y revisión semanal |

## 4. Relato GCP → AWS de tu MVP de parking

> "El MVP es un pipeline de revenue management para estacionamientos. En GCP, Python ingiere de la API Socrata, selecciona una muestra determinística con seed 42 y escribe Parquet. Ese Parquet se carga por lotes a BigQuery Sandbox en tres capas: bronze, silver y gold; dbt hace staging, agregación horaria y marts con 31 tests de calidad. Sobre gold corro un forecast probabilístico por cuantiles con backtesting temporal de 14 días, y escenarios tarifarios con elasticidad explícita. Exporto CSV y armo el dashboard en Tableau Public. La capa Gemini text-to-SQL tiene guardarraíles de solo lectura y evaluación de 20 preguntas.
>
> En AWS, la misma arquitectura sería: S3 como data lake con Parquet particionado en `raw/`, un rol IAM que Redshift Serverless asume, `COPY` desde S3 a tablas bronze, dbt-redshift para silver y gold con los mismos contratos y tests, Terraform para bucket, IAM y presupuesto, y export CSV hacia Tableau. La lógica de negocio —selección, forecast, pricing y guardarraíles— es portable; lo que cambia es el adaptador de plataforma."

## 5. Los 6 errores que debes evitar

1. Decir "Redshift es lo mismo que BigQuery": es un MPP columnar con nodos/slices, claves de distribución y sort keys; BigQuery es serverless y usa particiones y clustering.
2. Decir "S3 es un sistema de archivos": es almacenamiento de objetos; los "directorios" son prefijos y las operaciones son PUT/GET/LIST.
3. Olvidar IAM en `COPY`: Redshift no lee S3 con usuario/password, necesita un rol IAM con `s3:GetObject` y `s3:ListBucket`.
4. Decir que Athena o Redshift "cuestan lo mismo": Athena cobra por TB escaneado; Redshift Serverless por RPU-hora; S3 por GB/mes y requests.
5. Prometer que desplegaste AWS: di que está espejado y validado offline con Terraform/tests, no encendido por costos.
6. Explicar solo la herramienta sin el problema de negocio: siempre parte por la pregunta ("qué tarifa maximiza ingreso sin vaciar el estacionamiento") y termina en la decisión.

## 6. Pregunta clásica: ¿por qué no usaste AWS en el proyecto?

> "Quería demostrar el flujo completo end-to-end sin tarjeta ni costo. BigQuery Sandbox me daba un warehouse real con límites gratuitos y dbt funcionando. Para AWS dejé el espejo completo —Terraform con S3, IAM, Budgets y Redshift Serverless opt-in, `COPY` desde S3 vía Data API, dbt-redshift con los mismos modelos y tests— pero no lo encendí para no generar cargos. Si el cliente me pide desplegarlo, sé exactamente qué encender, en qué orden y cómo apagarlo."
