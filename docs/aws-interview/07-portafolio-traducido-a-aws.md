# Módulo 07 — Tu portafolio explicado y traducido end-to-end a AWS

Este módulo toma tus proyectos reales y los traduce a una arquitectura AWS defendible. Para cada uno responde: qué problema resuelve, qué hay en GCP, cómo sería en AWS, por qué esos servicios y qué decir en 60–90 segundos.

## 0. Cómo hablar de tus proyectos cuando te pregunten "¿lo desplegaste en AWS?"

> "Estos proyectos los construí y validé end-to-end en GCP porque tenía acceso sin tarjeta y podía demostrar el pipeline completo. Para mantenerlos portables separé la lógica de negocio (Python, SQL, dbt, contratos, tests, guardarraíles) de los adaptadores de plataforma. Así es como correría cada uno en AWS, qué servicios usaría y qué tradeoffs tendría. El que está más cerca de AWS es parking, que ya tiene el espejo de Terraform, dbt-redshift y COPY."

Nunca inventes métricas ni despliegues. Tus READMEs tienen números reales que puedes citar (tests PASS, filas, MAE, recall, ahorro, etc.).

## 1. Proyecto principal: MVP de revenue management de parking (repo local `parking`)

### Qué resuelve

Entender ocupación e ingresos por zona/hora en estacionamientos públicos, pronosticar ocupación con incertidumbre y evaluar escenarios de tarifa bajo restricciones regulatorias chilenas (Ley 20.967). Datos públicos de Seattle y San Francisco como proxy; no son datos de Parque Arauco.

### Arquitectura GCP real

- Ingesta Python desde API Socrata → selección determinística (seed 42) → Parquet local → BigQuery Sandbox (`bronze_parking` → `silver_parking` → `gold_parking`).
- dbt-bigquery: staging, intermediate y marts con 31 tests PASS.
- Forecast cuantílico (p10/p50/p90) con backtest temporal de 14 días: MAE 0.136, cobertura 0.732.
- Pricing: 6.004 escenarios (4 multiplicadores × 1.501 zona-hora), elasticidad supuesta 0.5; recomendaciones por máxima utilidad esperada.
- Visualización: export CSV → Tableau Public; demo Gemini text-to-SQL en Streamlit con guardarraíles.
- Números: ~180.002 filas Seattle, 11.389 sesiones SF, ~19,6 MB en BigQuery.

### Arquitectura AWS equivalente (end-to-end)

1. **Ingesta**: Python en tu Mac/Lambda/Fargate descarga Socrata, selecciona muestra y escribe Parquet particionado en `s3://bucket/parking-mvp/raw/seattle/...` y `.../raw/sf/...`.
2. **Almacenamiento**: S3 privado, cifrado SSE-S3/KMS, Block Public Access; lifecycle para expirar raw si crece.
3. **Carga**: rol IAM `parking-mvp-redshift-s3-read` con `s3:GetObject` y `s3:ListBucket`; Redshift Serverless (`base_capacity=8`) asume el rol; `TRUNCATE` + `COPY ... FORMAT AS PARQUET` a `bronze_parking.*_raw` vía Redshift Data API (ya implementado en `aws_load.py`).
4. **Transformación**: dbt-redshift (`dbt/parking_redshift`) con los mismos modelos, contratos y tests que BigQuery; dialecto Redshift; materializaciones tipo tabla/vista.
5. **Analítica**: forecast y pricing en Python (no dependen del warehouse); cargan resultados a gold y exportan CSV/Parquet.
6. **Consumo**: CSV a Tableau Public/Desktop o QuickSight con SPICE sobre gold.
7. **IA**: Gemini text-to-SQL con guardarraíles (o Bedrock + Guardrails en AWS), solo `SELECT`/`WITH`, `LIMIT 1000`, sin DML/DDL/comentarios/múltiples sentencias.
8. **Operación y costos**: Terraform crea S3, IAM, Budgets (US$5, alerta 80%); Redshift Serverless es opt-in (`create_redshift=true`); `scripts/teardown.sh` borra workgroup y namespace; CloudWatch Logs y alarmas; EventBridge/Step Functions para programarlo si despierta.

