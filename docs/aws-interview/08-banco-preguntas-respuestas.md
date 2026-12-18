# Módulo 08 — Banco de preguntas y respuestas modelo

Responde en voz alta, en 2–4 frases, con un ejemplo de tu portafolio cuando aplique.

## A. AWS y Redshift (arquitectura)

**1. ¿Qué es S3 y cómo lo usarías en un data lake?**
"Almacenamiento de objetos, sin servidores, con durabilidad de 11 nueves. Guardaría raw en Parquet particionado por fecha, cifrado con KMS, Block Public Access activo y lifecycle para datos viejos; sobre eso Glue Catalog para metadatos y Athena/Spectrum para consultar."

**2. ¿Diferencia entre S3 Standard, Standard-IA y Glacier?**
"Standard para datos activos; Standard-IA para acceso poco frecuente con costo de recuperación; Glacier Flexible/Deep Archive para archivo con recuperación en minutos/horas y costo mínimo por GB."

**3. ¿Qué es un prefijo y cómo particionas?**
"Los prefijos son parte de la clave del objeto; no hay directorios reales. Particiono tipo `proyecto/capa/fuente/dt=2025-01-15/archivo.parquet` para que Athena y Spectrum poden particiones y reduzcan bytes escaneados."

**4. ¿Cómo aseguras que un bucket no sea público?**
"Block Public Access a nivel de cuenta/bucket, política de bucket que deniegue acceso público, cifrado en tránsito con `aws:SecureTransport`, IAM de mínimo privilegio y revisión con IAM Access Analyzer y Config."

**5. ¿Qué es el Glue Data Catalog?**
"Un catálogo de metadatos central de bases, tablas, esquemas y particiones que Athena, Redshift Spectrum, Glue y EMR usan para saber qué datos hay en S3 y cómo leerlos."

**6. ¿Athena vs Redshift?**
"Athena es SQL serverless sobre S3 que cobra por TB escaneado; ideal para exploración ad-hoc y datos en lago. Redshift es un warehouse MPP columnar para consultas complejas, concurrentes y cargas estructuradas; cobra por capacidad activa. Pueden convivir: raw en S3 con Athena/Spectrum y marts en Redshift."

**7. ¿Qué es Redshift Serverless y cómo cobra?**
"Es Redshift sin administrar clúster: defines una base capacity en RPUs (múltiplos de 8) y escala automáticamente; cobra por RPU-hora mientras procesa consultas y se pausa sin actividad. El almacenamiento se cobra aparte."

**8. ¿Cuándo provisionado y cuándo Serverless?**
"Provisionado para carga estable y predecible donde reservas instancias; Serverless para demanda variable, desarrollo o cargas intermitentes. En el MVP usé Serverless opt-in con base capacity 8, presupuesto y teardown."

**9. ¿Qué es un slice y qué relación tiene con la DISTKEY?**
"Los slices son porciones paralelas de cómputo y almacenamiento en los nodos. La DISTKEY decide por hash en qué slice cae cada fila; si la clave tiene sesgo, un slice hace más trabajo y se degrada el rendimiento."

**10. DISTSTYLE EVEN, KEY, ALL y AUTO: ¿cuándo cada uno?**
"EVEN para tablas sin joins frecuentes; KEY para tablas grandes que se unen por esa columna con alta cardinalidad; ALL para dimensiones pequeñas que se replican en todos los slices; AUTO para que Redshift lo gestione y ajuste automáticamente."

**11. ¿Qué es una sort key y por qué importa?**
"Ordena físicamente las filas por slice; Redshift mantiene zone maps con min/max y puede saltar bloques al filtrar. Conviene poner en el sort key las columnas que más aparecen en `WHERE` y joins, típicamente fecha."

**12. Compound vs interleaved sort key.**
"Compound aprovecha el prefijo de columnas ordenadas por importancia y tiene menor mantenimiento; interleaved da peso similar a varias columnas pero `VACUUM` es más costoso. Para analítica por fecha suele bastar compound."

**13. ¿Qué es VACUUM y ANALYZE?**
"VACUUM reclama espacio y reordena filas tras deletes/updates; ANALYZE actualiza estadísticas para que el optimizador elija buenos planes. En cargas grandes es clave correr ANALYZE y un VACUUM SORT/MERGE según corresponda."

