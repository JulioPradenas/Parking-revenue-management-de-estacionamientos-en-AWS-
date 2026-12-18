# Módulo 06 — Parque Arauco: retail, centros comerciales y parking

## 1. Entender el negocio

Parque Arauco opera centros comerciales (y otros activos). Un Data Analyst ahí trabaja con dos mundos que se cruzan:

- **Retail / centro comercial**: ventas de locatarios, afluencia, conversión, ticket, ocupación de locales, arriendos, eventos, marketing, experiencia del visitante.
- **Estacionamientos**: capacidad, ocupación, rotación, permanencia, tarifas, abonados, medios de pago, relación entre quien estaciona y quien compra.

La pregunta que siempre debes hacerte: **¿qué decisión mejora esta métrica?** No es solo reportar; es detectar demanda, optimizar operación (por ejemplo dotación de guardias/cajeros según flujo) y pricing.

## 2. KPIs de retail y parking (para memorizar y explicar)

| KPI | Definición / fórmula | Pregunta de negocio | Cuidado |
|---|---|---|---|
| Afluencia (footfall) | Visitas o personas contadas por sensores/cámaras en un periodo | ¿Cuándo viene la gente y por qué acceso? | Evitar doble conteo por acceso; definir visita vs persona |
| Conversión | Transacciones / afluencia (o visitantes que compran / visitantes) | ¿Estamos convirtiendo el tráfico? | Numerador y denominador deben tener el mismo grano y ventana |
| Ticket promedio | Ventas / transacciones | ¿Gastan más o vienen más? | Separar por categoría, día tipo, locatario |
| Ventas por m² | Ventas / m² arrendables (GLA) | ¿Qué locatarios/locales rinden más por espacio? | Comparar por formato/categoría; no confundir GLA con área total |
| Ventas por visitante | Ventas / afluencia | ¿Cuánto deja cada visita? | Requiere cruzar fuentes con granularidad compatible |
| Ocupación de locales | m² arrendados / m² disponibles | ¿Salud del portafolio? | Definir arrendado vs pagado |
| Dwell time | Tiempo promedio/mediana de permanencia en el mall | ¿La experiencia retiene? | Mediana suele ser mejor que promedio por outliers |
| Ocupación de parking | Espacios ocupados / capacidad por intervalo | ¿Cuándo se llena y cuánto margen queda? | Capacidad efectiva puede excluir espacios bloqueados/abonados |
| Rotación | Sesiones / espacios disponibles en el periodo | ¿Cuántos autos pasan por espacio? | Definir unidad (por espacio-día) |
| Permanencia parking | Mediana de duración de sesión (min) | ¿Hay estacionamientos largos "de abonado" u ocasionales? | Sesiones abiertas/corruptas |
| Ingreso por sesión | Ingreso total / sesiones | ¿Cuánto deja cada visita? | Separar abonados, validaciones, tarifa completa |
| Ingreso por espacio-hora | Ingreso / (espacio × hora disponible) | ¿Rentabilidad del activo? | Capacidad × horas del periodo |
| Tarifa efectiva | Ingreso / horas facturadas | ¿La tarifa aplicada coincide con la política? | Reglas por minuto/tramo, topes |
| Abonados | Número de contratos activos / capacidad | ¿Cuánta capacidad está comprometida? | Puede competir con demanda ocasional |
| Evasión / incidencias | Salidas sin pago / incidentes | Operación y fricción | Datos sensibles; cuidado legal |
| Uso parking → compra | % de sesiones con compra en el mall o ticket asociado | ¿El parking trae ventas? | Match por hora/patente anonimizada; confusión vs causalidad |

Definiciones que debes dejar cerradas con negocio: **día tipo** (laboral, fin de semana, feriado, víspera, evento), **horario comercial**, **zona** (accesos, niveles), **capacidad efectiva**, **sesión válida** (duración > 0, salida > entrada, no abierta) y **tratamiento de abonados/validaciones**.

## 3. Preguntas de negocio típicas en Parque Arauco

1. ¿Cómo varía la ocupación por zona, día de la semana y hora; cuál es la hora punta?
2. ¿Qué días/eventos generan congestión y cuándo conviene habilitar zonas adicionales o reforzar personal?
3. ¿Qué tarifa por franja maximiza ingreso sin superar una ocupación objetivo ni generar congestión?
4. ¿Cuánto aporta el parking a la visita al mall y cómo cambia por tipo de visitante?
5. ¿Qué abonados/contratos consumen capacidad en horas punta?
6. ¿Por qué bajó la conversión en un mes: menos afluencia, menor ticket o estacionalidad?
7. ¿Qué locatarios o zonas tienen mayor venta por m² y cuáles requieren acciones comerciales?
8. ¿Cómo se comporta la demanda en Navidad, Cyber, vacaciones o eventos especiales (shift-shape, no solo promedio)?

