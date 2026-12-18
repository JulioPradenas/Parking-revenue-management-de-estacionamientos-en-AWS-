# Módulo 05 — IA generativa en AWS

## 1. Servicios de GenAI en AWS

| Servicio | Qué es | Uso típico |
|---|---|---|
| Amazon Bedrock | API gestionada para foundation models (Anthropic, Amazon, Meta, Mistral, Cohere, etc.) sin administrar infraestructura | Text-to-SQL, resúmenes, extracción, clasificación, agentes y RAG |
| Bedrock Guardrails | Controles de seguridad configurables sobre entradas/salidas | Filtros de contenido, temas negados, PII, grounding |
| Bedrock Knowledge Bases | RAG gestionado: ingestión de documentos, embeddings y retrieve con vector store | Preguntas sobre normativa, manuales, políticas |
| Bedrock Agents | Agente gestionado con tool calling y orquestación | Consultar SQL, abrir tickets, consultar APIs |
| Bedrock Flows | Orquestación visual de pasos con modelos/prompts | Flujos de negocio reproducibles |
| Bedrock Model Evaluation | Evaluación automática/humana de modelos y prompts | Medir precisión, toxicidad, robustez |
| Amazon Q Business | Asistente empresarial con conectores y permisos por usuario | Búsqueda interna y autoservicio sobre documentos |
| Amazon Q Developer | Asistente en IDE/consola para código y AWS | Acelerar SQL, código y consultas de arquitectura |
| Amazon Q in QuickSight / QuickSight Q | Preguntas en lenguaje natural sobre datasets y narrativas | BI conversacional |
| SageMaker | Plataforma completa de ML (entrenamiento, endpoints, pipelines, feature store) | Modelos propios, no solo LLM |
| Amazon Comprehend / Textract / Transcribe / Rekognition | IA preentrenada para texto, documentos, voz, imágenes | Procesar PDFs, call center, formularios |
| Amazon OpenSearch / pgvector en RDS / Aurora | Vector stores / búsqueda | RAG híbrido con control fino |

### Bedrock en detalle

- Se invoca por API/`boto3` (`bedrock-runtime`): `InvokeModel`, `Converse`, `ConverseStream`; no hay servidores que mantener. Se paga por tokens de entrada/salida (modelos on-demand) o por **provisioned throughput** si necesitas capacidad dedicada; los modelos de terceros pueden requerir habilitar acceso por región.
- **IAM**: permisos `bedrock:InvokeModel` acotados a ARNs de modelos específicos; separación por rol de aplicación.
- **Red**: **VPC endpoints / PrivateLink** para que las llamadas no salgan a internet público; **CloudTrail** y **invocation logging** a CloudWatch/S3 para auditoría y debugging.
- **KMS**: cifrado de datos y conocimiento.
- **Guardrails**: se adjuntan a la invocación o al agente; pueden bloquear temas, filtrar palabras, ocultar PII (redactar patentes/RUT) y exigir **grounding** a las fuentes recuperadas. Las intervenciones se pueden monitorear (invocation metrics).
- **Knowledge Bases**: conectores a S3 (y otros), chunking, embeddings, almacenamiento en OpenSearch Serverless/Aurora/pgvector/etc., retrieve con filtros por metadata y citas de fuente. Es el equivalente gestionado a tu ensamblaje BigQuery `VECTOR_SEARCH` + embeddings Gemini + BM25 + RRF de `radar-normativo-cmf`; para hybrid search se combina con OpenSearch.
- **Modelos**: no te cases con uno; en entrevista di que eliges según calidad/costo/latencia y que validas con una evaluación propia. Bedrock permite comparar modelos con la misma API.

### Diferencias Bedrock vs Gemini API

| Dimensión | Bedrock | Gemini API / Vertex AI |
|---|---|---|
| Integración AWS | Nativa: IAM, VPC, CloudTrail, Guardrails, KMS | Externa a AWS; desde AWS se llama por HTTPS con API key/secret o Vertex desde GCP |
| Modelos | Catálogo multi-proveedor | Modelos Gemini y de Google |
| Gobierno | Políticas IAM y logging de invocaciones | IAM de GCP / API keys |
| Costo | Por tokens; provisioned throughput opcional | Por tokens / tiers gratuitos |
| Portabilidad | API `Converse` común entre modelos | SDK Gemini/Vertex |

Frase: "En GCP usé la API de Gemini con guardarraíles propios; en AWS usaría Bedrock con Guardrails y Knowledge Bases, y mantendría la misma filosofía: el LLM no decide precios ni ejecuta escrituras, solo traduce preguntas a consultas de solo lectura y responde con evidencia."

## 2. Casos de uso de IA generativa para un Data Analyst

1. **Text-to-SQL / BI conversacional**: preguntas en lenguaje natural sobre marts gold; genera SQL, se valida y ejecuta con permisos de solo lectura.
2. **Resumen de hallazgos**: convertir tablas y métricas en narrativa ejecutiva (por ejemplo "mobile convierte 3,2× menos"), con cifras verificables y sin inventar.
3. **Documentación y catálogo**: generar descripciones de columnas, linaje, diccionario de KPIs y respuestas sobre dónde está un dato (RAG sobre documentación).
4. **Preparación de datos**: sugerir reglas de calidad, mapear esquemas, escribir tests dbt o queries de exploración (con revisión humana).
5. **Atención al negocio**: asistente que responde sobre políticas comerciales o contratos con citas; en retail, consultas sobre normativa o procedimientos.
6. **Enriquecimiento**: clasificar comentarios/reclamos, extraer entidades de PDFs, resumir conversaciones de call center.

