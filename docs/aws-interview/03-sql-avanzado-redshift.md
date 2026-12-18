# Módulo 03 — SQL avanzado en Redshift (y migración desde BigQuery)

## 1. Qué se espera de "SQL avanzado" en una entrevista

No es memorizar sintaxis rara: es demostrar que resuelves preguntas de negocio con:
- **CTEs** para legibilidad y reutilización.
- **Window functions** para ranking, deduplicación, acumulados, variaciones y comparaciones sin autojoin.
- **Agregaciones condicionales** (`SUM(CASE WHEN ...)`) para pivotes y tasas.
- **Manejo correcto de NULL**, duplicados y granularidad.
- **Optimización** aware del motor (filtrar temprano, particiones/sort keys, evitar `SELECT *`, medir y explicar el plan).

Frase guía: "primero armo el grano correcto y las CTEs, después recién optimizo".

## 2. Equivalencias BigQuery ↔ Redshift (dialecto)

| Necesidad | BigQuery | Redshift |
|---|---|---|
| Truncar fecha | `TIMESTAMP_TRUNC(ts, HOUR)` / `DATE_TRUNC(date, MONTH)` | `DATE_TRUNC('hour', ts)` / `DATE_TRUNC('month', fecha)` |
| Diferencia de fechas | `TIMESTAMP_DIFF(a, b, SECOND)` / `DATE_DIFF(a, b, DAY)` | `DATEDIFF(second, b, a)` / `DATEDIFF(day, b, a)`; argumentos en orden `part, start, end` |
| Sumar intervalo | `DATE_ADD(d, INTERVAL 7 DAY)` | `DATEADD(day, 7, d)` |
| División segura | `SAFE_DIVIDE(a, b)` | `a / NULLIF(b, 0)` (o `CASE WHEN b = 0 THEN NULL ELSE a / b END`) |
| Limitar decimales | `ROUND(x, 2)` | `ROUND(x, 2)` o `CAST(x AS DECIMAL(12,2))` |
| Rango de fechas / calendario | `GENERATE_DATE_ARRAY(inicio, fin)` | `WITH RECURSIVE` o tabla calendario; `GENERATE_SERIES` para enteros (según versión) |
| Desanidar arrays | `UNNEST(arr)` | `SUPER` + PartiQL (`UNNEST` con sintaxis propia) o columnas separadas |
| Primer valor no nulo de grupo | `ANY_VALUE(x)` | `MIN(x)`/`MAX(x)` según tipo o `DISTINCT ON` (si aplica) |
| Semi-estructurado | `JSON`/`STRUCT` | tipo `SUPER` con PartiQL |
| Sacar nulo antes de comparar | `COALESCE` | `COALESCE` / `NVL` / `NVL2` / `DECODE` |
| String split | `SPLIT(x, ',')[SAFE_OFFSET(0)]` | `SPLIT_PART(x, ',', 1)` |
| Concatenar | `CONCAT(a,b)` o `a || b` | `a || b` o `CONCAT` |
| Fecha actual | `CURRENT_TIMESTAMP()` | `GETDATE()` / `SYSDATE` / `CURRENT_DATE` |
| Tabla de fechas | `GENERATE_DATE_ARRAY` + `UNNEST` | `WITH RECURSIVE` o `dim_calendar` preconstruida |
| Cuantiles | `APPROX_QUANTILES(x, 100)` | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x)` (exacto) o `APPROXIMATE PERCENTILE_DISC` |
| Distinct aproximado | `APPROX_COUNT_DISTINCT` | `APPROXIMATE COUNT(DISTINCT x)` |
| Muestreo | `TABLESAMPLE SYSTEM (10 PERCENT)` | `ORDER BY RANDOM() LIMIT n` (caro en tablas grandes) o `TABLESAMPLE` según soporte |
| Claves físicas | `PARTITION BY` + `CLUSTER BY` en DDL | `DISTSTYLE`/`DISTKEY` + `SORTKEY` + `ANALYZE` |

## 3. Patrones SQL que debes saber escribir a mano

### 3.1 Deduplicación con ROW_NUMBER

Problema típico en tu proyecto: transacciones repetidas por reintentos de la API o webhooks duplicados.

```sql
WITH ranked AS (
    SELECT
        t.*,
        ROW_NUMBER() OVER (
            PARTITION BY transaction_id
            ORDER BY updated_at DESC, ingested_at DESC
        ) AS rn
    FROM silver_parking.sf_transactions
)
SELECT *
FROM ranked
WHERE rn = 1;
```

En Redshift, para eliminar duplicados reales de una tabla:
```sql
DELETE FROM silver_parking.sf_transactions
USING (
    SELECT transaction_id, MAX(updated_at) AS keep_updated_at
    FROM silver_parking.sf_transactions
    GROUP BY transaction_id
    HAVING COUNT(*) > 1
) dup
WHERE sf_transactions.transaction_id = dup.transaction_id;
-- seguido de INSERT del deduplicado o mejor: tabla staging + MERGE
```

### 3.2 Ranking: top-N por grupo

"Los 3 blockfaces con mayor ocupación promedio por zona y mes":

```sql
WITH agg AS (
    SELECT
        zone_id,
        DATE_TRUNC('month', observed_at) AS month,
        blockface_id,
        AVG(occupancy_ratio) AS avg_occupancy
    FROM gold_parking.f_occupancy_hourly
    GROUP BY 1, 2, 3
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY zone_id, month ORDER BY avg_occupancy DESC) AS rn,
        DENSE_RANK() OVER (PARTITION BY zone_id, month ORDER BY avg_occupancy DESC) AS dr
    FROM agg
)
SELECT *
FROM ranked
WHERE rn <= 3;
```

Diferencia que suelen preguntar: `ROW_NUMBER` asigna 1,2,3 sin empates; `RANK` deja huecos tras empates (1,1,3); `DENSE_RANK` no deja huecos (1,1,2).

### 3.3 LAG/LEAD: variación mensual y YoY

```sql
WITH monthly AS (
    SELECT
        DATE_TRUNC('month', session_start) AS month,
        COUNT(*) AS sessions,
        SUM(amount_clp) AS revenue
    FROM gold_parking.f_fact_sessions
    GROUP BY 1
)
SELECT
    month,
    sessions,
    revenue,
    LAG(revenue, 1) OVER (ORDER BY month) AS revenue_prev_month,
    ROUND(
        100.0 * (revenue - LAG(revenue, 1) OVER (ORDER BY month))
        / NULLIF(LAG(revenue, 1) OVER (ORDER BY month), 0),
        1
    ) AS mom_growth_pct,
    LAG(revenue, 12) OVER (ORDER BY month) AS revenue_same_month_last_year