### Cómo explicarlo (60 segundos)

> "Es un MVP de revenue management de parking con datos públicos. La pregunta de negocio es qué tarifa por zona, día y hora maximiza ingreso sin vaciar el estacionamiento. En GCP corre completo en BigQuery Sandbox con capas bronze/silver/gold, dbt con 31 tests, forecast de cuantiles con backtest temporal y escenarios de tarifa con elasticidad explícita, más Tableau y una capa Gemini con guardarraíles. En AWS sería S3 para Parquet, IAM role + COPY a Redshift Serverless, dbt-redshift con los mismos modelos y tests, export a Tableau y presupuesto con teardown. Lo dejé espejado en Terraform y validado offline; no encendí Redshift para no generar cargos."

### Preguntas que pueden hacerte de este proyecto

- **¿Por qué BigQuery Sandbox?** Para ejecutar end-to-end sin tarjeta ni costo, con dbt real y límites gratuitos. AWS quedó espejado.
- **¿Por qué cuantiles?** El pricing necesita rango de riesgo, no solo un punto; p10–p90 es intervalo de incertidumbre (~80%), evaluado con backtest temporal sin shuffle para evitar fuga.
- **¿La elasticidad es causal?** No; los datos públicos no tienen variación histórica de tarifas suficiente para identificar causalidad, así que reporto escenarios y sensibilidad.
- **¿Limitaciones?** Datos proxy (Seattle/SF), USD, elasticidad supuesta, sin piso de ocupación aún, capacidad física/abonados no modelados, Gemini con cuota gratuita y fallas 429/503.
- **¿Cómo lo aplicarías en Parque Arauco?** Cambiaría fuentes por sesiones reales de parquímetros/barreras, ventas del mall, calendario y eventos; añadiría capacidad, abonados, tarifas históricas y validaciones de calidad; mediría conversión parking→compra y haría piloto de tarifas con ocupación objetivo.

## 2. Arquetipo batch / ELT dimensional: `csa-obra-bq`, `kora-logistica-bq`, `meli-fulfillment-bq`, `ecommerce-analytics-pipeline`, `staff-sizing-portfolio`, `latam-uniforms-portfolio`

### Patrón común en GCP

CSV/API → Python → BigQuery bronze/silver/gold (o staging/dim/fact) → Looker Studio. Algunos usan dbt, tests de calidad, cuarentena de filas, particiones/clustering, seeds fijos, datos sintéticos. `ecommerce-analytics-pipeline` suma GA4 Data API, Great Expectations (17 checks) y funnel de conversión; `staff-sizing` y `latam-uniforms` tienen forecasting/recomendación y star schema.

### Traducción a AWS end-to-end

1. **Extracción**: Python en Lambda/Fargate/Glue Python Shell o **AppFlow** si la fuente es SaaS (GA4/Salesforce), depositando CSV/Parquet en `s3://bucket/<proyecto>/bronze/dt=YYYY-MM-DD/`.
2. **Catálogo**: Glue Crawler o definición de tablas en Glue Data Catalog; particiones por fecha.
3. **Calidad**: Great Expectations en Fargate/Lambda/Glue o Glue Data Quality; los checks frenan el pipeline (exit code/estado Step Functions).
4. **Carga**: Redshift Serverless bronze con `COPY` desde S3 usando IAM role (o Glue Job + `INSERT`/MERGE). Para exploración barata: Athena sobre S3 bronze.
5. **Transformación**: dbt-redshift (staging → intermediate → marts) con tests; o Glue Jobs Spark si la transformación es intensiva en Python/ML.
6. **Gold**: tablas/vistas en Redshift; si el volumen es pequeño, también se puede publicar gold en S3 Parquet y consultar con Athena.
7. **Consumo**: QuickSight/Tableau; tu Looker Studio se traduce a QuickSight (SPICE, calculated fields, RLS) o se mantiene Tableau.
8. **Orquestación**: Step Functions (pocos pasos: extract → validate → load → dbt → publish) o MWAA (muchos DAGs); EventBridge Scheduler para cron diario/semanal.
9. **Observabilidad y gobierno**: CloudWatch Logs/metrics, alarmas; tags por proyecto; Lake Formation si hay autoservicio.

