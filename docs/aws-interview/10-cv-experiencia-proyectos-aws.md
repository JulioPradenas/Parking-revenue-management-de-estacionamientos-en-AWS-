# Módulo 10 — Tu CV: experiencia y proyectos explicados en AWS

Este módulo usa el CV `Julio_Pradenas_Data_Engineer_AWS_.pdf` que te consiguió la entrevista. La diferencia con el módulo 07 es que aquí la fuente principal es tu **experiencia laboral real** (CSA Ingeniería, BBosch Chile, Codelium) y los proyectos que listaste en el CV. El objetivo es que puedas defender cada línea del CV en AWS, con arquitectura, decisiones, métricas y vínculo con tu repositorio.

## 0. Cómo posicionarte: CV de Data Engineer para un cargo de Data Analyst

Tu CV se titula "Data Engineer | AWS | Redshift | ETL | SQL", pero el cargo es **Data Analyst** en Parque Arauco. No cambies el CV necesariamente; enlaza el relato:

> "Mi perfil viene de la ingeniería de datos: construí pipelines y warehouses en AWS con Redshift, S3, Glue, MWAA y IAM. Eso me permite ser un Data Analyst que no solo escribe SQL sobre tablas que otros mantienen: entiendo de dónde viene el dato, cómo se modela, cómo se asegura su calidad y cómo se entrega en un dashboard confiable. En Parque Arauco eso se traduce en KPIs de negocio bien definidos, dashboards que se usan para decidir y una capa de GenAI segura sobre datos confiables."

**Tres ideas que deben quedar claras**:

1. **Warehouse y modelamiento AWS**: Redshift por capas (bronze/silver/gold), modelo estrella, calendarios, jerarquías, cuarentena y trazabilidad.
2. **Automatización y gobierno**: S3, Glue, MWAA, Lambda, EventBridge, IAM, Secrets Manager, CloudWatch, Terraform; documentación y auditoría.
3. **Puente a negocio y analítica avanzada**: KPIs defendidos con dueños, dashboards por audiencia (Power BI, QuickSight, Tableau), forecasting, GenAI con evaluación.

## 1. Experiencia 1 — CSA Ingeniería (Analista BI, 2023–2025)

### Qué dice tu CV

- Pipelines ELT en **Amazon Redshift** con arquitectura por capas (bronze/silver/gold, modelo estrella) para unificar avance físico, horas hombre y consumo de materiales.
- Integración de fuentes operacionales y archivos de obra, con reglas de limpieza, validaciones y **cuarentena de registros inválidos con motivo**.
- SQL con CTEs, ventanas y agregaciones para KPIs: avance contra contrato, **SPI** contra programa, HH por unidad ejecutada, desviación de materiales.
- Automatización de carga y reportes con Python y SQL; dashboards en **Power BI** y un informe en **Amazon QuickSight** por audiencia (jefe de obra, oficina técnica, gerencia).
- Modelos predictivos en Python para planificar recursos: **+25% precisión de pronósticos, -30% plazos de ejecución**.

### Arquitectura AWS para explicar en pizarra

```text
Fuentes operacionales + archivos de obra (Excel/CSV/ERP)
  -> Python (extracción, limpieza, validación)
  -> Amazon S3 (zona landing/raw, por fecha y fuente)
  -> AWS Glue Data Catalog (catálogo) / Glue Jobs si la transformación pesa
  -> Amazon Redshift: bronze_parking -> silver_parking -> gold_parking (dbt/CTAS)
  -> Amazon QuickSight (gerencia) + Power BI (jefe de obra/oficina técnica)
  -> Amazon CloudWatch (logs) + auditoría de cargas
```