FROM monthly
ORDER BY month;
```

### 3.4 Acumulado y media móvil

```sql
SELECT
    visit_date,
    sessions,
    SUM(sessions) OVER (ORDER BY visit_date) AS cumulative_sessions,
    AVG(sessions) OVER (
        ORDER BY visit_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS avg_7d_sessions
FROM gold_parking.mart_daily_sessions;
```

Ojo: `ROWS` vs `RANGE`; con fechas repetidas `RANGE` puede agrupar filas con el mismo valor, `ROWS` es por fila física. Especificar el frame evita resultados inesperados.

### 3.5 Percentiles / mediana de duración

```sql
SELECT
    zone_id,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY duration_min) AS median_duration_min,
    PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY duration_min) AS p90_duration_min,
    AVG(duration_min) AS avg_duration_min
FROM gold_parking.f_fact_sessions
WHERE duration_min > 0
GROUP BY zone_id;
```

`PERCENTILE_CONT` interpola y puede devolver decimales; `PERCENTILE_DISC` devuelve un valor existente. Para volúmenes grandes, `APPROXIMATE PERCENTILE_DISC` es más barato.

### 3.6 Gaps & islands: sesiones consecutivas o días sin datos

Ejemplo: detectar rachas de días con ocupación sobre el 80% por zona.

```sql
WITH flagged AS (
    SELECT
        zone_id,
        visit_date,
        occupancy_ratio,
        CASE WHEN occupancy_ratio >= 0.8 THEN 1 ELSE 0 END AS is_high
    FROM gold_parking.mart_daily_occupancy
),
islands AS (
    SELECT
        zone_id,
        visit_date,
        is_high,
        visit_date - (ROW_NUMBER() OVER (PARTITION BY zone_id, is_high ORDER BY visit_date))::INT AS grp
    FROM flagged
)
SELECT
    zone_id,
    MIN(visit_date) AS start_date,
    MAX(visit_date) AS end_date,
    COUNT(*) AS days_in_streak
