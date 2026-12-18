# Guía técnica-teórica — Data Analyst (Parque Arauco) con foco AWS

Guía intensiva de 3 días para una entrevista técnico-teórica de Data Analyst. Asume que dominas GCP (BigQuery, Looker Studio, Pub/Sub, dbt, Python, Tableau) y traduce ese conocimiento a AWS (S3, Redshift, IAM, Glue, QuickSight, Bedrock, etc.), usando como evidencia tu portafolio real.

## Cómo usar esta guía

1. Lee `01` y `03` el primer día: te dan el relato y el SQL que más se pregunta.
2. Estudia `02` y `04`: son el núcleo de AWS para un Data Analyst (S3, Redshift, IAM, orquestación, costos).
3. El segundo día cubre `05` (GenAI), `06` (negocio Parque Arauco) y `07` (tu portafolio traducido a AWS).
4. El tercer día practica con `08` (banco de preguntas) y `09` (simulacros y checklist).

Regla de estudio: cada sección debes poder explicarla en voz alta en 60–90 segundos con un ejemplo de tu repositorio. Si no puedes, vuelve a leerla.

## Mapa de módulos

| Archivo | Qué cubre | Prioridad |
|---|---|---|
| `01-mapa-gcp-a-aws-y-relato.md` | Cómo vender GCP en una entrevista AWS; método de traducción por función; mapa ampliado; errores a evitar | Alta |
| `02-s3-y-redshift-core.md` | S3, Glue Catalog, Athena, Lake Formation; Redshift provisionado vs Serverless, distribución, sort keys, COPY, Spectrum, seguridad, tuning | Crítica |
| `03-sql-avanzado-redshift.md` | Window functions, dedup, SCD, cohortes, gaps & islands, YoY; equivalencias BigQuery↔Redshift; optimización | Crítica |
| `04-ingesta-orquestacion-seguridad-costos.md` | Glue, Step Functions, EventBridge, MWAA, Lambda, DMS, Kinesis; IAM, KMS, Secretos, observabilidad; costos y presupuesto | Crítica |
| `05-ia-generativa-en-aws.md` | Bedrock, Guardrails, Knowledge Bases, Amazon Q, QuickSight Q; text-to-SQL seguro; comparación con Gemini | Alta |
| `06-parque-arauco-retail-parking.md` | KPIs de retail y parking, modelo dimensional, calidad, dashboards, requerimientos, agile y Jira/Confluence | Alta |
| `07-portafolio-traducido-a-aws.md` | Traducción end-to-end de tus proyectos de GitHub a AWS por arquetipo y cómo explicarlos | Alta |
| `08-banco-preguntas-respuestas.md` | ~55 preguntas de entrevista con respuesta modelo corta | Crítica |
| `09-simulacros-y-checklist.md` | 3 ejercicios de pizarra, simulacro de 30 minutos, frases de cierre y checklist final | Alta |

## Plan de 3 días (2–3 h por día)

### Día 1 — Fundaciones y SQL

- 0:00–0:20: `01` completo. Memoriza el método de traducción en 5 pasos y 15 pares GCP→AWS.
- 0:20–1:20: `02` (S3 + Redshift). Dibuja la arquitectura S3→COPY→bronze→dbt→gold→Tableau de memoria.
- 1:20–1:30: pausa.
- 1:30–2:30: `03`. Escribe a mano 6 consultas: dedup con `ROW_NUMBER`, `LAG` mensual, acumulado, top-N por grupo, percentiles, gaps & islands.
- 2:30–2:50: `08` preguntas de AWS/SQL (en voz alta).

### Día 2 — Servicios, GenAI y negocio

- 0:00–1:00: `04`. Enfócate en IAM (rol asumido por Redshift, política de confianza), orquestación (cuándo Glue vs Step Functions vs MWAA) y costos.
- 1:00–1:30: `05`. Bedrock, guardrails, evaluación de text-to-SQL; compara con tu capa Gemini.
- 1:30–2:15: `06`. Aprende 10 KPIs de retail/parking y el modelo dimensional que propondrías.
- 2:15–2:40: `07` (primera parte: Parking, batch y streaming). Explica cada uno en 2 minutos.

### Día 3 — Portafolio, práctica y simulacro

- 0:00–0:50: `07` (segunda parte: agentes/RAG, orquestación, ML, sincronización). Elige 4 proyectos y ensáyalos en voz alta.
- 0:50–1:40: `08` completo. Marca las preguntas donde dudes y repásalas.
- 1:40–2:10: `09`. Haz el simulacro de 30 minutos cronometrado y el ejercicio de pizarra "plataforma de datos de un mall".
- 2:10–2:30: repaso de preguntas para el entrevistador y checklist final.

## Los 15 servicios que debes dominar

| Servicio | En una frase | En tu proyecto |
|---|---|---|
| Amazon S3 | Data lake de objetos; guarda raw en Parquet particionado | `s3://bucket/parking-mvp/raw/...` |
| AWS Glue Data Catalog | Catálogo de tablas y esquemas sobre S3 | Alternativa gestionada al catálogo de BigQuery |
| AWS Glue | ETL serverless con Spark y crawlers | Reemplaza transformaciones Python pesadas o Dataflow batch |
| Amazon Redshift | Data warehouse columnar MPP (provisionado o Serverless) | Equivalente a BigQuery |
| Redshift Spectrum | Consulta directa sobre S3 desde Redshift | Explorar raw sin cargarlo |
| Amazon Athena | SQL serverless sobre S3 (Presto/Trino) | Consultas ad-hoc o análisis exploratorio |
| AWS IAM | Identidades, roles y permisos | Rol que Redshift asume para leer S3 |
| AWS KMS | Cifrado gestionado de datos y secretos | Cifrado de S3, Redshift, Secrets Manager |
| AWS Secrets Manager / SSM | Guardar credenciales y rotarlas | Alternativa a `.env` / Secret Manager |
| AWS Glue / Step Functions / MWAA / EventBridge | Orquestación de pipelines | Equivalente a Composer / Workflows / Cloud Scheduler |
| Amazon Kinesis / SQS / SNS / EventBridge | Streaming, colas y eventos | Equivalente a Pub/Sub y DLQ |
| AWS Lambda / ECS Fargate | Cómputo serverless / contenedores | Equivalente a Cloud Functions / Cloud Run |
| Amazon QuickSight | BI serverless en AWS | Alternativa a Looker Studio / complemento a Tableau |
| Amazon CloudWatch / CloudTrail | Logs, métricas, alarmas y auditoría de API | Equivalente a Cloud Logging / Monitoring + audit logs |
| Amazon Bedrock | Acceso gestionado a LLMs, RAG y guardrails | Alternativa AWS a Gemini / Vertex AI |

## Regla de honestidad

En todo momento di la verdad: "La versión GCP está ejecutada y validada; la versión AWS está espejada a nivel de código, dbt, Terraform y tests offline, pero no la desplegué para no generar costos. Así la desplegaría y así la explicaría". Nunca afirmes haber creado recursos AWS que no creaste. Los entrevistadores valoran más un tradeoff defendible que un despliegue inventado.