### Cómo explicarlo

> "Son labs de analítica end-to-end con datos sintéticos o públicos: capas bronze/silver/gold, modelo dimensional, tests de calidad y dashboard. En AWS serían S3 + Glue Catalog + Redshift Serverless con COPY y dbt-redshift, con Step Functions o MWAA para orquestar, Athena para explorar el lago y QuickSight o Tableau para consumo. Lo importante es que los contratos, tests y definiciones de KPI son los mismos; cambia el adaptador de almacenamiento y SQL."

### Detalles específicos que valen mencionar

- **`ecommerce-analytics-pipeline`**: hallazgo "mobile 58% del tráfico pero convierte 3,2× menos; mayor fuga en Carrito→Checkout"; en AWS, GA4 Data API → Lambda/Fargate → S3 raw → Redshift/Athena; Great Expectations en Fargate; funnel en dbt; QuickSight con funnel y drill por dispositivo. Es un ejemplo excelente de **traducir hallazgo técnico en recomendación de negocio**.
- **`csa-obra-bq` / `kora-logistica-bq` / `meli-fulfillment-bq`**: cuidado con promediar porcentajes; usan SUM/SUM; cuarentena de filas; en AWS los tests dbt se mantienen, y la cuarentena se implementa como schema/tabla `quarantine` en Redshift o prefijo en S3.
- **`staff-sizing-portfolio`**: forecast 2027 y gaps de dotación; su agente BigQuery (`agent-conversacional-`) usa tool use sobre BigQuery; en AWS sería Bedrock Agents + Lambda + Redshift Data API con rol de solo lectura.

## 3. Arquetipo streaming: `torre-control-contact-center`

### En GCP

Generador de eventos omnicanal → Pub/Sub → Apache Beam (ventaneo, DLQ) → BigQuery → 7 vistas de KPIs (SLA, AHT, FCR, abandono, CSAT, CPO) → Looker Studio para torre de control en tiempo casi real.

### En AWS

```text
Generador / fuentes omnicanal
  -> Kinesis Data Streams (o Amazon Data Firehose)
  -> Managed Service for Apache Flink (ventaneo, estado, DLQ a SQS/S3)
  -> S3 raw (Firehose delivery) / Redshift streaming o micro-batch
  -> Redshift Serverless: bronze -> vistas/dbt silver/gold (KPIs)
  -> QuickSight / Tableau (refresh cada minuto o direct query)
  -> CloudWatch alarms + SNS para desviaciones de SLA
```

- **Kinesis Data Streams** si hay múltiples consumidores o retención (hasta 365 días); particiona por `contact_id` para orden y evitar hot shards.
- **Firehose** si solo quieres aterrizar a S3/Redshift con buffer de 60 s/5 MB (configurable) y transformación Lambda opcional; es la ruta más simple para un MVP.
- **SQS DLQ** reemplaza la cola de mensajes corruptos; alarma de profundidad y reproceso desde S3 raw.
- **QuickSight** SPICE refresh programado o direct query; para una "torre de control" con refresh cercano a real, direct query sobre agregados o micro-batch a gold.
- **Costo**: Kinesis por shard-hora; Flink por KPU-hora; en un lab se usan emuladores locales como hiciste; en producción dimensionar shards según throughput.

### Cómo explicarlo