FROM islands
WHERE is_high = 1
GROUP BY zone_id, grp
HAVING COUNT(*) >= 3
ORDER BY zone_id, start_date;
```

En Redshift resta de `DATE` y entero da `DATE`; si tu versión no lo permite, usa `DATEADD(day, -ROW_NUMBER() OVER (...), visit_date)`.

### 3.7 Cohortes y retención (visitas recurrentes de abonados)

```sql
WITH first_visit AS (
    SELECT
        customer_id,
        MIN(DATE_TRUNC('month', visit_date)) AS cohort_month
    FROM gold_parking.f_fact_visits
    GROUP BY customer_id
),
activity AS (
    SELECT
        f.customer_id,
        fv.cohort_month,
        DATE_TRUNC('month', f.visit_date) AS activity_month
    FROM gold_parking.f_fact_visits f
    JOIN first_visit fv USING (customer_id)
)
SELECT
    cohort_month,
    DATEDIFF(month, cohort_month, activity_month) AS month_offset,
    COUNT(DISTINCT customer_id) AS active_customers
FROM activity
GROUP BY 1, 2
ORDER BY 1, 2;
```

### 3.8 Funnel de compra / conversión

Tasa de conversión de visitantes que estacionan y compran, con agregación condicional:

```sql
SELECT
    DATE_TRUNC('month', visit_date) AS month,
    COUNT(DISTINCT CASE WHEN parked THEN visit_id END) AS visitors_with_parking,
    COUNT(DISTINCT CASE WHEN purchased THEN visit_id END) AS visitors_who_purchased,
    ROUND(
        1.0 * COUNT(DISTINCT CASE WHEN purchased THEN visit_id END)
        / NULLIF(COUNT(DISTINCT CASE WHEN parked THEN visit_id END), 0),
        4
    ) AS conversion_rate
FROM gold_retail.mart_visits
GROUP BY 1
ORDER BY 1;
```

### 3.9 Pivot con SUM(CASE WHEN)

```sql
SELECT
    zone_id,
    SUM(CASE WHEN day_type = 'weekday' THEN sessions END) AS weekday_sessions,
    SUM(CASE WHEN day_type = 'weekend' THEN sessions END) AS weekend_sessions,
    SUM(CASE WHEN day_type = 'holiday' THEN sessions END) AS holiday_sessions
FROM gold_parking.mart_daily_sessions
GROUP BY zone_id;
```

### 3.10 FULL OUTER JOIN para conciliar fuentes

Cuando el sistema de estacionamiento y el POS del mall no cuadran:

```sql
WITH parking AS (
    SELECT visit_id, SUM(amount_clp) AS parking_revenue
    FROM gold_parking.f_fact_sessions
    GROUP BY visit_id
),
pos AS (
    SELECT visit_id, SUM(ticket_amount) AS retail_revenue
    FROM gold_retail.f_sales
    GROUP BY visit_id
)
SELECT
    COALESCE(p.visit_id, s.visit_id) AS visit_id,
    p.parking_revenue,
    s.retail_revenue,
    CASE
        WHEN p.visit_id IS NULL THEN 'solo_pos'
        WHEN s.visit_id IS NULL THEN 'solo_parking'
        ELSE 'ambos'
    END AS match_status
FROM parking p
FULL OUTER JOIN pos s USING (visit_id);
```

### 3.11 SCD Tipo 2 (dimensiones con historia)

Cambio de tarifa o de zona a lo largo del tiempo:

```sql
-- Tabla dim_tarifa con valid_from, valid_to, is_current
SELECT
    f.session_id,
    f.start_ts,
    d.tariff_id,
    d.base_rate_clp
FROM gold_parking.f_fact_sessions f
JOIN gold_parking.dim_tariff d
  ON f.start_ts >= d.valid_from
 AND f.start_ts <  d.valid_to;   -- valid_to = '9999-12-31' para el vigente