**14. ¿Cómo se carga datos desde S3 a Redshift?**
"Con `COPY`, que lee en paralelo desde S3; requiere un rol IAM con permisos de lectura del bucket, que puede ser el rol por defecto del workgroup o indicarse con `IAM_ROLE` en el comando. Para Parquet se usa `FORMAT AS PARQUET`."

**15. ¿Cómo exportarías resultados de Redshift a S3?**
"Con `UNLOAD` a S3 en Parquet o CSV gzip, paralelizado y opcionalmente particionado por una columna, para entregar a BI, archivar o compartir."

**16. ¿Qué es Spectrum y cuándo lo usas?**
"Una capa que permite consultar tablas externas en S3 vía Glue Catalog desde Redshift, combinándolas en el mismo query con tablas locales. Útil para explorar raw barato o históricos sin cargarlos."

**17. ¿Materialized view vs vista normal?**
"La vista normal es solo lógica y se ejecuta en cada consulta; la materializada precalcula y guarda el resultado, se refresca automática o manualmente y acelera dashboards con agregaciones costosas. Hay que controlar el costo de refresh."

**18. ¿Cómo diagnosticas una query lenta?**
"Miro `EXPLAIN` y `SVL_QUERY_SUMMARY`/`SYS_QUERY_HISTORY`; busco redistribución o broadcast costoso, escaneos completos por filtros que no usan sort key, skew en `SVV_TABLE_INFO`, falta de ANALYZE o VACUUM. Luego reescribo el SQL, ajusto DISTKEY/SORTKEY o materializo agregados."

**19. ¿Cómo implementas seguridad a nivel de fila?**
"Con Row-Level Security en Redshift: políticas que filtran filas según el rol/usuario, por ejemplo por centro comercial; para columnas sensibles uso Dynamic Data Masking, y para el lago permisos con Lake Formation."

**20. ¿Cómo identificas datos personales en S3?**
"Con Amazon Macie, que descubre y clasifica datos sensibles (PII, credenciales) y genera hallazgos; además aplico etiquetas, cifrado KMS y acceso mínimo."

## B. IAM, seguridad, operación y costos

**21. ¿Qué es un rol IAM y cómo lo usa Redshift con S3?**
"Un rol es una identidad asumible con credenciales temporales. Su trust policy permite que `redshift.amazonaws.com` lo asuma; la política del rol solo permite `s3:GetObject` y `s3:ListBucket` sobre el bucket/prefijo. Así Redshift lee S3 sin access keys."

**22. Diferencia entre identity-based policy y resource-based policy.**
"La identity-based se adjunta a usuario/rol/grupo y dice qué puede hacer; la resource-based se adjunta al recurso (bucket, cola, rol) y dice quién puede acceder desde qué cuenta o principal."

**23. ¿Por qué nunca usar access keys de root?**
"Root tiene acceso total y no se puede restringir; si se filtra una clave el impacto es toda la cuenta. Se usa root solo para tareas contables, con MFA; el día a día va por IAM Identity Center/SSO y roles temporales."

**24. ¿Qué es STS y las credenciales temporales?**
"Security Token Service emite credenciales con expiración tras `AssumeRole`; Lambda, ECS, Glue y Redshift las obtienen automáticamente, reduciendo el riesgo de claves de larga vida."

**25. ¿Cómo guardas contraseñas y tokens?**
"En Secrets Manager (con rotación) o SSM Parameter Store SecureString; nunca en repo, notebooks ni imágenes. El código accede por IAM y en local uso variables de entorno o perfil CLI."

**26. ¿Qué es KMS?**
"Servicio de claves gestionadas para cifrar datos en reposo en S3, Redshift, EBS, Secrets Manager; las key policies definen administradores y usuarios, y CloudTrail audita su uso."

**27. ¿Cómo auditas quién accedió a un dato?**
"CloudTrail registra llamadas de API (quién, qué, cuándo, desde dónde) y se puede enviar a S3/CloudWatch con retención; en S3 puedo usar server access logs o CloudTrail data events para accesos por objeto; Redshift tiene audit logs."

**28. ¿Cómo monitoreas un pipeline?**
"Logs estructurados a CloudWatch Logs, métricas custom (filas cargadas, duración, errores), alarmas y notificación SNS; en dbt tests que fallan y alertan; dashboards operativos con frescura y estado."

**29. ¿Qué es AWS Budgets?**
"Alertas de costo/uso por presupuesto mensual o filtrado por tag/servicio; en el proyecto de parking hay un budget de US$5 con alerta al 80%."

