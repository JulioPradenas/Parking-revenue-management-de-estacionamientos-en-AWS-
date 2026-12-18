# Módulo 04 — Ingesta, orquestación, seguridad y costos en AWS

## 1. Ingesta y orquestación

### Criterios para elegir la herramienta

| Situación | Servicio recomendado | Por qué |
|---|---|---|
| Descargar una API y escribir Parquet (como Socrata) | Python en Lambda/Fargate o Glue Python Shell | Tarea corta y simple; Lambda si dura < 15 min, Fargate si necesita más memoria/tiempo o dependencias |
| ETL batch con Spark | AWS Glue Jobs | Serverless, se integra con Glue Catalog y S3; cobra por DPU-hora |
| Mover bases de datos a AWS con cambios incrementales | AWS DMS | CDC desde Oracle/SQL Server/MySQL/Postgres hacia S3/Redshift |
| Ingesta de eventos en tiempo real | Kinesis Data Streams / Data Firehose | Streams si necesitas múltiples consumidores o retención; Firehose si solo entregas a S3/Redshift/OpenSearch |
| Cola de trabajo con reintentos y DLQ | Amazon SQS (+ DLQ) | Desacopla productor y consumidor; reintentos configurables |
| Fan-out de notificaciones | Amazon SNS | Un evento publicado a varios suscriptores (SQS, Lambda, email) |
| Enrutamiento de eventos por reglas | Amazon EventBridge | Bus de eventos, filtros y transformación; integración con SaaS |
| Pipeline con varios pasos y ramas | AWS Step Functions | Orquestación con estado, reintentos y errores visibles; ideal S3→COPY→dbt→export |
| DAGs complejos de Airflow | Amazon MWAA | Si el equipo ya usa Airflow; más costo y operación que Step Functions |
| Cron simple | EventBridge Scheduler | Dispara Lambda/Step Functions/Redshift Data API con expresión cron y zona horaria |
| Queries programadas en Redshift | Redshift Scheduled Queries | Ejecuta SQL periódicamente sin orquestador externo (bueno para refresh de agregados) |

### Patrón end-to-end para Parque Arauco / parking en AWS

```text
Fuentes (API/ERP/POS/parquímetros) 
  -> Python (Fargate/Lambda) o DMS/AppFlow
  -> S3 raw/ (Parquet particionado por fecha, cifrado SSE-KMS)
  -> Glue Catalog (metadatos)
  -> Redshift Serverless bronze (COPY con IAM role)
  -> dbt-redshift silver/gold (con tests)
  -> Redshift Data API / UNLOAD -> S3 curated -> Tableau/QuickSight
  -> EventBridge + Step Functions (o MWAA si hay muchos DAGs)
  -> CloudWatch (logs/alarmas) + CloudTrail (auditoría) + Budgets
```

### Step Functions vs MWAA vs Airflow en tu portafolio

- Tu repo **parking** usa una CLI local con pasos encadenados (`ingest`, `load-bigquery`/`load-redshift`, `dbt build`, `analytics`, `export-tableau`). En AWS, el equivalente natural es **Step Functions**: un estado por paso, reintentos con backoff, captura de errores y notificación vía SNS si falla.
- Proyectos como **price-intelligence-canasta** o **radar-normativo-cmf** usan **Dagster**. Si la organización no exige Dagster, en AWS se puede llevar a **MWAA** (Airflow gestionado) o a **Step Functions** si los DAGs son pocos; si se quiere mantener Dagster, correrlo en **ECS Fargate** o **EKS**. La entrevista se responde por criterios: número de pipelines, madurez del equipo, necesidad de reintentos por paso y costo de operación.
- **EventBridge Scheduler** reemplaza a Cloud Scheduler / cron local para disparar el pipeline semanal (por ejemplo lunes 07:00 America/Santiago; usar expresión cron con zona horaria o convertir a UTC).

### Streaming (para `torre-control-contact-center`)

