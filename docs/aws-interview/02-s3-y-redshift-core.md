# Módulo 02 — S3 y Amazon Redshift (núcleo de la entrevista)

## 1. Amazon S3

### Qué es y por qué importa

S3 es almacenamiento de objetos: guardas bytes con una clave (`prefix/archivo.parquet`), no un disco montado. Es la base del data lake en AWS y también donde aterrizan logs, backups y archivos de entrada de Redshift, Athena, Glue y QuickSight.

- **Bucket** globalmente único en una región; **objeto** = datos + metadata; **prefijo** = "carpeta" lógica (no existe el concepto de directorio real).
- **Consistencia fuerte** de lectura después de escritura para nuevos objetos y sobrescrituras (desde 2020). Ya no hay que esperar replicación para LIST después de PUT.
- **Durabilidad** diseñada para 11 nueves (99.999999999%); la disponibilidad depende de la clase (Standard es 99.99%).
- **Pago**: por GB almacenado/mes, por requests (PUT/GET/LIST) y por transferencia de salida a internet. La entrada desde internet o entre servicios en la misma región suele ser gratis; revisa always las tarifas vigentes.

### Organización y formato para analítica

- **Parquet** (columnar, comprimido) en vez de CSV para tablas analíticas: menos bytes leídos, mejor rendimiento y esquema tipado. Alternativa: ORC o Avro para streaming.
- **Particionado Hive-style**: `s3://bucket/parking-mvp/raw/seattle/dt=2025-01-15/part-000.parquet`. Permite que Athena/Redshift Spectrum/Glue hagan **partition pruning** y solo lean las fechas necesarias.
- **Archivos de ~128 MB–1 GB** suelen ser un buen equilibrio; evitar miles de archivos pequeños (overhead de LIST/metadata y de apertura en Redshift).
- **Formato de tabla abierto**: Apache Iceberg sobre S3 con Glue Catalog es una opción moderna para ACID, evoluciones de esquema y time travel; no es necesario para el MVP, pero nombrarlo suma.
- **Organización por capas**: `raw/` (crudo), `curated/` o `silver/`, `gold/` o `marts/`; o `bronze/`, `silver/`, `gold/`. Separa entornos con prefijos o cuentas distintas (dev/prod).

### Seguridad

- **Block Public Access** activado por defecto a nivel de bucket; nunca exponer datos a internet público.
- **Cifrado en reposo**: SSE-S3 (AES-256 gestionado por S3), SSE-KMS (clave KMS con control y auditoría de uso, permite separación por tenant y key policies) o DSSE-KMS (doble cifrado). Tu Terraform usa SSE-S3.
- **Cifrado en tránsito**: HTTPS/TLS (política de bucket que fuerce `aws:SecureTransport`).
- **Acceso**: políticas IAM (identidad) y políticas de bucket (recurso). El principio de mínimo privilegio se logra dando `s3:GetObject` sobre prefijos específicos y `s3:ListBucket` sobre el bucket, como en el rol de tu Terraform.
- **Versionado** para recuperación accidental; **Object Lock** para inmutabilidad/WORM regulatoria; **MFA Delete** para protección extra.
- **Lifecycle**: reglas por prefijo o tag para transicionar a Standard-IA / Glacier / Deep Archive y expirar objetos. Ejemplo: raw transiciona a IA a los 30 días y se expira a los 365; gold se conserva caliente.
- **Registro de acceso**: S3 Server Access Logs o CloudTrail data events cuando necesitas auditoría por objeto.
- **Macie** para descubrir y clasificar PII (por ejemplo, patentes o datos personales de abonados) en S3.

### Clases de almacenamiento (resumen)

| Clase | Uso típico | Tradeoff |
|---|---|---|
| S3 Standard | Datos activos, gold, raw recientes | Mayor costo por GB, sin costo de recuperación |
| Intelligent-Tiering | Patrón de acceso desconocido o cambiante | Mueve automáticamente entre niveles; pequeño costo de monitoreo |
| Standard-IA / One Zone-IA | Backups, datos poco accedidos | Menor almacenamiento, costo de recuperación y mínimo 30 días |
| Glacier Instant Retrieval | Archivo consultable en milisegundos | Latencia de recuperación baja, mínimo 90 días |
| Glacier Flexible / Deep Archive | Archivo histórico | Horas de recuperación, mínimo 90/180 días |

### S3 + catálogo: Glue Data Catalog, Athena y Lake Formation