- **Bronze**: crudo con metadata de ingesta, sin reglas de negocio.
- **Silver**: tipado, limpieza, validaciones; filas inválidas van a `quarantine_rows` con `rejection_reason` y fecha. Ese detalle es muy vendible: demuestra trazabilidad.
- **Gold**: `f_avance_partida`, `f_hh_cuadrilla`, `f_consumo_material` + `dim_fecha`, `dim_calendar`, `dim_partida`, `dim_cuadrilla`, `dim_proveedor`.
- **KPIs y fórmulas cerradas**:
  - Avance físico: `SUM(avance_ejecutado) / SUM(avance_contrato)` (nunca promedio de porcentajes).
  - SPI: `valor ganado / valor planificado` (si SPI < 1, atraso vs programa).
  - HH por unidad: `SUM(horas_hombre) / SUM(cantidad_ejecutada)`.
  - Desviación de materiales: `(consumo_real - consumo_presupuestado) / consumo_presupuestado`.
- **Predictivo**: modelos en Python (regresión/series de tiempo) para planificar recursos; se evaluaron contra baseline histórico (define la métrica: MAE/MAPE/error de forecast) y se conectaron a decisiones de dotación/plazos.

### Cómo contarlo (60–90 segundos)

> "En CSA construí el pipeline ELT en Redshift para unificar tres mundos que vivían en Excel y sistemas de obra: avance físico, horas hombre y consumo de materiales. Diseñé capas bronze, silver y gold con modelo estrella; en silver aplicaba validaciones y mandaba registros inválidos a una tabla de cuarentena con el motivo, para que nada se perdiera en silencio. En gold modelé hechos por avance de partida, horas por cuadrilla y consumo por material, y escribí el SQL con CTEs y ventanas para calcular avance contra contrato, SPI, HH por unidad ejecutada y desviación de materiales. Lo automaticé con Python y SQL y entregué dashboards diferenciados en Power BI y QuickSight para jefe de obra, oficina técnica y gerencia. Además armé modelos predictivos para planificar recursos, que mejoraron 25% la precisión del pronóstico y redujeron 30% los plazos de ejecución."

### Preguntas que te pueden hacer

**¿Cómo calculabas el avance contra contrato sin promediar porcentajes?**
"Con suma de cantidades ejecutadas sobre suma de cantidades de contrato, ponderadas por partida; el porcentaje por partida se calcula como SUM/SUM y se agrega al nivel correcto. Promediar porcentajes de partidas con distinto peso da un número incorrecto."

**¿Qué era un registro en cuarentena?**
"Un registro que no cumplía reglas de validez: cantidad negativa, partida inexistente, fecha fuera de rango, duplicado, HH sin cuadrilla. No lo borraba: lo movía a una tabla de cuarentena con el motivo y la fuente, para reprocesarlo o corregirlo y mantener trazabilidad."

**¿Cómo mediste el +25% de precisión y el -30% en plazos?**
"Siempre contra un baseline: comparé el error del forecast (por ejemplo MAPE/MAE) del modelo contra el método anterior en un periodo de prueba, y medí el impacto en tiempo de ciclo/plazo de planificación con los mismos indicadores antes y después. Si me preguntan el detalle, muestro el periodo, la muestra y cómo se midió."

**¿QuickSight o Power BI? ¿Por qué los dos?**
"QuickSight para el informe ejecutivo en AWS con datos en Redshift y actualización gestionada; Power BI para las audiencias operativas que ya lo usaban y necesitaban explorar detalle. La fuente gold era la misma, así que el KPI no cambiaba; cambiaba la experiencia de consumo."

**¿Qué harías distinto hoy?**
"Agregaría tests automatizados con dbt y contratos de esquema, alertas de frescura en CloudWatch y orquestación explícita con Step Functions/MWAA; en ese momento la automatización era sobre todo Python+SQL y la validación estaba en el pipeline."

### Vínculo con tu repo

`csa-obra-bq` es la versión de portafolio con datos sintéticos y adaptador BigQuery; `csa-obra-bq` sirve para mostrar el modelo de datos, KPIs, cuarentena y documentación. Si te preguntan por el repo, di con claridad: "Este repo público es un lab con datos sintéticos en GCP para mostrar el modelo; mi experiencia laboral en CSA fue sobre AWS con Redshift". No mezcles los entornos sin aclararlo.

