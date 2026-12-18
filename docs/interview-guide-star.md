# Guía corta de entrevista — Data Analyst (STAR + levantamiento de requerimientos)

Basada en tus habilidades (SQL, Python, datos, BI/Tableau, cloud, IA generativa) y en el proyecto de parking como ejemplo de negocio. Ajusta años/empresas por tu experiencia real.

## 1. Cómo vender tu perfil en 3 ideas
- **Traductores negocio → datos → decisión:** no solo sacas consultas; entiendes la pregunta de negocio, defines KPIs y entregas una visual o escenario accionable.
- **Stack analítico completo:** SQL avanzado, Python/pandas, modelado por capas (bronze/silver/gold), dbt, calidad de datos, Tableau, BigQuery y espejo AWS/Redshift.
- **IA con criterio:** usas Gemini para acelerar acceso a datos con guardarraíles y evaluación; no delegas decisiones al modelo.

## 2. Respuestas STAR (1 minuto cada una)

### STAR 1 — Levantamiento de requerimientos y traducción a solución
- **Situación:** negocio plantea una pregunta amplia: "qué tarifa por zona, día y franja maximiza ingreso sin vaciar el estacionamiento", con restricciones como la Ley 20.967 y un negocio de parking con demanda variable.
- **Tarea:** convertir esa pregunta en un requerimiento analítico concreto sin tener aún los datos privados del operador.
- **Acción:** descompuse la pregunta en sub-preguntas (¿dónde hay demanda?, ¿cómo varía por hora?, ¿cuánto ingreso por sesión?, ¿qué trade-off precio-ocupación?), definí KPIs (ocupación, ingreso, duración, rotación, elasticidad), acordé alcance y supuestos (datos públicos proxy, USD, elasticidad supuesta) y prioricé entregables: pipeline → forecast → escenarios → dashboard.
- **Resultado:** un MVP reproducible con dashboard y documentación de decisiones/limitaciones, listo para conectar datos reales de negocio.
- **Cubre:** levantamiento de requerimientos, comunicación con negocio, pensamiento crítico.

### STAR 2 — Dashboard para decisión (Tableau)
- **Situación:** la pregunta de pricing necesitaba una vista que negocio pudiera explorar sin saber SQL.
- **Tarea:** diseñar un dashboard que respondiera demanda, pronóstico y trade-off tarifario.
- **Acción:** construí 6 hojas en Tableau Public (heatmap zona-hora, tendencia horaria, forecast p50, escenarios de tarifa, ingresos y duración por barrio), elegí gráfico según pregunta, definí títulos, campos calculados y layout fijo; documenté cómo usarlo.
- **Resultado:** dashboard publicado y comprensible para perfiles no técnicos; cada hoja responde una pregunta de negocio.
- **Cubre:** visualización, Tableau, orientación a resultados, comunicación.

### STAR 3 — Calidad y confiabilidad de datos
- **Situación:** los datos de transacciones pueden traer sesiones inválidas, duplicados o fechas mal tipadas.
- **Tarea:** asegurar consistencia antes de calcular KPIs.
- **Acción:** limpié sesiones (duración > 0, revenue >= 0, join por `post_id`), definí tests dbt (`not_null`, `unique`), selección determinística con seed 42 y separación por capas; dejé tests Python con mocks y guardarraíles.
- **Resultado:** `dbt build` con 31 PASS / 0 error y pipeline verificable sin credenciales.
- **Cubre:** calidad, consistencia, SQL/dbt, documentación.

### STAR 4 — Procesamiento, nube y eficiencia
- **Situación:** la fuente Socrata de Seattle tiene observaciones por minuto y descargar todo excedía tiempo y volumen.
- **Tarea:** construir un flujo reproducible y económico.
- **Acción:** seleccioné muestra estratificada (30 días × 10 blockfaces; 6 meses × 150 parquímetros), guardé Parquet, cargué por lotes a BigQuery Sandbox en capas y dejé espejo AWS con S3 + Redshift Serverless + `COPY`, Terraform e IAM.
- **Resultado:** ~19,6 MB en BigQuery, costo cero, consultas SQL/dbt rápidas y arquitectura portable a AWS.
- **Cubre:** SQL, cloud, eficiencia, AWS/Redshift, pensamiento de costos.