## 4. Modelo dimensional sugerido para parking + mall

### Hechos

- **`f_sesiones_parking`**: grano = una sesión de estacionamiento (1 fila por sesión).
  - Claves: `session_id`, `ds_fecha`, `sk_zona`, `sk_tarifa`, `sk_canal_pago`.
  - Medidas: `entrada_ts`, `salida_ts`, `duracion_min`, `monto_total`, `tarifa_base`, `descuento`, `es_abonado`, `validaciones`, `patente_hash` (seudonimizada).
- **`f_ocupacion_horaria`** (snapshot agregado): grano = zona × fecha × hora.
  - `espacios_capacidad`, `espacios_ocupados`, `espacios_disponibles`, `ratio_ocupacion`, `sesiones_en_hora`.
- **`f_afluencia_mall`**: grano = fecha × hora × acceso/puerta; `entradas`, `salidas`, `afluencia_neta`.
- **`f_ventas`**: grano = fecha × transacción (o locatario × fecha); `monto`, `lineas`, `conversion_flag`.
- **`f_abonados`**: grano = día × contrato; `contrato_id`, `zona`, `vigente`, `tarifa_mensual`.

### Dimensiones

- `dim_fecha` (fecha, semana, mes, trimestre, año, feriado, víspera, evento).
- `dim_calendario_comercial` (día tipo: laboral, fin de semana, feriado, Black Friday/Cyber, Navidad).
- `dim_zona` (centro comercial, zona/nivel, tipo: subterráneo/superficie, capacidad).
- `dim_tarifa` (SCD2 con `valid_from`/`valid_to`, reglas, tramos, topes).
- `dim_canal_pago`, `dim_locatario`, `dim_categoria`.
- `dim_evento` (conciertos, liquidaciones, aperturas).

### Capas (medallón)

- **Bronze**: raw tal cual desde fuente, con metadata de ingesta (`ingested_at`, `source_file`) y partición por fecha; no se transforma semánticamente.
- **Silver**: tipado, deduplicado, validado, reglas de limpieza documentadas y cuarentena para filas inválidas.
- **Gold**: modelo dimensional y marts de KPIs listos para dashboard (hechos y dimensiones con nombres de negocio).

## 5. Calidad y confiabilidad de datos (guion)

**Problemas típicos**: sesiones abiertas (auto aún no sale), duplicados por reintento de API, timestamps con desfase, patentes mal leídas, capacidad desactualizada, tarifas cambiadas sin historial, afluencia duplicada por doble sensor, feriados mal marcados, zona renombrada.

**Cómo lo aseguras**:
- Tests dbt: `not_null`, `unique`, `relationships`, `accepted_values`, rangos (`duration > 0`, `ratio entre 0 y 1`), tests singulares (conteo de sesiones solapadas por patente/zona).
- Cuarentena en silver con motivo de rechazo (`quarantine_rows` como en tus proyectos `csa-obra-bq` y `kora-logistica-bq`).
- Validación de frescura y completitud (¿llegaron datos de ayer? ¿todas las zonas?).
- Checks de reconciliación: suma de sesiones/ingresos contra sistema fuente o cierre diario.
- Documentación de supuestos y definiciones en `schema.yml`/Confluence.
- Alertas en CloudWatch/SNS cuando falla un test o baja el volumen anómalamente.
- Determinismo: seeds fijos en pruebas; datos sintéticos separados de reales.

Frase: **"sin definición de KPI y sin tests, un dashboard es una opinión con formato"**.

## 6. Dashboards y visualización (Tableau + QuickSight)

### Principios

- **Una pregunta por hoja/página**; el título dice el hallazgo o la pregunta ("Ocupación parking por zona y hora", no "Gráfico 1").
- **Jerarquía visual**: KPI cards arriba, tendencia, detalle y filtros consistentes (zona, fecha, tipo de día).
- **Elección de gráfico**: heatmap para zona × hora; línea para tendencia; barras para comparación; histograma/box para duración; mapa si hay geografía; waterfall/antes-después para variación; tabla solo cuando hay que leer valores exactos.
- **Interacción**: filtros globales que recortan todas las hojas, acciones de drill (zona → nivel → sesiones), tooltips con definición y unidad.
- **Rendimiento**: usar extracts (hyper) o agregados gold; no conectar el dashboard a tablas crudas enormes; limitar hojas y filtros costosos; considerar materialized views en Redshift.
- **Gobierno**: permisos, certificación de fuentes, versión del workbook, documentación de campos calculados y linaje.

### Tablero sugerido "Operación y Revenue Parking" (5–6 hojas)