- **Glue Data Catalog** es el catálogo central de metadatos (bases de datos, tablas, esquemas, particiones) que usan Athena, Redshift Spectrum, Glue y EMR. Un **Crawler** recorre S3 e infiere esquema/particiones; en producción los esquemas suelen definirse por código (Terraform/CDK/dbt) para evitar deriva.
- **Athena** es SQL serverless sobre S3 (motor Presto/Trino). Ideal para consultas exploratorias y ad-hoc sobre el lago; se cobra por TB escaneado (consulta la tarifa vigente, orden de US$5/TB en us-east-1). Reduce costo con Parquet, compresión, particiones y `SELECT` de columnas necesarias (no `SELECT *`).
- **Redshift Spectrum** permite consultar tablas externas en S3 desde Redshift combinándolas con tablas locales en un mismo query. Útil para explorar raw barato y luego cargar lo curado.
- **Lake Formation** agrega un modelo de permisos de grano fino sobre el catálogo (tablas, columnas, filas, celdas) con LF-TBAC y lo integra con IAM. Se usa cuando muchas áreas necesitan autoservicio sin acceso total al bucket.
- **Query result location**: Athena escribe resultados en un prefijo de S3; hay que configurarlo y aplicar lifecycle.

## 2. Amazon Redshift: arquitectura

### Modelo MPP columnar

- Redshift es un data warehouse **columnar** y **MPP** (procesamiento masivo en paralelo). Un **nodo líder** coordina: parsea SQL, optimiza el plan, distribuye trabajo y junta resultados. Los **nodos de cómputo** almacenan y procesan datos en **slices** (porciones paralelas).
- Al ser columnar, leer 3 columnas de 50 es mucho más barato que en una base de filas. Se comprime muy bien (codificaciones por columna).
- **Redshift provisionado**: eliges tipo de nodo (por ejemplo `ra3` o `dc2`) y cantidad; escalas añadiendo nodos o usando elastic resize; pagas por node-hour. `ra3` separa cómputo y almacenamiento gestionado (RMS) y escala almacenamiento independientemente.
- **Redshift Serverless**: defines una **base capacity** en RPUs (unidades de procesamiento de Redshift, múltiplos de 8; por ejemplo 8 RPU base) y el servicio escala automáticamente según la carga. Pagas por **RPU-hora** mientras hay consultas activas; cuando no hay actividad se pausa y no cobras cómputo (el almacenamiento se cobra aparte). En tu repo el ejemplo es `base_capacity = 8` y ~US$2,88/hora con la tarifa de referencia usada en la guía; siempre verifica la tarifa de tu región.
- **Serverless vs provisionado**: Serverless para cargas variables o intermitentes y para empezar sin administrar clúster; provisionado/RESERVED para carga estable y predecible donde se amortiza un compromiso. **Redshift Reserved Instances** reduce costo a cambio de compromiso de 1–3 años.
- **Almacenamiento**: `RA3` usa almacenamiento gestionado por Redshift y cachea localmente los datos calientes; permite crecer sin re-dimensionar todo.

### Claves de distribución (DISTSTYLE)

Determinan en qué slice cae cada fila. Elegir mal genera **data skew** (un slice hace casi todo el trabajo) o **redistribución** costosa en JOINs.

| Estilo | Cómo funciona | Cuándo usarlo |
|---|---|---|
| `EVEN` | Round-robin entre slices | Tablas sin JOIN frecuente o con claves sin sesgo |
| `KEY (columna)` | `HASH(columna)` a slices | Tablas grandes que se unen por esa columna con frecuencia y tiene alta cardinalidad y distribución uniforme |
| `ALL` | Copia completa en cada slice | Dimensiones pequeñas que se unen a hechos grandes (evita broadcast/shuffle) |
| `AUTO` | Redshift decide y ajusta | Default recomendado cuando no quieres administrarlo; Redshift mueve filas según patrones de JOIN |

Regla práctica: la **tabla de hechos grande** se distribuye por la clave de JOIN más frecuente (por ejemplo `zone_id` o `date_key` si es uniforme) o se deja `AUTO`; las **dimensiones pequeñas** pueden ser `ALL`. Si la dimensión es grande, distribuye por su clave y haz que el hecho coincida (`KEY` en ambos) para que el JOIN sea local al slice (**collocated join**).

### Claves de ordenamiento (SORTKEY) y zone maps

- **Sort key** ordena físicamente las filas en cada slice. Redshift guarda **zone maps** (min/max por bloque) y usa **zone map pruning** para saltar bloques que no cumplen filtros.
- **Compound sort key**: lista de columnas en orden de importancia; el pruning aprovecha prefijos de la clave (la primera columna filtra más). Ideal para consultas con filtros por fecha + otra columna.
- **Interleaved sort key**: igual peso para varias columnas; útil cuando consultas por distintas combinaciones, pero `VACUUM` es más costoso y el mantenimiento es mayor. En analítica de fechas suele bastar compound `(fecha, ...)`.
- **Regla**: pon en el sort key las columnas que más aparecen en `WHERE` y `JOIN` (por ejemplo `fecha`); evita claves de alta cardinalidad aleatoria sin beneficio de filtro.
- **`VACUUM` y `ANALYZE`**: `VACUUM` reclama espacio y reordena tras deletes/updates; `ANALYZE` actualiza estadísticas para el optimizador. En cargas grandes suele usarse `VACUUM SORT ONLY` o `VACUUM RECLUSTER`; `ANALYZE` es clave tras cargas masivas. En Serverless/RA3 gran parte se automatiza, pero conocerlos es un plus.
- **Automatic optimization**: Redshift puede gestionar sort keys, distribution y `ANALYZE` automáticamente (`ALTER TABLE ... ALTER SORTKEY AUTO` / `DISTSTYLE AUTO`).