Tu proyecto GCP usa Pub/Sub → Apache Beam → BigQuery con ventaneo y DLQ. Equivalentes AWS:
- **Kinesis Data Streams**: productores (agentes, telefonía, canales digitales) escriben en shards; consumidores leen con KCL/Lambda/KDA. Retención configurable de 24 h hasta 365 días. Capacidad por shard (escritura/lectura); particiona por `contact_id` o `agent_id` para evitar hot shards.
- **Amazon Data Firehose**: entrega directo a S3/Redshift/OpenSearch con buffer por tiempo/tamaño y transformación Lambda opcional; tiene delivery a S3 raw y luego COPY o Firehose a Redshift. Es la opción más simple si no necesitas múltiples consumidores.
- **Managed Service for Apache Flink** (antes Kinesis Data Analytics): ventaneo y lógica stateful en streaming (equivalente a Beam/Dataflow).
- **SQS + DLQ**: para desacoplar consumidores y guardar eventos corruptos; en tu proyecto el DLQ de Pub/Sub se traduce en una cola SQS DLQ con alarma de mensajes visibles y reprocesamiento desde S3 raw.
- **Amazon MSK**: si la empresa ya usa Kafka.

### Calidad de datos y contratos

- Tests **dbt** (not_null, unique, relationships, accepted_values) se mantienen iguales en dbt-redshift.
- **Great Expectations** (tu proyecto `ecommerce-analytics-pipeline`) corre en Lambda/Fargate/Glue o en un contenedor ECS; los resultados se guardan en S3/CloudWatch y pueden frenar el pipeline con un exit code como ya haces.
- **Glue Data Quality** (DQDL) permite reglas declarativas sobre tablas de Glue Catalog y puede detener Step Functions.
- En **S3** se puede validar tamaño/conteo de filas antes del COPY; en **Redshift** revisar `STL_LOAD_ERRORS` y conteos staging vs fuente.
- **Data contracts**: documentar esquema esperado y versionarlo (Avro/JSON Schema o contratos dbt); cambios de esquema entran por un proceso controlado.
- **Observabilidad**: CloudWatch Logs con logs estructurados JSON, métricas custom (filas cargadas, duración, errores) y alarmas; CloudTrail para auditoría de accesos; SNS para alertas.

## 2. Seguridad, identidad y gobierno

### IAM: el tema que más se pregunta

- **Principales**: usuario (persona o aplicación con credenciales de larga vida), grupo (colección de usuarios), **rol** (identidad asumible con credenciales temporales vía STS). En AWS moderno: personas vía IAM Identity Center/SSO y aplicaciones/servicios vía roles. Usuario root solo para tareas contables excepcionales, con MFA y sin access keys.
- **Políticas**: documento JSON con `Effect`, `Action`, `Resource`, `Condition`. **Identity-based** va en usuario/rol/grupo; **resource-based** va en el recurso (por ejemplo bucket policy o política de rol para cross-account). **Trust policy** de un rol define quién puede asumirlo (por ejemplo `redshift.amazonaws.com`).
- **Mínimo privilegio**: permisos específicos y recursos acotados. El rol `parking-mvp-redshift-s3-read` de tu Terraform solo tiene `s3:GetObject` y `s3:ListBucket` sobre el bucket y el prefijo del proyecto; no tiene `s3:*`.
- **Credenciales temporales**: STS `AssumeRole` devuelve access key + secret + session token con expiración. Lambda, Glue, ECS, EC2 y Redshift asumen roles de servicio sin guardar keys.
- **MFA**: obligatorio para usuarios humanos con consola; `aws sts get-session-token` o Identity Center para sesiones temporales.
- **Permisos avanzados**: **Permission boundaries** limitan el máximo de permisos de un rol; **SCPs** (Service Control Policies) en AWS Organizations restringen qué se puede hacer en cuentas; **Access Analyzer** detecta recursos compartidos externamente; **IAM Access Analyzer policy generation** sugiere políticas desde CloudTrail.
- **Separación de cuentas**: en empresas grandes,dev/test/prod y data lake/BI suelen estar en cuentas separadas de AWS Organizations, con roles cross-account para acceso. Mencionarlo denota madurez.
- **Errores comunes**: usar access keys de root, poner `"Resource": "*"` con `s3:*`, guardar claves en `.env` versionado, usar el mismo usuario admin para todo, no rotar secretos.