## 2. Experiencia 2 — BBosch Chile (Especialista en Datos y Analítica, 2019–2023)

### Qué dice tu CV

- Integración de datos de múltiples áreas y fuentes en **Amazon Redshift**, con ingesta desde **Amazon S3**, catálogo y jobs en **AWS Glue**, modelo por capas (crudos, limpios, hechos y dimensiones) con calendario, jerarquías y reglas de limpieza documentadas.
- Automatización y orquestación con **Amazon MWAA** (Airflow gestionado), Python y SQL; permisos y credenciales en **AWS IAM** y **Secrets Manager**; **-40% en tiempo de preparación** y reportes al día siguiente para gerencia y organismos fiscalizadores.
- Gobierno y documentación: validaciones, auditorías periódicas, monitoreo con **Amazon CloudWatch**; **+300 estructuras pasaron auditorías externas sin observaciones**.
- Dashboards en **Power BI y Tableau** para administradores de contrato, oficina técnica y gerencia, con KPIs y reglas de alerta.
- Documentaste definiciones y capacitaste a usuarios.

### Arquitectura AWS para explicar en pizarra

```text
Múltiples fuentes (ERP/SAP, planillas, sistemas operacionales, APIs)
  -> Extracción Python (Lambda/Fargate o MWAA PythonOperator)
  -> S3 landing/raw (particionado por fuente y fecha)
  -> Glue Crawler/Jobs + Glue Data Catalog
  -> Redshift: raw -> clean -> dim/fact (modelo estrella, calendario y jerarquías)
  -> Power BI / Tableau (extractos o conexión directa)
  -> MWAA: DAGs diarios con dependencias, reintentos y alertas
  -> CloudWatch: logs, métricas y alarmas de carga
  -> IAM + Secrets Manager: permisos mínimos y credenciales rotadas
```

**Puntos fuertes que debes saber defender**:

- **Por qué MWAA y no cron**: DAGs con dependencias, reintentos, backfill, visibilidad y alertas; Airflow gestionado evita administrar servidores y parches. Costo: es más caro que Step Functions; se justifica con múltiples pipelines y equipo que ya conoce Airflow.
- **Por qué Glue**: catálogo central y jobs Spark serverless; si la transformación es solo SQL, Redshift + dbt/CTAS puede ser suficiente; Glue brilla cuando hay que procesar archivos semiestructurados o volumen alto con Spark.
- **IAM y Secrets Manager**: los DAGs de MWAA usan un rol de ejecución; las credenciales de bases/APIs se guardan en Secrets Manager y se leen con permiso acotado. Nunca se ponen en el código del DAG.
- **Gobierno**: diccionario de datos, definiciones de KPIs, dueño por indicador, reglas de limpieza versionadas, auditorías y documentación en Confluence; 300+ estructuras auditadas sin observaciones es un buen número para hablar de orden y trazabilidad.
- **Calidad**: validaciones de nulos, rangos, duplicados y reconciliación; monitoreo de frescura y fallos con CloudWatch; alertas por SNS/email.
- **Modelo**: hechos y dimensiones, tabla calendario con feriados/jerarquías (año, trimestre, mes, semana), jerarquías organizacionales/contractuales.

### Cómo contarlo (60–90 segundos)

> "En BBosch integré datos de varias áreas y fuentes en Redshift. La ingesta llegaba desde S3, con Glue Data Catalog y jobs para procesar y catalogar; modelé por capas crudo, limpio y hechos/dimensiones, con tabla calendario, jerarquías y reglas de limpieza documentadas. Orquesté todo con MWAA, Airflow gestionado, usando Python y SQL; los permisos estaban en IAM y las credenciales en Secrets Manager. Con eso reduje 40% el tiempo de preparación y pasé a entregar reportes al día siguiente a gerencia y organismos fiscalizadores. Además lideré el gobierno de datos: definiciones, validaciones, auditorías y monitoreo con CloudWatch; más de 300 estructuras pasaron auditorías externas sin observaciones. Y construí dashboards en Power BI y Tableau con reglas de alerta para administradores de contrato, oficina técnica y gerencia."