### Carga de datos: COPY y UNLOAD

- **`COPY`** es la forma nativa y más rápida de cargar desde S3 (o DynamoDB/EMR). Lee en paralelo desde varios archivos. Necesita un **IAM role** con permisos sobre el bucket; el rol se asocia al clúster/workgroup (o se indica en el comando).
- Ejemplo usado en tu repo (`src/parking_mvp/aws_load.py`):

```sql
COPY bronze_parking.seattle_occupancy_raw
FROM 's3://parking-mvp-<account>/parking-mvp/raw/seattle/occupancy.parquet'
IAM_ROLE 'arn:aws:iam::<account>:role/parking-mvp-redshift-s3-read'
FORMAT AS PARQUET
REGION 'us-east-1';
```

- Buenas prácticas: `TRUNCATE` o tabla staging + `INSERT`/`MERGE` para idempotencia; cargar a staging y luego transformar; `COMPUPDATE ON`/`AUTO`; `STATUPDATE ON`/`AUTO`; monitorear errores en `STL_LOAD_ERRORS`; dividir en archivos del tamaño de slice para paralelizar. Para CSV usar `FORMAT AS CSV`, `DELIMITER`, `IGNOREHEADER`, `TIMEFORMAT` y `NULL AS`.
- **`UNLOAD`** exporta resultados de una consulta a S3 (por ejemplo Parquet o CSV gzip), en paralelo y particionado con `PARTITION BY`. Útil para entregar a Tableau/QuickSight, archivar o compartir.

### Otras capacidades clave

- **Vistas y vistas materializadas**: vistas normales son lógica; las **materialized views** precomputan resultados y se refrescan automáticamente (o con `REFRESH MATERIALIZED VIEW`). Útiles para dashboards con agregaciones caras. Cuidado con el costo de refresh.
- **Late-binding views**: vistas que referencian tablas por nombre sin dependencia rígida; permiten reemplazar tablas (por ejemplo en cargas). En dbt se usan modelos `view` normales.
- **Redshift Spectrum**: tablas externas en S3 vía Glue Catalog, consultas federadas entre S3 y tablas locales.
- **Query Editor v2**: interfaz web para SQL, con colaboración, notebooks y visualización básica.
- **Redshift Data API**: ejecuta SQL por API HTTPS sin mantener conexión JDBC/psql persistente; tu CLI la usa para `TRUNCATE`/`COPY`. Ideal para Lambda/Step Functions y para no abrir el clúster a internet.
- **Redshift Federated Query**: consulta RDS/Aurora/DynamoDB/PostgreSQL directamente; el secreto se guarda en Secrets Manager.
- **Concurrency Scaling**: añade clústeres temporales para picos de concurrencia de consultas; se factura por segundo con créditos.
- **WLM (Workload Management)**: colas con prioridad y límites para separar ETL, BI y ad-hoc; en Serverless se gestiona automáticamente pero existen configuraciones de límites.
- **Result caching**: si la misma consulta se repite sin cambios, Redshift puede devolver el resultado cacheado sin ejecutar cómputo.
- **AQUA** (Advanced Query Accelerator) en nodos RA3 acelera escaneos y agregaciones.
- **Redshift Machine Learning (Redshift ML)**: crea modelos con `CREATE MODEL` sobre datos de Redshift usando SageMaker detrás; útil para scoring simple dentro del warehouse.
- **Redshift Advisor**: recomendaciones automáticas de diseño y rendimiento; **Performance Insights/Query monitoring rules** para diagnosticar.

### Seguridad en Redshift