> "Es un pipeline de streaming para KPIs de contact center: eventos → Pub/Sub → Beam → BigQuery → dashboard. En AWS lo llevaría a Kinesis Data Streams o Firehose, con Managed Apache Flink para ventaneo y una DLQ en SQS; el aterrizaje sería S3/Redshift y el consumo con QuickSight. Los KPIs y el manejo de NULL y ventanas son idénticos; cambia el transporte y el motor de streaming."

## 4. Arquetipo orquestación + forecasting: `price-intelligence-canasta` y `meli-shipping-forecast`

### En GCP / local

- **price-intelligence-canasta**: Dagster programa `weekly_refresh` (fuentes ODEPA/INE/mindicador) → DuckDB bronze → dbt silver/gold → LightGBM global 8 semanas + MLflow → ECM/NARDL → conformal + FDR para alertas → API FastAPI en Render + dashboard; gold chico se publica a BigQuery Sandbox; resumen semanal opcional con Gemini. 1.614 series, 322 tests, MASE 1,647 vs 1,690 AutoARIMA; costo cero.
- **meli-shipping-forecast**: LightGBM + conformal prediction, evaluación cost-sensitive, 311 tests, FastAPI, Streamlit, Docker, MLflow; corre local/Docker.

### En AWS

```text
EventBridge Scheduler (semanal) 
  -> Step Functions / MWAA (Dagster en Fargate si se conserva)
  -> Extracción (Lambda/Fargate) -> S3 bronze (Parquet particionado)
  -> Glue Catalog / Athena
  -> Redshift Serverless para silver/gold con dbt-redshift (o DuckDB local para demo)
  -> Entrenamiento/scoring: SageMaker Processing/Training o Fargate con imagen Docker
  -> Model artifacts y métricas en S3; MLflow en EC2/Fargate o SageMaker Experiments
  -> Forecasts a Redshift gold y S3 para API
  -> API en API Gateway + Lambda o ECS Fargate/App Runner
  -> Dashboard: QuickSight / Streamlit en Fargate
  -> Alertas: SNS/EventBridge + S3/Secrets Manager
```

- **SageMaker** si necesitas entrenar/registrar/desplegar modelos gestionados y monitorear drift (Model Monitor); **Fargate** es más simple si el modelo ya está en un contenedor y solo haces batch scoring semanal.
- **Redshift ML** solo si el modelo es simple (por ejemplo regresión) y quieres scoring dentro de Redshift; para LightGBM global y conformal conviene Python en SageMaker/Fargate.
- **MLflow**: SageMaker Experiments/Model Registry o MLflow en contenedor (EC2/Fargate) con backend S3 y RDS PostgreSQL.
- **Costo**: si el volumen es pequeño y es demo, puedes dejar DuckDB local y usar Athena/S3 para gold; en producción Redshift Serverless.
- **Evaluación**: mantiene MASE/WAPE/pinball/cobertura y backtest temporal; el costo asimétrico se traduce en elección de cuantiles/threshold.

### Cómo explicarlo

> "Son proyectos de forecast con orquestación y ML: ingesta programada, capa bronze/silver/gold, dbt, LightGBM, evaluación temporal y API. En AWS reemplazaría Dagster por MWAA o Step Functions según complejidad, el warehouse por S3+Redshift, y el entrenamiento por SageMaker o Fargate; la evaluación y el código del modelo son portables. El hallazgo de negocio se mantiene: el costo de subpredecir es asimétrico y el WAPE promedio puede engañar."

## 5. Arquetipo RAG / agentes / GenAI: `radar-normativo-cmf`, `agente-comercio-whatsapp`, `agent-conversacional-`

### `radar-normativo-cmf` (GCP)

Ingesta de NCG de la CMF y LeyChile → chunks → BigQuery bronze → dbt grafo/vigencia → embeddings Gemini + `VECTOR_SEARCH` + BM25 español → fusión RRF → agente LangGraph con citas validadas; Dagster. Resultados: recall@1 sección BM25 0,77 / vector 0,85 / híbrido 1,00; 27 preguntas evaluadas.