### Preguntas que te pueden hacer

**¿Cómo estructuraste un DAG de MWAA típico?**
"Un trigger diario, una tarea de extracción por fuente con reintentos, una de validación de archivo, carga a S3, disparo de Glue/COPY a Redshift, transformación SQL y notificación. Las dependencias se definen en el DAG; si falla una rama, se reintenta y se alerta sin repetir todo."

**¿Cómo manejabas credenciales en Airflow?**
"En Secrets Manager; el rol de ejecución de MWAA tenía permiso solo sobre esos secretos. Las conexiones de Airflow se configuraban con backend de secretos o se leían en la tarea; nunca credenciales en el repo ni en variables de entorno planas."

**¿Cómo hacías `COPY` idempotente?**
"Cargaba a staging con TRUNCATE/COPY o a una tabla por partición, validaba conteos y luego hacía MERGE/DELETE+INSERT a la tabla final; los DAGs podían re-ejecutarse sin duplicar datos."

**¿Cómo asegurabas que 300 estructuras pasaran auditoría?**
"Con documentación de definiciones y linaje, reglas de limpieza consistentes, validaciones automáticas, dueños por indicador y revisiones periódicas. La auditoría externa revisa trazabilidad y consistencia; si cada KPI tiene definición documentada y la carga deja evidencia, el proceso se sostiene."

**¿Qué es una tabla calendario y por qué importa?**
"Una dimensión de fechas con atributos de negocio: año, mes, semana, trimestre, feriado, día hábil, jerarquías. Permite comparar periodos, calcular YoY/MoM y filtrar sin lógica de fechas dispersa en cada dashboard."

**¿Cómo monitoreabas las cargas con CloudWatch?**
"Logs estructurados de cada corrida, métricas de éxito/fallo, duración y filas cargadas, alarmas si una carga no termina en la ventana esperada y notificación al equipo. Así el fallo se detecta antes de que el usuario abra el reporte."

### Vínculo con tu repo

Tus proyectos `kora-logistica-bq`, `csa-obra-bq` y `meli-fulfillment-bq` replican este patrón (fuentes heterogéneas, capas, cuarentena, modelo estrella, KPIs, QuickSight/Tableau) pero con adaptador GCP y datos sintéticos. Úsalos para mostrar **cómo piensas el modelo y la calidad**, y deja claro que la implementación de BBosch fue AWS (Redshift, S3, Glue, MWAA, IAM, Secrets Manager, CloudWatch).

## 3. Experiencia 3 — Codelium (Analista de Datos, 2018–2019)

### Qué dice tu CV

- Limpieza y estructuración de bases de leads de retail, salud y servicios con SQL y Python (Pandas) sobre **Amazon S3**.
- ETL serverless con **AWS Lambda** y **Amazon EventBridge** desde APIs y hojas de cálculo hacia S3; **-45% en tiempo de preparación**.
- Catálogo y consultas ad-hoc con **AWS Glue** y **Amazon Athena** para conversión y desempeño de campañas por sector.
- Dashboards en **Amazon QuickSight** y Power BI para tasas de conversión y KPIs por campaña, traduciendo objetivos en insights accionables.

### Arquitectura AWS para explicar

```text
APIs / Google Sheets / archivos
  -> EventBridge Scheduler (cron) o evento
  -> AWS Lambda (extrae, normaliza, escribe)
  -> S3 raw/ (CSV/Parquet por fecha y sector)
  -> Glue Crawler + Data Catalog
  -> Athena (consultas ad hoc)
  -> QuickSight / Power BI (conversión y KPIs de campaña)
```