1. **Resumen ejecutivo**: ocupación promedio, sesiones, ingreso, ticket promedio, % abonados; comparación vs periodo anterior.
2. **Heatmap zona × hora**: identifica picos/valles y zonas saturadas.
3. **Tendencia diaria/semanal**: ocupación e ingreso con líneas de festivos/eventos.
4. **Duración y rotación**: mediana/p90 de permanencia y rotación por zona.
5. **Tarifa efectiva y escenarios**: ingreso esperado vs ocupación esperada por escenario de tarifa (tu tabla `price_scenarios`).
6. **Calidad de datos / operación**: sesiones abiertas, anomalías, frescura del dato (opcional para operaciones).

### Tableau vs QuickSight

- **Tableau**: pedido en la oferta; excelente exploración, mapas, storytelling y comunidad; en AWS puede correr Tableau Server/Cloud sobre EC2/Containers, o Tableau Public/Desktop con extractos. No es servicio AWS nativo.
- **QuickSight**: BI serverless nativo de AWS, pago por usuario/sesión, integración con Redshift/Athena/S3, **SPICE** (motor en memoria) y **Q** para preguntas en lenguaje natural. Ideal si el cliente quiere todo dentro de AWS con IAM/RLS.
- **Frase**: "La capa visual es independiente del warehouse; si ya usan Tableau me conecto a Redshift/Athena con un extract; si prefieren BI nativo AWS, QuickSight con SPICE y RLS."

## 7. Levantamiento de requerimientos (framework de 6 preguntas)

1. **Decisión**: ¿qué decisión o acción se tomará y quién es el dueño?
2. **Pregunta y métrica**: definición exacta del KPI (fórmula, granularidad, filtros, unidades).
3. **Hoy vs objetivo**: cómo lo resuelven hoy, qué dolor tiene, qué ganarían.
4. **Datos**: fuentes, dueño, frecuencia, calidad, identificadores.
5. **Restricciones**: legales (Ley 20.967), operativas, capacidad, campañas.
6. **Entrega y éxito**: dashboard, alerta, modelo, reporte; cómo se valida que sirve.

**Plantilla**: Problema → Decisión → KPIs → Alcance/No alcance → Fuentes → Supuestos → Criterios de aceptación.

**Ejemplo aplicado (parking)**: "La gerencia quiere definir tarifas por franja para Navidad. Decisión: política tarifaria por zona/hora. KPI: ingreso por espacio-hora y ocupación objetivo ≥ X%. Datos: sesiones 24 meses, tarifas históricas, calendario y eventos. Supuesto: elasticidad inicial por literatura/escenarios; restricción: Ley 20.967 y que no colapse el estacionamiento. Entrega: escenarios en Tableau y recomendación por zona/franja. Éxito: validar ingreso y ocupación en piloto."

## 8. Metodologías ágiles, Jira y Confluence

- **Backlog** con épicas → historias → subtareas; cada historia tiene **criterios de aceptación verificables** (no "hacer dashboard", sino "el KPI X está visible por zona y mes, con definición documentada y test de calidad").
- **Sprints** (1–2 semanas), planning, daily, review/demo al negocio y retro. El analista muestra el dashboard o hallazgo en la review, no solo código.
- **Jira**: tickets con contexto, definición de terminado (DoD), vincula hallazgos y bloqueos; tablero visible; estimación por equipo.
- **Confluence**: diccionario de KPIs, definición de fuentes, decisiones y actas; una página por KPI o pipeline; documentación viva.
- **Git**: commits por tarea/hito (como en tus repos), ramas y PR para cambios de SQL/dbt; CI que corre tests.
- **Frase**: "Trabajo con historias pequeñas con criterios de aceptación, valido con el usuario a mitad de sprint y documento definiciones en Confluence para que el conocimiento no quede en la cabeza del analista."

## 9. Preguntas frecuentes de negocio

**¿Cómo priorizarías requerimientos?**
"Impacto en una decisión con dueño claro × esfuerzo × calidad/disponibilidad del dato. Primero entregables que desbloquean una acción concreta (por ejemplo tarifa, dotación, alerta), con entregas incrementales y validación con negocio."

**¿Cómo explicas una métrica mal definida?**
"Con ejemplo numérico y mostrando la diferencia: promedio de porcentajes vs suma/suma, o visitas vs transacciones. Propongo una única definición con fórmula y fuente, la documento y la valido con el dueño."

**¿Cómo equilibras autoestima del negocio con datos que contradicen su percepción?**
"Primero entiendo la definición que usa negocio y reviso la calidad del dato; luego muestro la comparación con el detalle de la fuente y los supuestos, y proponemos medir la diferencia. No gano discutiendo, alineo definiciones."

**¿Qué hay que entender de la Ley 20.967?**
"Es la ley chilena que regula estacionamientos (tarifas, horas gratuitas, condiciones); en el modelo de pricing la uso como restricción de escenarios de tarifa, no como asesoría legal. Verifico las reglas vigentes con el área legal/comercial y las parametrizo como reglas en el modelo."