```

Para actualizar una SCD2: fila vigente se cierra (`valid_to = now`, `is_current = false`) y se inserta nueva versión; en Redshift se puede hacer en transacción con `UPDATE` + `INSERT` o `MERGE`.

### 3.12 MERGE para cargas incrementales

```sql
MERGE INTO gold_parking.dim_zone AS target
USING staging_parking.stg_zone AS source
ON target.zone_id = source.zone_id
WHEN MATCHED THEN
    UPDATE SET
        zone_name = source.zone_name,
        capacity_spaces = source.capacity_spaces,
        updated_at = GETDATE()
WHEN NOT MATCHED THEN
    INSERT (zone_id, zone_name, capacity_spaces, updated_at)
    VALUES (source.zone_id, source.zone_name, source.capacity_spaces, GETDATE());
```

### 3.13 Calendario con WITH RECURSIVE

```sql
WITH RECURSIVE calendar AS (
    SELECT DATE '2025-01-01' AS day
    UNION ALL
    SELECT DATEADD(day, 1, day)
    FROM calendar
    WHERE day < DATE '2025-12-31'
)
SELECT day FROM calendar;
```

En producción es mejor una **tabla calendario** persistente con feriados, quincenas y días comerciales (útil para retail).

### 3.14 SQL para GenAI: siempre deterministic y auditable

Si un LLM genera SQL, la consulta se ejecuta con un usuario/rol de solo lectura, sobre vistas gold, con límite de filas y timeout. El SQL se valida con parser (por ejemplo `sqlglot`) antes de ejecutar: solo `SELECT`/`WITH`, sin DDL/DML, sin comentarios ni múltiples sentencias, y luego se registra el SQL ejecutado.

## 4. Optimización de SQL en Redshift

1. **Filtra por la sort key** en `WHERE` y evita funciones sobre la columna filtrada (`WHERE DATE_TRUNC('day', ts) = ...` rompe pruning; usa rango `ts >= ... AND ts < ...`).
2. **No uses `SELECT *`** en producción: lee solo columnas necesarias (ventaja columnar).
3. **JOIN correcto**: verifica que tablas grandes se unan por la DISTKEY o que las dimensiones sean `ALL`; si no, el plan mostrará `Redistribute`/`Broadcast`.
4. **Pre-agrega** con CTEs/materialized views si el dashboard consulta el mismo agregado.
5. **Evita `DISTINCT`** como parche de duplicados; corrige el grano y deduplica en silver.
6. **UNION ALL** en vez de `UNION` cuando no necesitas deduplicar.
7. **Explicar el plan**: `EXPLAIN <sql>;` busca `Seq Scan` grande, `Nested Loop`, `Broadcast`, `Redistribute`.
8. **Estadísticas**: `ANALYZE <tabla>;` tras cambios grandes; revisa `SVV_TABLE_INFO` para skew (`skew_rows_ratio` alto).
9. **Materializa** staging intermedios si un paso se repite en varios pipelines.
10. **Prueba incremental**: en entrevista menciona que mediste antes/después con `SVL_QUERY_SUMMARY` o tiempo de ejecución y bytes escaneados.

## 5. Ejercicio rápido de negocios (para responder en pizarra)

**Pregunta:** "¿Cuál es la hora punta de cada estacionamiento zona × día tipo en la última semana, y cómo se compara con la semana anterior?"

Respuesta esperada:
- CTE con filtro de dos semanas usando rangos de fecha (no funciones sobre la fecha).
- Agrupar por zona, tipo de día y hora con `AVG(occupancy_ratio)`.
- `ROW_NUMBER() OVER (PARTITION BY zone_id, day_type, week ORDER BY avg_occupancy DESC)` para la hora punta.
- Self join/`LAG` por semana para la comparación.
- Explicar que el grano es zona × día_tipo × hora × semana y que hay que normalizar por capacidad.

**Pregunta:** "Teléfonos/patentes duplicados en una tabla de sesiones."

Respuesta esperada:
- `ROW_NUMBER() OVER (PARTITION BY patente, start_ts ORDER BY ingested_at DESC)`.
- Validar duración > 0 y no solapamiento de sesiones.
- Si hay sesiones abiertas (sin salida), tratarlas distinto (imputar o excluir y documentar).
- Test dbt `unique_combination_of_columns` o singular test.