**Por qué Lambda + EventBridge**: tareas cortas y sin servidor; EventBridge programa o dispara por evento; Lambda tiene límite de 15 min y memoria hasta 10 GB, así que si el volumen crece se pasa a Fargate/Glue. Es un excelente ejemplo de decisión por costo/operación.

### Cómo contarlo (60–90 segundos)

> "En Codelium trabajé con bases de leads de retail, salud y servicios. Limpiaba y estructuraba los datos con SQL y Pandas sobre S3, y automaticé la extracción desde APIs y hojas de cálculo con Lambda y EventBridge hacia S3, lo que redujo 45% el tiempo de preparación. Catalogaba con Glue y consultaba con Athena para análisis ad hoc de conversión y desempeño de campañas, y armaba dashboards en QuickSight y Power BI para traducir esos KPIs en decisiones de negocio."

### Preguntas probables

**¿Por qué Lambda y no un servidor?**
"Porque eran extracciones cortas, periódicas y variables; Lambda escala sin administración y se paga por uso. Si una extracción superara el límite de 15 minutos o necesitara más memoria, la pasaría a Fargate o Glue."

**¿Cómo programabas la ejecución?**
"Con EventBridge Scheduler (o una regla programada) que invocaba la Lambda con su rol IAM; cada ejecución escribe un archivo nuevo en S3 con partición por fecha, para que sea idempotente y auditable."

**¿Cómo consultaban sin mover todo a un warehouse?**
"Con Athena sobre S3 usando Glue Data Catalog y particiones; para análisis ad hoc de conversión es rápido y barato. Si el volumen o la concurrencia crecieran, lo llevaría a Redshift."

## 4. Proyectos listados en tu CV

Estos proyectos aparecen en "Experiencia en proyectos" / "Proyectos". Para cada uno debes tener un pitch de 60 segundos, la arquitectura AWS que dice el CV y las métricas que puedes citar.

### 4.1 Price Intelligence de la canasta (ODEPA)

- **CV**: pipeline con Dagster y dbt: ODEPA, INE y mindicador → DuckDB (bronze/silver/gold) y publicación de gold en **Amazon Redshift**; LightGBM global para 1.614 series con intervalos conformales p10/p50/p90 y reconciliación MinT; MASE 1,647 vs 1,690 AutoARIMA; alertas con FDR (44.346 candidatas → 170/semana); checks de frescura, drift PSI y coherencia; 322 tests y CI; API FastAPI y dashboard; 20 KVI.
- **Cómo lo explicas en AWS**: "El cómputo de series y modelos corre en Python; el gold se publica en Redshift para consumo desde API y dashboard. En AWS llevaría la orquestación a MWAA o Step Functions/MWAA sobre Airflow, la ingesta a Lambda/Fargate, el almacenamiento a S3 y el gold a Redshift Serverless; el modelo y la evaluación son portables. Si el volumen fuera bajo, Athena/S3 también sirve para el consumo."
- **Pregunta clave**: "¿Por qué DuckDB y no Redshift desde el inicio?" → "Para experimentar local con costo cero y 1.614 series manejables; el gold sí se publica en el warehouse para servir a la API/dashboard. La decisión de motor depende del volumen, concurrencia y costo, no de la moda."
- **Métrica que debes saber defender**: MASE menor es mejor (1,647 vs 1,690 del baseline AutoARIMA); intervalos conformales dan cobertura empírica; FDR controla falsos positivos en alertas. 322 tests suman credibilidad de ingeniería.

### 4.2 KORA Deportes (logística retail y última milla)

