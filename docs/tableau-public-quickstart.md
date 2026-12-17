# Guía rápida: dashboard en Tableau Public Web Authoring

Todos los datos ya están generados en `/Users/julio/Documents/parking/exports/tableau/`. El dashboard es el último paso; no requiere volver a BigQuery.

## Archivos a subir

| Archivo | Filas aprox. | Uso en el dashboard |
|---|---|---|
| `f_occupancy_hourly.csv` | 3.002 | Ocupación horaria por zona/blockface (Seattle) |
| `f_sf_sessions.csv` | 11.389 | Ingresos, duración y sesiones por barrio (SF) |
| `occupancy_forecast.csv` | 661 | Pronóstico p10/p50/p90 zona-hora |
| `price_scenarios.csv` | 6.004 | Escenarios de tarifa (multiplicador × ocupación esperada) |
| `price_recommendations.csv` | 1.501 | Mejor multiplicador por zona-hora |
| `dim_zone.csv` | 10 | Catálogo de zonas (ciudad) |
| `dim_calendar.csv` | 2.922 | Calendario 2024–2031 |

No es necesario unir archivos en el lienzo central ("Relate tables"); cada hoja puede usar una fuente distinta.

## Preparación de las fuentes

1. En Web Authoring sube cada CSV con **Upload from Computer** / **Text file**.
2. En **Sheet 1**, elige la fuente de datos en el panel izquierdo (selector de fuente). Si una fuente no cambia en la pestaña Data Source, selecciónala directamente desde la hoja.
3. Verifica tipos:
   - `Hour Ts` debe ser Date & Time. Si queda como texto, crea un campo calculado `Fecha Hora`:
     ```sql
     DATEPARSE("yyyy-MM-dd HH:mm:ss", LEFT([Hour Ts], 19))
     ```
   - `Occupancy Rate`, `Revenue Usd`, `Duration Min`, `p10`, `p50`, `p90`, `expected_revenue` deben ser numéricos (`#`).
4. Si aparece **Create Extract** o **Update Now**, ejecútalo y espera a que cargue la vista previa.

## Campos calculados útiles

- `Hora` = `DATEPART('hour', [Fecha Hora])` (o `[Hour Ts]` si ya es fecha)
- `Cobertura` en forecast: para mostrar bandas, usar `p10` y `p90` como medidas; `p50` como línea central.

## Hojas sugeridas

### Hoja 1 — Heatmap de ocupación (Seattle)
Fuente: `f_occupancy_hourly`
- `Hora` a **Columns** (dimensión discreta)
- `Zone Id` a **Rows**
- `AVG(Occupancy Rate)` a **Color**
- Marca: **Square**; paleta secuencial.

### Hoja 2 — Tendencia y pronóstico
Fuentes: `f_occupancy_hourly` y `occupancy_forecast` (pueden ser hojas separadas y luego superponerse en dashboard, o hacer dos hojas).
- Histórico: `Hour Ts` a Columns, `AVG(Occupancy Rate)` a Rows, `Zone Id` a Color, marca Line.
- Pronóstico: `Hour Ts` a Columns, `AVG(p50)` a Rows, `AVG(p10)` y `AVG(p90)` en detalle o referencia para banda; `Zone Id` a Color.

### Hoja 3 — Ingresos SF por barrio
Fuente: `f_sf_sessions`
- `Zone Id` a **Columns**
- `SUM(Revenue Usd)` a **Rows**
- Barras, orden descendente.

### Hoja 4 — Duración de sesiones SF
Fuente: `f_sf_sessions`
- `Duration Min` a Columns (bin o continua)
- `COUNT(Duration Min)` a Rows
- Barras (histograma).

### Hoja 5 — Escenarios de tarifa
Fuente: `price_scenarios`
- `Price Multiplier` a Columns (discreto)
- `AVG(Expected Revenue)` o `SUM(Expected Revenue)` a Rows
- `Zone Id` a Color o filtro.
- Nota visible: "Escenario ilustrativo; elasticidad supuesta 0.5; no es recomendación legal ni claim causal".

### Hoja 6 — Mejor multiplicador por zona-hora
Fuente: `price_recommendations`
- `Zone Id` a Rows
- `Price Multiplier` a Color o etiqueta (promedio/moda)
- Opcional: tabla de `Zone Id`, `Hora`, `Price Multiplier`, `Expected Revenue`.

## Ensamblar el dashboard
1. Click en **New Dashboard**.
2. Arrastra las hojas al lienzo:
   - Fila superior: heatmap de ocupación + tendencia/pronóstico.
   - Fila inferior: ingresos SF por barrio + duración de sesiones + escenarios de tarifa.
3. Agrega filtro de `Zone Id` con **Apply to All Worksheets**.
4. Revisa títulos y agrega una nota de contexto: datos públicos Seattle/SF, montos en USD, escenarios tarifarios ilustrativos bajo Ley 20.967.
5. **Publish As...** y guarda el enlace para el README/portafolio.
