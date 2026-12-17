# Parking Revenue Management MVP en AWS — Diseño

**Fecha:** 2026-12-17  
**Estado:** Aprobado por Julio (alcance MVP de datos mínimos)  
**Repositorio:** `parking-revenue-aws`  
**Idea original:** [Parking: revenue management de estacionamientos en AWS](https://app.notion.com/p/43908db507c28174af17e5f4a57a9931)

## 1. Propósito

Construir un MVP de revenue management de estacionamientos que demuestre, en AWS y con datos públicos, un flujo completo desde la ingesta hasta decisiones de precio: pronóstico probabilístico de ocupación, modelo de ingresos, escenarios tarifarios compatibles con la Ley 20.967 y visualización.

El proyecto original apunta a una oferta de Data Analyst con AWS, Redshift, dbt, Gemini y Tableau. Este MVP prioriza evidencia demostrable y ejecutable sobre volumen histórico masivo.

## 2. Objetivos

- Ingerir una muestra representativa de Seattle Paid Parking Occupancy y SFMTA Meter Transactions.
- Guardar detalle en S3/Parquet y cargar en Redshift Serverless solo lo necesario.
- Implementar bronze/silver/gold con dbt-redshift, tests de calidad y cuarentena.
- Producir pronóstico probabilístico por zona-hora con backtesting temporal.
- Simular tarifas por zona/franja bajo reglas de la Ley 20.967 con supuestos de elasticidad explícitos.
- Añadir text-to-SQL con Gemini sobre gold views, con guardarraíles y evaluación acotada.
- Exportar marts para Tableau Public y documentar arquitectura, datos, costos y límites.

## 3. No objetivos y anti-objetivos

- No cargar los ~892 millones de filas históricas completas ni hacer warehouse a nivel minuto.
- No afirmar causalidad en elasticidad sin variación histórica de tarifas que la identifique.
- No usar datos privados chilenos ni presentar Seattle/SF como datos de Parque Arauco u otro operador real.
- No usar MWAA, SageMaker, Redshift ML, QuickSight ni Tableau Cloud pagado en la ruta crítica.
- No dejar recursos AWS encendidos 24/7 ni exponer la cuenta a cargos no controlados.
- No almacenar credenciales, tokens ni datos personales en el repositorio.
- No prometer cumplimiento legal automático: la Ley 20.967 se modela como restricción de escenarios, no como asesoría legal.

## 4. Restricciones y reglas

- **Presupuesto:** cuenta AWS nueva/elegible en Free plan (hasta US$200 de créditos por 6 meses) y crédito Redshift Serverless (US$300 por 90 días) cuando aplique. No hay Redshift gratuito permanente.
- **Duración:** 3–4 semanas a ~10 h/semana (~30–40 h).
- **Datos:** públicos; detalle por minuto en S3; Redshift contiene agregados y marts.
- **Costo:** Redshift solo en sesiones; AWS Budgets, límites RPU-horas y teardown documentado.
- **Lenguaje:** Python 3.11/3.12, SQL, dbt-redshift; sin dependencias pagadas obligatorias.
- **Reproducibilidad:** seeds fijos, tests offline sin credenciales, configuración por variables de entorno.
- **Idioma:** documentación en español; identificadores de código en inglés snake_case.

## 5. Enfoques considerados

### A. Alcance completo del Notion (no elegido)
Cargar todos los años, usar MWAA/SageMaker/Tableau Cloud y elasticidad causal. Posible con presupuesto y más tiempo, pero no viable en 6–8 semanas con créditos gratuitos y ~10 h/semana; la identificación causal no está respaldada por los datos actuales.

### B. MVP AWS-native con datos mínimos (elegido)
Muestra estratificada, detalle en S3, agregados en Redshift, dbt, forecast LightGBM, escenarios de precio, Gemini acotado y Tableau Public. Prioriza flujo real y demostrable dentro de créditos.

### C. Alternativa local con PostgreSQL/DuckDB (no elegida)
Gratuita y rápida, pero no demuestra AWS, Redshift, IAM, Terraform ni S3→COPY.

## 6. Corte de datos

| Fuente | Corte mínimo | Destino principal | Uso |
|---|---|---|---|
| Seattle Paid Parking Occupancy (`7c2e-uany`) | Últimos ~90 días disponibles; 30–40 blockfaces en 4–5 áreas tarifarias | S3 Parquet; agregado horario a Redshift | Pronóstico zona-hora y ocupación |
| SFMTA Meter Transactions (`imvp-dq3v`) + inventario `8vzz-qzz9` | Últimos ~6 meses; ~100–150 parquímetros en 4–5 barrios; join por `post_id` | S3 Parquet → Redshift silver/gold | Revenue, duración, rotación y precios |
| Tarifas SDOT/DataSF | Tarifas vigentes; snapshots históricos si se encuentran | Tabla de referencia versionada | Escenarios; no causalidad sin historial |

Volumen objetivo: S3 raw < 1–2 GB Parquet; Redshift < 1–2 millones de filas. Tamaños exactos se validan en la ingesta; si se superan, se reduce ventana o muestra.

## 7. Arquitectura

```mermaid
flowchart LR
  A[Socrata API filtrada] --> B[Python ingesta local/Fargate]
  B --> C[S3 Parquet raw particionado]
  C --> D[Redshift Serverless COPY]
  D --> E[dbt-redshift: stg/silver/gold]
  E --> F[LightGBM cuantílico: forecast]
  F --> G[OR-Tools / escenarios tarifarios Ley 20.967]
  E --> H[Gemini text-to-SQL y resumen]
  E --> I[Tableau Public / extractos CSV]
  E --> J[EventBridge + Step Functions opcional]
```

- **Ingesta:** Python local o ECS Fargate; Lambda solo para incrementos pequeños. Descarga SoQL filtrado, paginación/reintentos, conversión a Parquet, subida a S3.
- **Warehouse:** Redshift Serverless con schemas `bronze_parking`, `silver_parking`, `gold_parking`; `COPY` desde S3 con IAM role.
- **Transformación:** dbt-redshift; staging, intermediate, marts; tests dbt; `quarantine_rows`.
- **ML:** LightGBM global con pérdida cuantílica (p10/p50/p90), backtesting temporal de últimos 14 días; corre en Python local/Fargate y guarda predicciones en Redshift.
- **Pricing:** panel zona×hora×tarifa con elasticidad observacional/escenario; OR-Tools o búsqueda acotada; reglas de cobro parametrizadas; sin claims causales.
- **Gemini:** gold views con rol read-only, SQL validado (solo SELECT, límite de filas, EXPLAIN); evaluación 20–50 preguntas; resumen semanal con métricas calculadas. Gemini es externo a AWS; Bedrock sería alternativa opcional fuera del MVP.
- **Visualización:** extractos CSV/Hyper de gold para Tableau Public o Tableau Desktop si hay licencia.
- **Orquestación:** Makefile y scripts Python; Step Functions/EventBridge opcional; sin MWAA.

## 8. Capas de datos

- **Bronze:** crudos conformados al contrato, columnas mínimas y metadatos de ingesta; S3 Parquet y muestra en Redshift si aplica.
- **Silver:** ocupación horaria por zona/blockface; sesiones y transacciones limpias con duración, revenue, zona y flags de calidad; filas inválidas en `quarantine_rows`.
- **Gold:** `dim_calendar`, `dim_zone`, `f_occupancy_hourly`, `f_sf_sessions`, `occupancy_forecast`, `price_scenarios`; vistas para Gemini y Tableau.

## 9. Pronóstico, elasticidad y tarifas

- **Forecast:** target ocupación horaria; calendario, zona, rezagos y medias móviles; split temporal sin shuffle; métricas MAE, pinball loss y cobertura.
- **Elasticidad:** sin historial confiable de tarifas (Seattle vacío; SF 2014), se reporta elasticidad observacional/escenarios con supuestos explícitos y sensibilidad; no se afirma causalidad.
- **Ley 20.967:** modalidades por minuto efectivo o tramos (mínimo inicial 30 min e incrementos >=10 min, sin redondear al alza) como reglas parametrizadas; validar texto legal antes de uso real. Optimizador maximiza ingreso esperado sujeto a reglas y ocupación.
- **USD:** no convertir a CLP como si fueran datos reales; escenarios legales ilustrativos.

## 10. Gemini y Tableau

- **Gemini:** opcional si `GEMINI_API_KEY` existe; sin clave pipeline y tests funcionan con mocks. Guardarraíles en `text_to_sql.py`.
- **Tableau:** `export_tableau.py` genera CSV/Hyper de gold; dashboard y guía en `docs/tableau-guide.md`. Sin credenciales Tableau en repo.

## 11. Costos y free tier

- Cuenta Free plan nueva/elegible; no asumir créditos si la cuenta ya existe.
- Redshift Serverless solo durante sesiones; AWS Budgets, alertas, límite RPU-horas y teardown.
- No MWAA, SageMaker ni QuickSight; no trabajos Glue grandes.
- No se garantiza costo cero absoluto: documentar consumo y detener recursos.

## 12. Cronograma y aceptación

| Semana | Entregable |
|---|---|
| 1 | Configuración, extracción de muestra, S3, modelo dbt, tests |
| 2 | Pronóstico probabilístico, escenarios de tarifa, Gemini |
| 3 | Tableau, README, diagrama, costos y demo |
| 4 (opcional) | Evaluación, pulido y stretch goals |

**Aceptación:** `pytest` verde; pipeline de muestra ejecutable en local sin credenciales obligatorias; deploy AWS documentado y validado cuando haya credenciales; marts exportables; README con arquitectura, límites y costos.

## 13. Notas para el builder

- Verificar columnas y disponibilidad reales de Socrata antes de fijar el contrato (blockface/tiempo/tarifa).
- Selección determinística de blockfaces/parquímetros con seed 42.
- Tests offline con mocks/fixtures; integración AWS opt-in.
- Cualquier ampliación (más historia, MWAA, SageMaker, causalidad) requiere reevaluar costo y tiempo.