- **CV**: levantamiento con cinco áreas; ingesta desde exports SAP/WMS a **S3**; bronze/silver con cuarentena/gold modelo estrella en **Redshift**; ELT con **Glue** y **Athena**; catálogo en **Glue Data Catalog**; KPIs OTIF, tiempo de ciclo y salud de stock en una sola fuente con responsable por indicador y detalle por partido, cuadrilla y proveedor; informe de 5 páginas en **QuickSight** (una por audiencia); **MWAA**, **CloudWatch** y documentación.
- **Pitch**: "Integré WMS y última milla que vivían en planillas y sistemas separados. Con levantamiento con cinco áreas definí KPIs y dueños; ingesta a S3, capas bronze/silver/gold con cuarentena, modelo estrella en Redshift y un informe de cinco páginas en QuickSight, una por audiencia. Encontré que el atraso no lo explicaba una bodega ni un transportista puntual: era sistémico, lo que cambió el foco de acción."
- **Preguntas**: "¿Cómo cerraste el requerimiento con cinco áreas?" (framework de 6 preguntas, glosario y dueño por KPI); "¿Cómo maneja cuarentena?" (tabla con motivo y reproceso); "¿Por qué Glue y Athena además de Redshift?" (Glue para catálogo/ETL y Athena para exploración ad hoc sobre S3).

### 4.3 Parking Revenue Management

Ya está profundo en los módulos 02, 07 y 09. Lo esencial: S3 → Redshift Serverless con `COPY` e IAM, dbt-redshift, pronóstico cuantílico con backtesting, escenarios tarifarios Ley 20.967, Gemini text-to-SQL, Tableau Public, Terraform con budget y tests offline. **Es tu mejor carta para demostrar que sabes AWS/Redshift end-to-end**, aunque no se haya encendido en producción: código, Terraform, SQL y dbt están en el repo.

### 4.4 Analítica de postventa retail

- **CV**: **Redshift** + dbt (17 modelos, 90 pruebas de calidad) + Power BI y **QuickSight**; pipeline ELT con tests; KPIs de contactos, entregas a tiempo, resolución, abandono, satisfacción y devoluciones.
- **Pitch**: "Pipeline ELT sobre Redshift con dbt para KPIs de postventa: contactos, SLA de entrega, resolución, abandono, satisfacción y devoluciones. 17 modelos y 90 tests de calidad; disclosure en Power BI y QuickSight según audiencia. Lo relevante es que cada KPI tiene definición y test, no solo una consulta."
- **Preguntas**: "¿Qué test de calidad tenías?" (not_null/unique/relationships/accepted_values + tests singulares de negocio); "¿Cómo medías abandono y satisfacción?" (definir denominador y ventana; CSAT con encuestas, no confundir con contactos).

### 4.5 Staff Sizing

- **CV**: pipeline ELT en **Redshift** sobre 7 fuentes (~14 mil filas) y modelo estrella con 276 mil registros diarios; brechas por base y rol, forecast, alertas con responsable y agente con IA (API de Claude) que consulta indicadores en lenguaje natural.
- **Pitch**: "Modelé dotación por base, rol y temporada con un pipeline en Redshift sobre 7 fuentes; estrella con 276 mil registros diarios, brechas y forecast para 2027, alertas con responsable, y un agente con tool use sobre Claude para consultar indicadores sin saber SQL. El agente solo lee marts, tiene tool de esquema y validación; la lógica de negocio no queda en el LLM."
- **Preguntas**: "¿Cómo evitas que el agente invente?" (esquema en prompt, tool de inspección, consultas de solo lectura, límites, evaluación con preguntas doradas y revisión); "¿En AWS?" (Bedrock Agents/Converse + Redshift Data API con rol de solo lectura).

### 4.6 Hierarchical Demand Forecasting (M5)

- **CV**: 3.049 series, LightGBM, reconciliación MinT, intervalos conformales; MASE −14,8% y error de coherencia −86,7% frente al baseline.
- **Pitch**: "Forecast jerárquico sobre 3.049 series del dataset M5: LightGBM con features de calendario/precio/lags, reconciliación MinT para que los pronósticos cuadren entre niveles y intervalos conformales. Mejora 14,8% en MASE y reduce 86,7% el error de coherencia frente al baseline. En AWS entrenaría en SageMaker o Fargate y serviría predicciones vía API Lambda/Fargate."
- **Preguntas**: "¿Por qué MinT?" (reconciliación óptima entre niveles de jerarquía, mejora coherencia sin perder precisión); "¿Qué es conformal?" (intervalos con cobertura empírica sin asumir distribución).