### Cifrado y secretos

- **KMS**: claves gestionadas para cifrar S3, Redshift, EBS, Secrets Manager. Separa claves por ambiente/dominio; las key policies controlan quién puede usar/administrar la clave. SSE-KMS en S3 da auditoría de uso de la clave en CloudTrail y permite cifrado por tenant.
- **Secrets Manager**: guarda credenciales de Redshift, APIs de terceros y tokens; soporta rotación automática (por ejemplo con Lambda) y acceso por IAM. **SSM Parameter Store** es más barato para configuración no rotativa (SecureString también cifra).
- **Nunca** secretos en código, notebooks, imágenes Docker o repositorios Git. En local, variables de entorno o AWS CLI profile; en producción, roles y Secrets Manager.

### Gobierno de datos

- **Glue Data Catalog + Lake Formation** para catálogo y permisos de grano fino (columnas/filas); **LF-TBAC** (tag-based access control) escala permisos por etiquetas.
- **Amazon Macie** descubre PII en S3 (patrones de tarjetas, RUT, emails) y genera hallazgos; útil para datos de abonados o patentes.
- **CloudTrail** registra llamadas API (quién accedió a qué bucket/cuándo); **AWS Config** evalúa cumplimiento de configuraciones; **GuardDuty** detecta comportamiento anómalo; **Security Hub** centraliza hallazgos.
- **Etiquetas (tags)** obligatorias: `Project`, `Environment`, `Owner`, `CostCenter`; habilitar **cost allocation tags** para separar costos.
- **Row-Level Security en Redshift** para que cada centro comercial o concesionario vea solo sus datos; **Dynamic Data Masking** para patentes/RUT según rol; **column-level grants**.
- **Data sharing**: Redshift data sharing entre clústeres/cuentas sin copiar datos (útil si Parque Arauco tiene varias unidades de negocio); **Lake Formation** para compartir tablas del lago entre cuentas.

### Observabilidad y auditoría

| Necesidad | Servicio |
|---|---|
| Logs de aplicación y pipelines | CloudWatch Logs (grupos, retención, métricas de filtro) |
| Métricas y alarmas | CloudWatch Metrics/Alarms (duración, errores, filas, costo) |
| Dashboard operativo | CloudWatch Dashboards |
| Auditoría de API y accesos | CloudTrail (organización trail a S3) |
| Consultas y planes de Redshift | Redshift Query Editor v2, `SYS_QUERY_HISTORY`, `SVL_QUERY_SUMMARY` |
| Costos | Cost Explorer, AWS Budgets, Cost and Usage Report (CUR) en S3 + Athena |
| Salud de la cuenta | AWS Trusted Advisor, Well-Architected Tool |

## 3. Costos en AWS y cómo controlarlos

### Modelos de pago que debes conocer

- **S3**: por GB almacenado/mes + requests + transferencia de salida. Lifecycle e Intelligent-Tiering reducen almacenamiento; Parquet reduce requests/bytes.
- **Redshift Serverless**: por RPU-hora mientras hay cómputo activo; se pausa por inactividad. `base_capacity = 8` es el mínimo; con tarifas de referencia de tu guía ronda US$2,88/hora activa (verifica la tarifa y región vigentes). Límite de costo: `max capacity` y **usage limits** por workgroup; alertas en Budgets.
- **Redshift provisionado**: por node-hour (se cobra aunque no haya queries); **Reserved Instances** para descuento con compromiso; **Concurrency Scaling** y **Spectrum** tienen costos adicionales.
- **Athena**: por TB escaneado (no por tiempo); particionar, comprimir y seleccionar columnas.
- **Glue**: por DPU-hora de jobs y por crawlers; jobs cortos y bien dimensionados.
- **Lambda**: por invocaciones y GB-segundo; gratis en niveles bajos.
- **Kinesis Firehose**: por GB procesado; Streams por shard-hora.
- **Transferencia de datos**: salida a internet se cobra; entre AZ puede haber costo; entre S3 y Redshift en la misma región suele no cobrarse.
- **CloudWatch**: logs/metrics pueden costar si son voluminosos; define retención y niveles de log.