### STAR 5 — IA generativa con guardarraíles
- **Situación:** usuarios de negocio querían consultar KPIs sin depender de SQL manual, pero un LLM puede generar SQL inseguro o incorrecto.
- **Tarea:** habilitar preguntas en lenguaje natural con control de riesgos.
- **Acción:** implementé capa Gemini text-to-SQL solo sobre tablas gold, con validación de solo lectura (SELECT/WITH, sin DML/DDL, sin múltiples sentencias ni comentarios, `LIMIT 1000`), ejecución acotada y evaluación de 20 preguntas; documenté resultados y límites.
- **Resultado:** 13/20 consultas pasaron guardarraíl y 12 se ejecutaron OK (las fallas restantes fueron cuota/503 y ajustes de dialecto); la capa queda como apoyo, no como decisión automática.
- **Cubre:** IA generativa, gestión de riesgo, honestidad técnica.

### STAR 6 — Trabajo ágil y colaboración (completar con tu experiencia real)
- **Situación:** proyecto con entregables incrementales y necesidad de dejar decisiones trazables.
- **Tarea:** organizar trabajo y documentación para poder iterar y explicar.
- **Acción:** dividí en tareas con commits por hito, README + docs de diseño, operación y limitaciones; criterios de aceptación verificables con tests. En equipo lo mapearía a historias en Jira y documentación en Confluence.
- **Resultado:** repo reproducible, checklist de aceptación y guía para futuras iteraciones.
- **Cubre:** agilidad, Jira/Confluence, autonomía y colaboración.

## 3. Framework de levantamiento de requerimientos (6 preguntas)
1. **Decisión:** ¿qué decisión tomará negocio con este análisis y quién es el dueño?
2. **Pregunta y métrica:** ¿qué pregunta exacta responde y cómo se define el KPI? (fórmula, granularidad, filtros)
3. **Hoy vs objetivo:** ¿cómo lo hacen actualmente y qué dolor resuelve?
4. **Datos:** ¿qué fuentes existen, quién es el dueño, con qué frecuencia y calidad?
5. **Restricciones:** ¿reglas legales, operativas, de capacidad o de negocio? (ej. Ley 20.967, espacios, abonados)
6. **Entrega y éxito:** ¿dashboard, reporte, alerta o modelo? ¿cómo se valida que sirve?

**Plantilla breve de requerimiento:** Problema → Decisión → KPIs/definiciones → Alcance/No alcance → Fuentes → Supuestos → Criterios de aceptación.

**Traducción práctica:** Pregunta de negocio → métrica → tabla/consulta → visual → acción esperada.

## 4. Preguntas técnicas frecuentes (respuesta corta)
| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo usas SQL avanzado? | CTEs, joins, agregaciones, funciones de fecha, calidad; window functions para ranking/dedup/acumulados; optimizo filtrando temprano y midiendo bytes |
| ¿Cómo modelas datos? | Capas bronze/silver/gold: crudo conformado, limpio/tipado, marts de negocio; contratos y tests en dbt |
| ¿Cómo eliges un gráfico? | Según la pregunta: heatmap para zona×hora, línea para tendencia, barras para comparación, histograma/barras para duración |
| ¿Cómo aseguras calidad? | Validaciones de negocio, tests `not_null/unique`, revisión de duplicados/nulos, documentación de supuestos |
| ¿Cómo traduces a AWS/Redshift? | S3 para raw, IAM role + COPY a Redshift, dbt-redshift, Terraform y Budgets; separo lógica portable de adaptadores |
| ¿Qué riesgo tiene Gemini? | SQL inventado o peligroso → guardarraíles de solo lectura, límite de filas/bytes, evaluación y revisión humana |
| ¿Qué es P50? | Mediana pronosticada de ocupación; p10–p90 es el rango de incertidumbre (~80%) |
| ¿Cómo priorizarías? | Impacto en decisión × esfuerzo × calidad de datos; entregas incrementales y validación con negocio |

## 5. Limitaciones para mencionar con transparencia
- Seattle/SF son datos públicos proxy, no Parque Arauco; montos en USD.
- La elasticidad es escenario supuesto, no causalidad.
- El escenario actual maximiza ingreso esperado pero aún no incorpora piso de ocupación ni abonados; la tabla ya muestra `expected_occupancy` para agregar esa restricción.
- El dashboard usa hora del día; día/tipo de día está en `dim_calendar` pero no explotado en todas las vistas.
- Redshift/AWS está espejado y validado offline; no se encendió para evitar costos.

## 6. Preguntas para hacer al entrevistador
- ¿Cuál es el principal problema de negocio que esperan resolver con datos en los primeros 3–6 meses?
- ¿Cómo se levantan hoy los requerimientos y quiénes son los usuarios de los dashboards?
- ¿Qué parte del stack AWS/Redshift/Gemini está operativa y cuáles son los próximos hitos?
- ¿Cómo miden éxito de un Data Analyst y cómo trabajan Jira/Confluence y los sprints?