### 4.7 Meli Fulfillment

- **CV**: 32.000 envíos analizados; 14,6% de los atrasos concentrado en centros y un transportista específicos, con foco de acción por equipo en **QuickSight**.
- **Pitch**: "Analicé 32 mil envíos para medir cumplimiento de promesa. Encontré que 14,6% de los atrasos se concentraba en ciertos centros de fulfillment y un transportista, lo que permitió dar un foco de acción concreto a cada equipo en QuickSight."
- **Preguntas**: "¿Cómo distinguiste centro vs transportista?" (segmentación por FC y carrier, comparación de tasas y lead time preparación vs tránsito); "¿Correlación o causalidad?" (descriptivo, no causal; para causal necesitarías diseño/experimento).

### 4.8 CSA Obra

- **CV**: seguimiento de obras con avance contra baseline, horas hombre y materiales; modelo por capas en **Redshift** y dashboards para jefes de obra.
- **Pitch**: conéctalo con tu experiencia en CSA Ingeniería. Aquí el énfasis es negocio: jefe de obra toma decisiones de cuadrilla/materiales con un tablero simple, no con una tabla técnica.

## 5. Cómo defender las métricas de tu CV

Ten preparada esta ficha para cada número. No inventes métodos si no los recuerdas; di cómo lo mediste o sé honesto si fue una estimación.

| Métrica | Cómo se defensa (plantilla) |
|---|---|
| +25% precisión de pronósticos (CSA) | Contra baseline del método anterior en el mismo periodo: error (MAPE/MAE) antes vs después; muestra y ventana de evaluación |
| -30% plazos de ejecución (CSA) | Indicador de tiempo de ciclo/plazo de planificación antes vs después; qué procesos se automatizaron y cuánto se redujo el trabajo manual |
| -40% tiempo de preparación (BBosch) | Horas/hombre de preparación de reportes antes vs después; automatización de carga y orquestación con MWAA |
| +300 estructuras auditadas sin observaciones (BBosch) | Número de tablas/vistas/modelos/documentos revisados en auditoría externa; evidencia: definiciones, linajes, controles |
| -45% tiempo de preparación (Codelium) | Comparación de tiempo de armado de datos antes vs días después; ETL serverless Lambda+EventBridge |
| 14,6% de atrasos concentrados (Meli) | Participación del 14,6% del total de atrasos en centros/transportista identificados; aclarar que es descriptivo |
| MASE 1,647 vs 1,690 (Price) | Baseline AutoARIMA vs modelo LightGBM global en holdout temporal; menor es mejor |
| MASE -14,8% y coherencia -86,7% (M5) | Métricas contra baseline en el mismo split; reconciliación MinT |
| 1.614 / 3.049 series | Universo de series pronosticadas; aclarar granularidad producto×región×canal |
| 17 modelos / 90 tests; 322 tests; 276 mil registros | Artefactos verificables en repos/CI; muestra el conjunto real |

**Regla**: si te preguntan por una métrica y no recuerdas el número exacto del baseline, explica la metodología y el periodo; nunca improvises cifras nuevas. Es mejor decir "fue una estimación con estas condiciones" que inventar.

## 6. Consistencia entre CV y repositorio

Tu CV presenta la experiencia laboral y algunos proyectos en AWS, mientras tus repos públicos de portafolio están implementados en GCP/BigQuery o local (DuckDB). Eso es normal si adaptaste labs de portafolio a GCP para ejecutarlos gratis. Para no quedar mal en una entrevista:

- **Di siempre la fuente de verdad**: "Mi experiencia laboral en CSA, BBosch y Codelium fue con AWS (Redshift, S3, Glue, MWAA, etc.). Mis repos públicos son labs con datos públicos; algunos los implementé en BigQuery/DuckDB para ejecutarlos sin costo, y el de parking tiene el espejo AWS en Terraform, COPY, dbt-redshift y tests offline."
- **No afirmes que un repo público corrió en Redshift si solo corrió en BigQuery.** Si el entrevistador abre GitHub y ve BigQuery, pierdes credibilidad. En su lugar: "Así está en el repo; así lo llevo a Redshift y aquí está el espejo/DDL/tests".
- **Conecta ambos**: "Los patrones son los mismos: capas, cuarentena, modelo estrella, tests y KPIs; cambia el adaptador y el dialecto SQL."
- Si el CV dice que Price/KORA/publicaste gold en Redshift, prepárate para describir **cómo** (qué tablas, qué proceso, qué rol jugaste). Si fue una prueba/diseño y no producción, dilo: "lo publiqué en Redshift en un entorno de prueba, no con tráfico productivo".

## 7. Preguntas de cierre sobre tu experiencia (ensáyalas)

**Háblame de ti (90 segundos).**
"Tengo más de cinco años en analítica y BI, los últimos en AWS: diseñé pipelines y warehouses en Redshift con S3, Glue, MWAA, IAM y CloudWatch en BBosch y CSA. Mi fuerte es convertir requerimientos de negocio en modelos de datos y KPIs confiables, con calidad y trazabilidad, y entregarlos en dashboards por audiencia en Power BI, Tableau y QuickSight. También trabajo analítica avanzada en Python y GenAI con guardarraíles. Ahora busco un rol más orientado a negocio, como este en Parque Arauco, donde pueda aplicar esa base técnica a afluencia, ventas y estacionamientos."

**¿Cuál es tu mayor logro en AWS?**
"En BBosch reduje 40% el tiempo de preparación de datos con ingesta a S3, Glue, modelamiento en Redshift y orquestación en MWAA, y más de 300 estructuras quedaron listas para auditorías externas. Fue un cambio de operación completo: pasar de reportes tardíos a reportes al día siguiente con datos trazables."

**¿Por qué Data Analyst y no Data Engineer?**
"Porque lo que más disfruto es la parte donde el dato se convierte en decisión: definir el KPI con negocio, detectar el patrón y que alguien actúe. Mi background de ingeniería me da una ventaja: puedo resolver yo mismo la confiabilidad y el modelamiento que hay detrás de un dashboard."

**¿Un fracaso o aprendizaje?**
"En un modelo predictivo aprendí a validar con split temporal y no aleatorio; un número de precisión puede verse bien y no generalizar al futuro. Desde entonces defino la métrica y el holdout antes de entrenar, y documento los supuestos."

**¿Cómo difundes conocimiento al equipo?**
"Documento definiciones de KPIs y modelos en Confluence/README, dejo criterios de aceptación en Jira y hago sesiones de capacitación a usuarios para que interpreten el tablero sin depender del equipo de datos, como hice en BBosch."

## 8. Checklist específico del CV

- [ ] Puedo contar CSA, BBosch y Codelium en 60–90 segundos cada uno, con arquitectura AWS.
- [ ] Sé dibujar el flujo S3 → Glue/Catalog → Redshift → MWAA → Power BI/QuickSight.
- [ ] Sé explicar por qué usé Redshift y no solo Athena/S3; y por qué MWAA vs Step Functions.
- [ ] Sé explicar IAM y Secrets Manager en el contexto de MWAA/Glue/Redshift.
- [ ] Sé defender cada métrica: +25%, -30%, -40%, -45%, 300+ estructuras, 14,6%, MASE, 1.614/3.049 series.
- [ ] Tengo claro qué proyectos del CV son experiencia laboral y cuáles son proyectos de portafolio/repos.
- [ ] Puedo aclarar con naturalidad la diferencia entre mis repos GCP y mi experiencia AWS sin sonar contradictorio.
- [ ] Tengo una respuesta honesta para "¿lo desplegaste en producción?" cuando corresponda a labs.