### Estrategia de control de costos (respuesta modelo)

> "Primero etiqueto todo por proyecto y ambiente para ver el gasto en Cost Explorer. Luego pongo un AWS Budget mensual con alerta al 80% y al 100%, y límites de capacidad en Redshift Serverless. Para desarrollo uso cuentas o workgroups separados con presupuesto bajo y apago lo que no se usa. En S3 aplico lifecycle y guardo en Parquet; en Redshift cargo por lotes y materializo solo lo necesario; en Athena particiono y no hago `SELECT *`. Y tengo un teardown documentado: en el proyecto de parking el Terraform crea por defecto solo S3, IAM y Budget; Redshift Serverless es opt-in con `create_redshift=true` y al terminar corro `scripts/teardown.sh` para borrar workgroup y namespace, no solo pausarlos."

### Diferencia de costos BigQuery vs Redshift (para la pregunta)

- **BigQuery**: on-demand por bytes escaneados (con 1 TiB gratis en Sandbox y 10 GiB de almacenamiento), o capacidad reservada (slots/editions). Almacenamiento separado; particiones/clustering reducen bytes.
- **Redshift**: pagas por capacidad de cómputo mientras está activa (Serverless por RPU-hora o provisionado por nodo-hora) más almacenamiento. Optimizas con DISTKEY/SORTKEY, `VACUUM`, `ANALYZE` y buena concurrencia.
- **Frase**: "Si el patrón es exploración esporádica e impredecible, BigQuery o Athena pueden ser más baratos; si hay cargas y consultas concurrentes estables con un equipo que administra el clúster, Redshift es muy competitivo. La decisión también depende de IAM, red, gobierno y ecosistema ya existente."

## 4. Preguntas frecuentes de este módulo

**¿Cómo darías acceso a un analista solo a ciertas tablas?**
"Con un rol de Redshift (o grupo) con `GRANT SELECT` sobre los schemas/tablas gold y acceso vía Identity Center/SSO; si hay filas por centro o región, RLS; para el data lake, Lake Formation con permisos por tabla/columna. Nada de compartir el usuario admin."

**¿Cómo proteges credenciales de Redshift?**
"Redshift en subred privada, cifrado KMS, sin acceso público; credenciales en Secrets Manager con rotación; donde se pueda, IAM database authentication o Data API para no manejar passwords; auditoría con CloudTrail y audit logs."

**¿Lambda o Fargate?**
"Lambda para tareas orientadas a eventos de hasta 15 minutos, con poca dependencia y memoria moderada. Fargate para contenedores con procesos más largos, librerías pesadas como GDAL/LightGBM o cuando ya empaqueté la app en Docker; App Runner es una alternativa gestionada para APIs HTTP."

**¿Cómo manejas reintentos y datos duplicados?**
"Idempotencia por clave de negocio: staging + MERGE, deduplicación con ROW_NUMBER, e idempotency keys en eventos. En orquestación configuro reintentos con backoff en Step Functions y una DLQ para eventos irrecuperables."

**¿Qué es DLQ?**
"Dead Letter Queue: un destino alternativo para mensajes que fallaron tras varios intentos, para poder investigarlos sin bloquear la cola principal y reprocesarlos. En tu proyecto `retail-order-sync-hub` usas DLQ de Pub/Sub; en AWS sería SQS + DLQ con alarma de profundidad y reproceso."

**¿Cómo monitoreas la calidad de un pipeline?**
"Tests dbt y Great Expectations antes de publicar gold, validaciones de conteos y frescura al final del pipeline, alarmas en CloudWatch y notificación SNS si falla; dashboards de operación con estado del pipeline y log estructurado."
