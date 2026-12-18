# Módulo 09 — Simulacros, pizarra y checklist final

## 1. Ejercicio de pizarra 1 — Plataforma de datos de un mall + parking en AWS

**Consigna:** "Diseña en pizarra la plataforma de datos para Parque Arauco que integre ventas, afluencia y estacionamientos, con dashboards para gerencia y operaciones, y una capa de IA generativa. Explica costos y seguridad."

**Respuesta esperada (35–45 min):**

1. **Preguntas primero**: ¿quién decide? ¿frescura requerida (batch diario u operación en vivo)? ¿fuentes (POS, ERP, sensores, parquímetros, abonados)? ¿restricciones legales y de PII (patentes)? ¿volumen y retención?
2. **Arquitectura**:
   - Ingesta batch (DMS/AppFlow/Python Fargate) y streaming si hay operación en vivo (Kinesis/Firehose).
   - S3 raw (Parquet, partición fecha, cifrado KMS, lifecycle).
   - Glue Catalog + Lake Formation; Athena para exploración.
   - Redshift Serverless bronze → dbt-redshift silver gold; materialized views para dashboards.
   - QuickSight/Tableau; RLS por centro/rol.
   - Step Functions o MWAA; EventBridge Scheduler; CloudWatch, CloudTrail, SNS, Budgets.
   - Bedrock Knowledge Bases + Guardrails para RAG/text-to-SQL sobre gold con rol de solo lectura.
3. **Modelo**: f_sesiones_parking, f_ocupacion_horaria, f_afluencia, f_ventas, dim_zona, dim_fecha/calendario comercial, dim_tarifa SCD2, dim_locatario.
4. **Calidad**: tests dbt, cuarentena, reconciliación, frescura, alertas.
5. **Seguridad**: IAM mínimo, roles, Secrets Manager, VPC privada, KMS, Macie, RLS, masking de patentes.
6. **Costos**: RPU-hora, lifecycle, presupuesto, etiquetas, teardown en dev.
7. **Tradeoffs**: por qué Redshift y no solo Athena; por qué QuickSight o Tableau; por qué empezar batch y no streaming completo.

**Errores que te restan puntos**: empezar dibujando servicios sin preguntar por el negocio; poner Redshift expuesto a internet; olvidar IAM en COPY; no mencionar calidad/costos; proponer IA generativa decidiendo tarifas.

## 2. Ejercicio de pizarra 2 — Dashboard de parking para gerencia

**Consigna:** "Tienes sesiones de estacionamiento por 24 meses, tarifas, capacidad por zona y calendario. Diseña el modelo y un dashboard para responder si conviene cambiar tarifas en Navidad."

**Guion:**
- Aclarar decisión: política tarifaria por zona y franja durante campaña; restricción de ocupación y ley.
- Modelo: hechos y dimensiones; grano de sesión y ocupación horaria; SCD2 en tarifas.
- Métricas: ingreso por espacio-hora, ocupación, rotación, permanencia, tarifa efectiva, ingreso/sesión; comparación año anterior y escenarios.
- Visual: resumen ejecutivo, heatmap zona × hora, tendencia con festivos, escenarios precio-ocupación-ingresos, tabla de recomendación por zona/franja.
- Validación: backtest temporal, elasticidad como supuesto, no causal; piloto con ocupación mínima.

## 3. Ejercicio de pizarra 3 — Pipeline con GenAI seguro

**Consigna:** "El gerente comercial quiere preguntar en lenguaje natural '¿cuánto cayó el ingreso por zona los lunes de noviembre?' y obtener respuesta. Diseña la solución en AWS explicando riesgos."

**Guion:**
- Flujo: pregunta → autenticación SSO → Bedrock (Converse) con esquema de gold en el prompt → SQL propuesto → validador (sqlglot: solo SELECT/WITH, sin DDL/DML, sin comentarios ni múltiples sentencias, allowlist de tablas, `LIMIT`) → ejecución con Redshift Data API usando rol de solo lectura → resultado limitado → modelo redacta respuesta con la cifra y la definición de la métrica.
- Guardrails: Bedrock Guardrails (PII, temas), RLS para permisos por usuario, timeout y límite de filas, logging en CloudWatch/CloudTrail, evaluación con set dorado, revisión humana.
- Costos: tokens, límite de uso, cache de respuestas frecuentes.
- Métricas: ejecución correcta, precisión vs set dorado, tiempo ahorrado, costo/pregunta, latencia.

## 4. Simulacro de entrevista de 30 minutos

Practica en voz alta con cronómetro:

1. **2 min**: preséntate y explica tu perfil (GCP → AWS).
2. **3 min**: explica el MVP de parking end-to-end.
3. **5 min**: profundiza en Redshift (arquitectura, DISTKEY/SORTKEY, COPY, IAM, tuning).
4. **5 min**: SQL en pizarra: dedup + ventas mensuales con YoY + percentiles.
5. **4 min**: Parque Arauco: KPIs de parking, modelo dimensional, calidad y dashboard.
6. **4 min**: GenAI: Gemini/Bedrock, guardarraíles y evaluación; cómo lo usarías en el rol.
7. **3 min**: costos, seguridad y operación.
8. **2 min**: tu portafolio: elige 2 proyectos y tradúcelos a AWS.
9. **2 min**: tus preguntas para el entrevistador.

**Autoevaluación (1–5)**: claridad del negocio, precisión técnica, ejemplos concretos, honestidad sobre lo no desplegado, orden y tiempo. Si algo queda en 3 o menos, repásalo en `08`.

## 5. Preguntas que debes hacer al entrevistador

- ¿Cómo se define el éxito del rol en los primeros 3–6 meses y qué decisiones serán mejores por tener este rol?
- ¿Qué dashboards y KPIs son prioritarios hoy, quién los consume y con qué frecuencia se usan?
- ¿Qué parte del stack AWS/Redshift está operativa y qué se viene (nuevas fuentes, streaming, migración)?
- ¿Cómo se levantan requerimientos y cómo se prioriza entre negocios/centros comerciales?
- ¿Cómo trabajan con Jira/Confluence y qué ceremonias ágiles tienen?
- ¿Cómo usan IA generativa hoy y qué restricciones de gobierno aplican?
- ¿Qué equipo y qué perfiles me acompañarían (ingeniería de datos, BI, negocio)?

## 6. Frases de cierre que debes tener fluidas

- "Separo la lógica portable de los adaptadores de plataforma: la ingesta, dbt, contratos, forecast y guardarraíles son los mismos; cambia el almacenamiento y el dialecto."
- "En GCP ejecuté el flujo completo con costo cero; en AWS lo espejé con Terraform, S3, IAM, `COPY` y dbt-redshift, validado offline, y sé cómo encenderlo y apagarlo."
- "No reporto solo métricas: parto de la decisión de negocio, defino el KPI, cuido la calidad y termino en una acción concreta."
- "El LLM no decide ni escribe en la base: traduce preguntas a consultas de solo lectura con guardarraíles, permisos y evaluación."
- "En costos, primero mido y etiqueto, luego optimizo formato, particiones, vida útil y capacidad; y todo recurso temporal tiene teardown."
- "Los datos públicos de Seattle y San Francisco son proxy para demostrar método, no son datos de Parque Arauco; con datos reales recién ahí valido supuestos."

## 7. Checklist final antes de la entrevista

- [ ] Puedo explicar en 2 minutos el MVP de parking sin leer.
- [ ] Dibujo de memoria S3 → COPY (IAM role) → Redshift bronze → dbt-redshift silver/gold → Tableau/QuickSight.
- [ ] Sé explicar Redshift: leader/compute, slices, DISTKEY/SORTKEY, COPY, Spectrum, Serverless vs provisionado.
- [ ] Sé escribir y explicar `ROW_NUMBER`, `LAG`, acumulado, percentiles y un MERGE.
- [ ] Sé las diferencias SQL BigQuery↔Redshift con al menos 6 ejemplos.
- [ ] Sé explicar IAM: rol asumido por Redshift, trust policy, mínimo privilegio, Secrets Manager, KMS, CloudTrail.
- [ ] Tengo claro cuándo usar Glue, Step Functions, MWAA, Lambda, Fargate, Kinesis, SQS/DLQ.
- [ ] Puedo comparar costos BigQuery vs Redshift Serverless y cómo controlarlos.
- [ ] Sé explicar Bedrock, Guardrails, Knowledge Bases y text-to-SQL seguro; sé compararlo con Gemini.
- [ ] Tengo 8 KPIs de parking/retail y un modelo dimensional en la cabeza.
- [ ] Puedo hablar de calidad: tests dbt, cuarentena, reconciliación, frescura, RLS/masking.
- [ ] Traduzco a AWS al menos 4 proyectos del portafolio: parking, batch ELT, streaming, agentes/RAG.
- [ ] Tengo 3 historias STAR listas (calidad, dashboard/negocio, IA con guardarraíles).
- [ ] Soy honesto: GCP ejecutado, AWS espejado y validado offline, no desplegado por costos.
- [ ] Tengo preparadas 5 preguntas para el entrevistador.
- [ ] Descansé y revisé el checklist de conexión/ubicación si la entrevista es remota o híbrida.