**30. ¿Cómo controlarías el costo de un data lake?**
"Parquet + compresión + particiones para escanear menos; lifecycle a IA/Glacier para datos fríos; evitar archivos pequeños; limitar logs; etiquetar; revisar Cost Explorer y usar presupuestos."

**31. ¿Cómo controlarías el costo de Redshift Serverless?**
"Base capacity adecuada, límites de uso/RPU-horas por workgroup, apagar/borrar cuando no se usa, evitar queries ad-hoc que escanean todo, usar sort keys/particiones lógicas, cachear y materializar solo lo necesario. En el MVP: `create_redshift=false` por defecto y teardown."

**32. ¿Qué diferencia de costos hay entre BigQuery y Redshift?**
"BigQuery on-demand cobra por bytes escaneados; Redshift por capacidad activa (RPU-hora o nodo-hora) más almacenamiento. Si el uso es esporádico, BigQuery/Athena pueden ser más baratos; con carga estable y concurrente, Redshift reservado es competitivo."

**33. ¿Qué es Well-Architected y cómo lo aplicas?**
"Un marco de 6 pilares: excelencia operativa, seguridad, confiabilidad, eficiencia de rendimiento, optimización de costos y sostenibilidad. En datos se traduce en IAM mínimo, cifrado, observabilidad, backups/DR, diseño de claves, lifecycle y presupuestos."

## C. Orquestación e ingesta

**34. Glue vs Step Functions vs MWAA.**
"Glue ejecuta ETL Spark serverless; Step Functions orquesta pasos con estado, reintentos y ramas; MWAA es Airflow gestionado para muchos DAGs. Para un pipeline de 5 pasos uso Step Functions; si el equipo ya tiene 50 DAGs de Airflow, MWAA."

**35. ¿Qué es EventBridge Scheduler?**
"Servicio para disparar acciones con cron o rate en una zona horaria, por ejemplo ejecutar un Step Function semanal o una query programada de Redshift; reemplaza a Cloud Scheduler/cron local."

**36. Lambda vs Fargate.**
"Lambda para eventos y tareas cortas (máx. 15 min), sin administrar servidores; Fargate para contenedores con procesos más largos, dependencias pesadas o serving HTTP. Uso Lambda para disparar validaciones y Fargate para correr dbt o modelos."

**37. ¿Qué es Kinesis Data Streams vs Firehose?**
"Streams es el flujo de eventos con shards, retención y múltiples consumidores; Firehose es entrega gestionada a S3/Redshift/OpenSearch con buffer configurable y sin administrar consumidores. Streams para procesamiento en tiempo real, Firehose para aterrizar datos."

**38. ¿Cómo manejas eventos que fallan?**
"Reintentos con backoff en el consumidor/Step Functions y DLQ (SQS) para los que superan el máximo; alarma por profundidad de la DLQ y reproceso idempotente desde el evento original o S3 raw."

**39. ¿Qué es DMS y cuándo lo usas?**
"AWS Database Migration Service replica bases origen a destino con carga completa y CDC; útil para traer tablas de un ERP/OLTP a S3 o Redshift sin escribir extractores a mano."

**40. ¿Qué es una scheduled query de Redshift?**
"Una consulta SQL que Redshift ejecuta con horario (por ejemplo refresh de una tabla agregada) sin orquestador externo; sirve para marts simples, aunque para pipelines completos prefiero Step Functions/MWAA."

## D. SQL

**41. ¿Cómo deduplicas una tabla?**
"Con `ROW_NUMBER() OVER (PARTITION BY clave ORDER BY updated_at DESC)` y filtrando `rn=1`; para corregir la tabla, cargo a staging y hago MERGE o DELETE+INSERT por partición en transacción."

**42. Diferencia ROW_NUMBER, RANK y DENSE_RANK.**
"ROW_NUMBER numera sin empates; RANK deja huecos después de empates (1,1,3); DENSE_RANK no deja huecos (1,1,2)."

**43. ¿Cómo calcularías variación mensual y YoY?**
"Agrego por mes y uso `LAG(revenue,1)` y `LAG(revenue,12)` sobre `ORDER BY month`; calculo la tasa con `NULLIF` para evitar división por cero."

**44. ¿Cómo sacarías la mediana de duración por zona?**
"`PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY duration_min)` agrupado por zona; si el volumen es enorme, `APPROXIMATE PERCENTILE_DISC`."