**En AWS**: Bedrock Knowledge Bases (o OpenSearch con hybrid search y embeddings Bedrock) + OpenSearch/vector store + Bedrock Guardrails con grounding + agentes LangGraph en ECS Fargate/Lambda + Step Functions para ingestión; catálogo y metadata en Glue/Redshift; citas validadas contra la fuente; evaluación offline. El patrón de ingesta/chunking/evaluación es idéntico; cambia el proveedor de embeddings/LLM y el vector store.

### `agente-comercio-whatsapp` (GCP/producción-like)

WhatsApp Cloud API → FastAPI (webhook firmado) → enmascarar PII → router de intención → subagentes (ventas/postventa/FAQ) con function calling (VTEX-like) y RAG (pgvector) → guardrail de salida (precios respaldados) → respuesta; evaluación 30/30 rutas, 16/16 adversarial, contención 80%, costo US$0,0011/conversación.

**En AWS**: API Gateway + Lambda o ECS Fargate (FastAPI) → Bedrock Agents/Converse con tool use → RDS Postgres/Aurora con pgvector o OpenSearch para RAG → Lambda para tool calling a la API de comercio → Bedrock Guardrails + validación propia de salida → Secrets Manager para tokens de WhatsApp → CloudWatch métricas de latencia/costo → WAF para exposición pública. La lección de negocio (evaluación adversarial, costo, latencia p50/p90) se mantiene.

### `agent-conversacional-` (BigQuery text-to-SQL)

Claude API con tool use `execute_bigquery_query` y `get_schema_info` sobre marts de staff sizing.

**En AWS**: Bedrock Agents o Lambda con Bedrock `Converse` y tool use; la herramienta ejecuta SQL con **Redshift Data API** usando un rol de solo lectura sobre marts gold (o Athena con Lake Formation), devuelve filas acotadas y luego el modelo redacta el resumen con cifras. Guardarraíles: solo SELECT, allowlist de tablas, límite de filas, timeout, auditoría.

## 6. Arquetipo sincronización transaccional: `retail-order-sync-hub`

### En GCP

Odoo ERP ↔ marketplaces con outbox pattern, worker con retry/DLQ (Pub/Sub), webhooks idempotentes con HMAC, reconciliación, BigQuery bronze/silver/gold con dbt para analytics, OpenTelemetry/Grafana y MCP server con IAM por scope y audit log.

### En AWS

- **Outbox**: DynamoDB/Aurora PostgreSQL como almacén transaccional (o mantener Odoo on-prem); worker en ECS Fargate o Lambda.
- **Cola**: SQS con DLQ para fallos; **EventBridge** para eventos de pedidos y enrutamiento; SNS para fan-out a consumidores; idempotencia por `idempotency_key` y HMAC verificado en Lambda/API Gateway.
- **Webhooks**: API Gateway + Lambda o Fargate con validación HMAC, deduplicación en DynamoDB (TTL) y escritura a S3 bronze.
- **Analytics**: Firehose/Kinesis → S3 → Glue/Redshift Serverless → dbt-redshift silver/gold; Athena para explorar.
- **Observabilidad**: CloudWatch + AWS X-Ray (equivalente a OpenTelemetry/Grafana); alarmas por DLQ y latencia; CloudTrail.
- **Agente MCP con permisos**: cada tool define su scope; se ejecuta con roles IAM distintos (mínimo privilegio) y se registra auditoría en CloudTrail/CloudWatch; Bedrock Agents o Lambda expuesta con auth.

### Cómo explicarlo

> "Es un sistema de consistencia eventual entre ERP y marketplaces: outbox, reintentos con DLQ, webhooks idempotentes y analytics en capas. En AWS lo mapeo a SQS+DLQ, EventBridge, API Gateway/Lambda, DynamoDB para deduplicación, Firehose+S3+Redshift para analytics y CloudWatch/X-Ray para observabilidad. Lo que demuestra es diseño de confiabilidad, no solo dashboards."