- **Red**: el clúster/workgroup vive en una **VPC** y puede ser `publicly_accessible = false` (como en tu Terraform). Acceso privado vía VPN, bastion, PrivateLink o Query Editor/Data API.
- **Cifrado**: en reposo con AWS KMS (configurable al crear); en tránsito con SSL/TLS obligatorio (`require_ssl`).
- **Autenticación**: usuario/contraseña (rotada con Secrets Manager), **IAM database authentication** (token temporal), federación con SSO/IdP, o `IAM` para Data API.
- **Autorización**: `GRANT`/`REVOKE` por schema/tabla/columna, **RBAC** con roles, **Row-Level Security (RLS)** con políticas para filtrar filas por usuario/tenant, **Dynamic Data Masking** para ocultar columnas sensibles (por ejemplo patentes).
- **Auditoría**: audit logs a S3/CloudWatch (`STL_*` logs) y CloudTrail para llamadas a la API.
- **Secretos**: credenciales en Secrets Manager (no en el repo ni en variables planas); el usuario admin de tu Terraform usa `manage_admin_password = true`.
- **Separación de ambientes**: namespaces/workgroups o cuentas distintas para dev y prod; etiquetas para costos.

### Diagnóstico y performance: qué mirar

- **`EXPLAIN`** antes de ejecutar: muestra el plan, si hay `Redistribute`/`Broadcast` costoso, escaneos secuenciales y uso de zone maps.
- **`SVV_TABLE_INFO`**: tamaño de tablas, skew, ratio de almacenamiento, sort keys; detecta data skew.
- **`SVL_QUERY_SUMMARY` / `STL_QUERY` / `SYS_QUERY_HISTORY`**: tiempos por paso, filas procesadas, bytes escaneados.
- **`STL_ALERT_EVENT_LOG`**: alertas del optimizador (por ejemplo nested loop, distribución ineficiente).
- **`SYS_QUERY_DETAIL` / `STL_SCAN`**: detalle de escaneo y pruning.
- Reglas de tuning: filtra por sort key, evita `SELECT *`, no hagas `CROSS JOIN`, reduce `DISTINCT` innecesario, materializa agregaciones repetidas, revisa claves de distribución en JOINs grandes, usa `LIMIT` solo para explorar (no para optimizar el plan de un dashboard).

## 3. Preguntas de entrevista de este módulo (respuestas cortas)

**¿Qué diferencia hay entre S3 y un sistema de archivos?**
"S3 es almacenamiento de objetos: no hay jerarquía real sino prefijos en la clave, no se puede editar un archivo in-place (se reemplaza el objeto) y se accede por API/HTTP. Eso permite escalar sin límite y separar cómputo de almacenamiento."

**¿Cómo particionarías el data lake?**
"Por fecha de negocio (`dt=YYYY-MM-DD`) y, si el volumen lo justifica, por una dimensión de consulta frecuente como fuente o zona; en Parquet comprimido y con archivos de tamaño razonable. Las particiones permiten podar datos en Athena y Spectrum y ahorrar costo."

**¿Por qué elegir Parquet sobre CSV?**
"Es columnar y comprimido: lees solo las columnas necesarias, los tipos están en el esquema y ocupa mucho menos. Además el rendimiento de COPY y Athena mejora."

**¿Redshift Serverless o provisionado?**
"Serverless para carga variable o intermitente y para no administrar clúster; cobra por RPU-hora y se pausa sin actividad. Provisionado cuando la carga es estable y se puede usar reserva; para el MVP de parking elegí Serverless opt-in con base capacity 8, presupuesto y teardown."

**¿Cómo se conecta Redshift a S3 de forma segura?**
"Con un rol IAM que Redshift asume (trust policy del servicio `redshift.amazonaws.com`) y una política que solo permite `s3:GetObject`/`s3:ListBucket` sobre el bucket/prefijo; el workgroup tiene ese rol como default o se indica en el `COPY`. Nada de access keys."

**¿Qué pasa si elijo mal la DISTKEY?**
"Puedo tener skew (un slice recibe la mayoría de las filas) o redistribution costosa en cada JOIN. El diseño correcto es distribuir hechos y dimensiones grandes por la clave de JOIN frecuente y hacer `ALL` en dimensiones chicas, verificando con `SVV_TABLE_INFO`."

**¿Cómo optimizarías una consulta lenta en Redshift?**
"Miro `EXPLAIN` y `SVL_QUERY_SUMMARY`; reviso si hay redistribución/broadcast grande, si el filtro usa el sort key, si la tabla tiene skew, si falta `ANALYZE` o si hay `VACUUM` pendiente. Luego ajusto filtros, DISTKEY/SORTKEY, materializo agregados o reescribo el SQL para evitar escaneos innecesarios."

**¿Qué es Redshift Spectrum?**
"Es una capa que permite consultar tablas externas en S3 usando el Glue Catalog, desde Redshift y en el mismo query con tablas locales. Sirve para explorar raw barato o consultar históricos sin cargarlos."

**¿Cómo haces idempotente una carga diaria?**
"Cargo a una tabla staging con `TRUNCATE` + `COPY` o con un prefijo de fecha, valido conteos y calidad, y luego hago un `MERGE`/`DELETE+INSERT` por partición hacia la tabla final dentro de una transacción. Así reprocesar el día no duplica."