**45. CTE vs subquery.**
"La CTE da nombre y legibilidad, se puede referenciar varias veces y suele ser más fácil de mantener; el optimizador puede integrarla. Uso CTEs para pasos lógicos y subconsultas solo cuando son triviales."

**46. ¿Cómo detectas duplicados en un JOIN que infla ventas?**
"Comparo conteos y sumas antes y después del JOIN; verifico unicidad de la clave en la dimensión con `SELECT clave, COUNT(*) ... HAVING COUNT(*)>1`; si hay duplicados, deduplico o corrijo el grano antes del join."

**47. ¿Cómo escribes un test de calidad en SQL?**
"Una consulta que devuelve filas que violan la regla; si devuelve 0 filas pasa. Ejemplo: duraciones <= 0, sesiones con salida anterior a entrada, fechas futuras, claves nulas o duplicadas. En dbt eso es un test singular o de esquema."

**48. ¿Cómo optimizas con particiones en BigQuery vs Redshift?**
"En BigQuery particiono por fecha y clusterizo por columnas de filtro; filtro siempre la columna de partición y evito `SELECT *`. En Redshift uso SORTKEY por fecha y DISTKEY en columnas de JOIN; reviso el plan con EXPLAIN."

**49. ¿Qué es un SCD Tipo 2?**
"Una dimensión que guarda versiones históricas: cada cambio genera una nueva fila con `valid_from`/`valid_to` y marca la vigente; para unir hechos con la tarifa vigente al momento del evento se usa una condición de rango."

**50. ¿Cómo manejas NULL en tasas y divisiones?**
"Uso `NULLIF(denominador, 0)` para evitar división por cero, `COALESCE` para valores por defecto cuando corresponde y `COUNT(columna)` vs `COUNT(*)` según lo que quiero contar. Nunca comparo con `= NULL`, uso `IS NULL`."

## E. BI, negocio y Parque Arauco

**51. ¿Cómo eliges un gráfico?**
"Según la pregunta y el tipo de dato: heatmap para zona × hora, línea para evolución, barras para comparar categorías, histograma/box para distribución de duración, tabla cuando hay que leer valores exactos."

**52. ¿Qué KPIs seguirías en un parking de mall?**
"Ocupación y disponibilidad por zona/hora, rotación, permanencia, ingreso por sesión y por espacio-hora, tarifa efectiva, abonos, y su relación con afluencia y ventas del mall (conversión parking→compra)."

**53. ¿Cómo levantarías un requerimiento ambiguo?**
"Con las 6 preguntas: decisión y dueño, métrica exacta con fórmula y granularidad, cómo lo hacen hoy, fuentes y calidad, restricciones legales/operativas y entregable con criterio de éxito. Lo documento y valido el alcance antes de construir."

**54. ¿Cómo explicas un hallazgo a un gerente no técnico?**
"Empiezo por la decisión y el impacto: qué encontré, por qué importa, qué recomiendo y con qué incertidumbre; dejo el detalle técnico y los supuestos en Confluence. Uso una visual simple y una cifra verificable."

**55. ¿Cómo usarías IA generativa en tu rol?**
"Para autoservicio (text-to-SQL con guardarraíles), resúmenes de desviaciones, documentación de KPIs y RAG sobre normativa interna; siempre con evaluación, permisos, auditoría y revisión humana. En GCP usé Gemini; en AWS usaría Bedrock con Guardrails y Knowledge Bases."

## F. Comportamiento y cierre

**56. Cuéntame de un proyecto complejo que sacaste adelante.**
"El MVP de parking: lo resolví por capas, con datos públicos y costo cero, validando todo con tests y documentando límites; el resultado es un pipeline reproducible con dashboard y espejo AWS listo. Me enorgullece haber mantenido honestidad técnica en los supuestos, como la elasticidad no causal."

**57. ¿Cómo aprendes una tecnología nueva rápido?**
"Empiezo por el problema y el modelo conceptual, hago un proyecto pequeño end-to-end, lo documento y lo valido con pruebas. Con AWS hice ese ejercicio: mapeé servicios por función y armé el espejo de parking con Terraform, `COPY` y dbt-redshift validados offline."

**58. ¿Por qué te interesa Parque Arauco?**
"Me interesa el negocio de centros comerciales porque combina experiencia del visitante, operación y datos de alto impacto: afluencia, ventas, parking y eventos. Puedo aportar SQL avanzado, BI, calidad de datos y una mirada de costo/beneficio cloud; además el parking es un dominio que ya modelé y me gustaría aplicar con datos reales."