## 7. Otros proyectos para mencionar si preguntan por variedad

- **`olist-causal-elasticity`**: elasticidad precio causal con OLS, FE, IV, DoubleML; en AWS cómputo en SageMaker Processing/Fargate o EMR; los resultados y decisiones de pricing en Redshift/BI. Refuerza rigor causal vs correlación (crítico si te preguntan por elasticidad).
- **`it-ops-intelligence-platform`** y **`anomaly-detection-llm`**: anomalías (Isolation Forest, Autoencoder), escalación (LightGBM+SHAP), narrativas LLM, FastAPI/Streamlit; en AWS SageMaker/Fargate + Bedrock + CloudWatch; monitoreo de drift con SageMaker Model Monitor/Evidently.
- **`relaves-exposicion-chile`**: Databricks Free Edition, Lakeflow, Delta, Monte Carlo, Databricks Apps; en AWS el equivalente es Databricks on AWS (EKS gestionado por Databricks) o EMR + Glue + SageMaker + Lambda/Fargate para la API; si prefieres nativo, S3 + Glue/EMR + Athena + QuickSight.
- **`powerbi-mantenimiento-ot`**: Power BI Service leyendo CSV; en AWS Power BI puede conectarse a Redshift/Athena o publicarse en Power BI Service; el modelado DAX es independiente de la nube.
- **`proyecto-delivery-comida` / `Analisis-B2B-couriers` / `Data-PIPELINE`**: experiencia previa con pandas/notebooks; úsalos para mostrar base analítica y evolución, no como arquitectura cloud.

## 8. Tabla resumen de traducción por arquetipo

| Arquetipo | GCP / actual | AWS equivalente | Pieza que se mantiene |
|---|---|---|---|
| Batch ELT dimensional | BigQuery + dbt + Looker Studio | S3 + Glue Catalog + Redshift Serverless + dbt-redshift + QuickSight/Tableau | SQL lógico, contratos, tests, definiciones KPI |
| Streaming | Pub/Sub + Beam + BigQuery | Kinesis/Firehose + Managed Flink + S3/Redshift + SQS DLQ | KPIs, ventanas, semántica de DLQ |
| Orquestación + ML | Dagster + DuckDB + LightGBM + MLflow + FastAPI | MWAA/Step Functions + S3/Redshift + SageMaker/Fargate + API Gateway/Fargate + MLflow/SageMaker | Features, modelo, backtest, métricas |
| RAG / agentes | Gemini + BigQuery VECTOR_SEARCH + LangGraph | Bedrock Knowledge Bases/OpenSearch + Guardrails + Agents + Fargate/Lambda | Chunking, evaluación, citas, tool use |
| Sincronización | Pub/Sub DLQ + outbox + webhooks | SQS DLQ + EventBridge + API Gateway/Lambda + DynamoDB | Idempotencia, HMAC, reintentos, reconciliación |
| Analytics web | GA4 → BigQuery → Looker Studio | GA4 → Lambda/Fargate → S3 → Redshift/Athena → QuickSight | Funnel, QA, tracking plan, recomendaciones |
| Databricks | Databricks Free Edition | Databricks on AWS o EMR+Glue+SageMaker | Lógica de scoring y validaciones |

## 9. Cierre para la entrevista

> "Mi portafolio cubre el ciclo completo del dato: ingesta batch y streaming, modelado dimensional y dbt, calidad y contratos, forecasting y evaluación, dashboards para decisión, sincronización transaccional e IA generativa con guardarraíles. Lo construí en GCP porque podía ejecutarlo sin costo; para AWS tengo el mapeo servicio por servicio, el espejo del proyecto de parking y el criterio de costos, IAM y operación para llevarlo a producción con Parque Arauco."

Si te preguntan por un proyecto en particular, estructura la respuesta así: **Problema → Pregunta de negocio → Arquitectura en GCP → Hallazgo/resultado → Cómo sería en AWS → Tradeoffs/limitaciones**.