## 3. Text-to-SQL seguro: patrón que debes explicar

Tu capa Gemini actual (`src/parking_mvp/text_to_sql.py`) es un buen guion:

1. **Alcance acotado**: el modelo solo ve el esquema de las tablas gold y reglas de negocio en el prompt; nunca la base completa ni credenciales.
2. **Solo lectura**: valida que la consulta empiece con `SELECT` o `WITH`, rechaza `INSERT/UPDATE/DELETE/MERGE/DDL`, comentarios, múltiples sentencias y funciones peligrosas; agrega `LIMIT` (por ejemplo 1000).
3. **Ejecución con rol restringido**: en AWS usaría un usuario/rol de Redshift con `GRANT SELECT` solo sobre gold y una vista que limite filas, o Athena con Lake Formation; además `statement_timeout` y límite de datos escaneados.
4. **Validación sintáctica y semántica**: parser SQL (`sqlglot`), verificación de tablas/columnas permitidas, y explicación del plan antes de ejecutar.
5. **Observabilidad y auditoría**: guardar pregunta, SQL generado, filas, latencia, modelo y costo; alarmar por errores o consultas rechazadas.
6. **Evaluación**: set dorado de preguntas con SQL/resultado esperado; métricas de ejecución correcta, valores correctos, rechazo de prompts maliciosos y latencia/costo. En tu proyecto son 20 preguntas (13 pasan guardarraíl y 12 ejecutan OK); sé honesto con esas cifras y explica qué harías para subirlas (mejor prompt/schema, few-shot, feedback loop).
7. **Human in the loop**: el resultado es un borrador; el analista valida y cualquier decisión de negocio (tarifas) usa lógica determinística, no el LLM.

## 4. RAG: cuándo y cómo

- **Cuándo**: preguntas sobre documentos no estructurados o normativa cambiante donde necesitas citas; tu proyecto `radar-normativo-cmf` es un ejemplo perfecto.
- **Pipeline**: ingesta de PDFs → extracción y chunking por artículo/sección → embeddings → índice vectorial + índice léxico (BM25) → retrieval híbrido con fusión RRF → generación con citas verificadas.
- **En AWS**: Bedrock Knowledge Bases para la parte gestionada, o bien OpenSearch Service/Serverless con vector search y búsqueda híbrida si necesitas control; embeddings con modelos de Bedrock; guardrails con **contextual grounding** para reducir alucinaciones.
- **Evaluación**: recall@k de fuentes, fidelidad de la respuesta a las citas, tasa de respuestas sin evidencia y revisión humana. Tu repo reporta recall@1 de 0,77 (BM25), 0,85 (vector) y 1,00 (híbrido): úsalo como ejemplo de medir en lugar de asumir.
- **Costos**: embeddings y tokens; cachear embeddings; chunking eficiente; opción de modelos más baratos para retrieval y modelo mejor para respuesta.

## 5. Riesgos y gobernanza de GenAI (respuestas modelo)

**¿Qué riesgos ves al usar un LLM sobre datos de negocio?**
"Alucinación (SQL o cifras inventadas), fuga de datos sensibles en prompts, ejecución destructiva, sesgo, costo descontrolado y dependencia de un proveedor. Los mitigo con mínimo privilegio, solo lectura, guardrails de entrada/salida, anonimización de PII, evaluación con set dorado, logging y revisión humana."

**¿Cómo evitas que un usuario vea datos de otro centro comercial?**
"Autorización en la capa de datos: RLS en Redshift o filtros por tenant en las vistas; el LLM no recibe credenciales ni decide permisos, solo propone SQL que se ejecuta con el rol del usuario autenticado. Además el prompt no incluye datos de otros tenants."

**¿Cómo medirías el éxito de una herramienta de GenAI para analistas?**
"Tasa de consultas ejecutadas correctamente contra un set dorado, tiempo ahorrado por pregunta, porcentaje de respuestas con evidencia, tasa de rechazo de consultas inseguras, satisfacción de usuarios, costo por consulta y latencia p50/p90."

**¿Gemini o Bedrock?**
"Gemini lo usé porque estaba en GCP y tenía free tier; en un entorno AWS usaría Bedrock por integración con IAM, VPC, Guardrails, Knowledge Bases y auditoría. Lo importante es desacoplar el proveedor detrás de una interfaz y evaluar calidad/costo/latencia con mis propios casos."

**¿Qué es un embedding?**
"Es una representación vectorial densa de un texto; textos semánticamente cercanos quedan cerca en el espacio. Sirve para búsqueda semántica y RAG, combinada con búsqueda léxica (BM25) para cubrir términos exactos."

**¿Cómo usarías GenAI en Parque Arauco?**
"Tres frentes: autoservicio de negocio sobre marts de ventas y parking (QuickSight Q o un text-to-SQL con guardarraíles), resúmenes automáticos de desviaciones para gerencia, y un asistente RAG sobre procedimientos y normativa interna con citas y permisos por rol. Empezaría con un caso acotado, mediría precisión y ahorro, y no automatizaría decisiones de pricing."
