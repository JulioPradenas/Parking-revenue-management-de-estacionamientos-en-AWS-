# Guía paso a paso: dashboard en Tableau Public Web Authoring

Esta guía usa los nombres exactos que muestra Tableau y explica qué hacer cuando un campo no aparece. Léela con el archivo `exports/tableau/` ya subido a Tableau Public Web Authoring.

## 0. Reglas importantes antes de empezar

- Cada hoja usa **una sola fuente de datos** (un CSV). No necesitas unir tablas en el lienzo central "Relate tables": ignóralo.
- Tableau muestra los campos con nombres capitalizados y espacios: `zone_id` se ve como `Zone Id`, `occupancy_rate` como `Occupancy Rate`, etc.
- **`AVG(Occupancy Rate)` no es un campo del panel de datos.** En el panel de datos solo existe `Occupancy Rate` (icono `#`). Al arrastrarlo a **Color** o **Rows**, Tableau crea automáticamente la pill `AVG(Occupancy Rate)`.
- Si la pill dice `SUM(Occupancy Rate)`, haz clic en la pill → **Measure** → **Average**.
- El icono de un campo indica su tipo: `Abc` = texto, `#` = número, calendario = fecha/hora.

## 1. Fuentes de datos y campos esperados

En la pestaña **Data Source** no hace falta cambiar nada si ya subiste los CSV. Los campos que debes ver en cada fuente son:

### `f_occupancy_hourly` (Seattle)
Columnas del CSV: `blockface_id, zone_id, hour_ts, occupancy_rate, paid_spaces, samples`.
En Tableau se ven como:
- `Blockface Id` (Abc)
- `Zone Id` (Abc)
- `Hour Ts` (puede ser calendario o Abc)
- `Occupancy Rate` (`#`)
- `Paid Spaces` (`#`)
- `Samples` (`#`)

### `f_sf_sessions` (San Francisco)
Columnas del CSV: `meter_id, zone_id, hour_ts, duration_min, revenue_usd`.
En Tableau:
- `Meter Id` (Abc)
- `Zone Id` (Abc)
- `Hour Ts` (Abc o calendario)
- `Duration Min` (`#`)
- `Revenue Usd` (`#`)

### `occupancy_forecast`
Columnas del CSV: `zone_id, hour_ts, p10, p50, p90`.
En Tableau: `Zone Id`, `Hour Ts`, `P10`, `P50`, `P90`.

### `price_scenarios`
Columnas del CSV: `zone_id, hour_ts, price_multiplier, expected_occupancy, expected_revenue`.
En Tableau: `Zone Id`, `Hour Ts`, `Price Multiplier`, `Expected Occupancy`, `Expected Revenue`.

### `price_recommendations`
Mismas columnas que `price_scenarios`; en Tableau: `Zone Id`, `Hour Ts`, `Price Multiplier`, `Expected Occupancy`, `Expected Revenue`.

## 2. Cómo elegir la fuente de datos en una hoja

1. Haz clic en **Sheet 1** abajo a la izquierda.
2. Mira el panel izquierdo, sección **Data**. Arriba del listado de campos hay un selector con el nombre de la fuente actual (por ejemplo `f_sf_sessions`).
3. Haz clic en ese selector y elige la fuente que necesitas para esa hoja.
4. Si en el selector no aparece la fuente:
   - Menú **Data → New Data Source → Text file**.
   - Elige el CSV correspondiente en `/Users/julio/Documents/parking/exports/tableau/`.
   - Vuelve a la hoja y selecciónala en el mismo desplegable.
5. No uses el clic en **Connections** de la pestaña Data Source para cambiar de fuente: a veces no cambia el panel inferior. El cambio confiable se hace desde el selector de la hoja.

## 3. Preparar la fecha/hora (solo si `Hour Ts` aparece como `Abc`)

Si `Hour Ts` tiene icono de calendario (fecha/hora), úsalo directamente. Si aparece como `Abc` (texto), en cualquier hoja:

1. En la **barra de menús superior** (la fila que dice `File  Data  Worksheet  Dashboard  Analysis  Map  Format  Help`), haz clic en **Analysis → Create Calculated Field**. No uses la pestaña izquierda **Analytics**; esa es otra cosa.
2. Nombre: `Fecha Hora`.
3. Fórmula (quita el sufijo de zona horaria `+00:00`):
```sql
DATEPARSE("yyyy-MM-dd HH:mm:ss", LEFT([Hour Ts], 19))
```
4. Acepta. Debe aparecer `Fecha Hora` con icono de calendario.
5. Crea otro campo calculado llamado `Hora`:
```sql
DATEPART('hour', [Fecha Hora])
```
   Si `Hour Ts` ya era fecha/hora, usa:
```sql
DATEPART('hour', [Hour Ts])
```

## 4. Hoja 1 — Heatmap de ocupación (Seattle)

1. Haz clic en **Sheet 1**.
2. En el panel izquierdo, cambia la fuente a **`f_occupancy_hourly`**.
3. Verifica que en el panel aparezcan los 6 campos listados arriba. Debes ver `Occupancy Rate` con icono `#`. Si no está, vuelve al paso 2 (estás en otra fuente).
4. Arrastra `Hora` a **Columns**. Si aparece como `SUM(Hora)`:
   - Haz clic en la pill `SUM(Hora)` → **Dimension**.
   - Haz clic de nuevo en la pill → **Discrete**.
   - Debe quedar `Hora` como encabezado de columnas con valores 8, 9, 10... 21.
5. Arrastra `Zone Id` a **Rows**. Debe quedar como dimensión discreta (encabezados de fila).
6. Arrastra **`Occupancy Rate`** (el campo `#`, no busques "AVG") a **Color**.
   - Tableau crea automáticamente `AVG(Occupancy Rate)`.
   - Si dice `SUM(Occupancy Rate)`, haz clic en la pill → **Measure → Average**.
7. En la tarjeta **Marks** (debajo o a la izquierda del panel), cambia el tipo de marca desplegable a **Square**.
8. En la leyenda de color, abre el menú de color → **Edit Colors** → elige una paleta secuencial (por ejemplo `Blues`).
9. Renombra la hoja haciendo doble clic en la pestaña `Sheet 1`: `Ocupación por zona y hora`.

## 5. Hoja 2 — Tendencia horaria

1. Haz clic en el icono **New Worksheet** (al lado de las pestañas de hojas abajo) o menú **Worksheet → New Worksheet**.
2. Verifica que la fuente siga siendo `f_occupancy_hourly`.
3. Arrastra `Fecha Hora` (o `Hour Ts` si ya es fecha/hora) a **Columns**.
   - Haz clic en la pill → **Continuous** si aparece como discreta.
4. Arrastra `Occupancy Rate` a **Rows**; se crea `AVG(Occupancy Rate)` (si sale SUM, cámbialo a Average).
5. Arrastra `Zone Id` a **Color**.
6. En **Marks**, elige tipo **Line**.
7. Renombra la hoja: `Ocupación horaria por zona`.

## 6. Hoja 3 — Ingresos SF por barrio

1. Crea una **New Worksheet**.
2. En el selector de fuente del panel izquierdo elige **`f_sf_sessions`**.
3. Deberías ver `Zone Id`, `Revenue Usd`, `Duration Min`, etc.
4. Arrastra `Zone Id` a **Columns** (dimensión discreta).
5. Arrastra `Revenue Usd` a **Rows**; se crea `SUM(Revenue Usd)` automáticamente.
6. Marca **Bar** (si no es barra automáticamente).
7. Ordena de mayor a menor: clic derecho en `Zone Id` → **Sort** → **Sort by Field** → `Sum(Revenue Usd)` → Descending; o usa el icono de ordenar descendente en la barra superior.
8. Renombra: `Ingresos SF por barrio`.

## 7. Hoja 4 — Duración promedio por barrio (SF)

1. Crea una **New Worksheet**.
2. Fuente: **`f_sf_sessions`**.
3. Arrastra `Zone Id` a **Columns**.
4. Arrastra `Duration Min` a **Rows**; queda `AVG(Duration Min)` (si sale SUM, cámbialo a Average).
5. Tipo de marca: **Bar**.
6. Renombra: `Duración promedio por barrio`.

## 8. Hoja 5 — Pronóstico de ocupación

1. Crea una **New Worksheet**.
2. Fuente: **`occupancy_forecast`**.
3. Verifica campos: `Zone Id`, `Hour Ts`, `P10`, `P50`, `P90`.
4. Si `Hour Ts` es `Abc`, crea el campo calculado `Fecha Hora Forecast`:
```sql
DATEPARSE("yyyy-MM-dd HH:mm:ss", LEFT([Hour Ts], 19))
```
   (si `Hour Ts` ya es fecha/hora, usa `Hour Ts` directamente).
5. Arrastra `Fecha Hora Forecast` (o `Hour Ts`) a **Columns**; haz clic en la pill → **Continuous**.
6. Arrastra `P50` a **Rows**; debe quedar `AVG(P50)` (si sale SUM, cámbialo a Average).
7. Arrastra `Zone Id` a **Color**.
8. En **Marks**, elige **Line**.
9. Renombra: `Pronóstico ocupación p50`.

## 9. Hoja 6 — Escenarios de tarifa

1. Crea una **New Worksheet**.
2. Fuente: **`price_scenarios`**.
3. Arrastra `Price Multiplier` a **Columns**. Si queda como `SUM(Price Multiplier)`, haz clic en la pill → **Dimension** y luego → **Discrete**. Deben aparecer valores 0.8, 1.0, 1.2, 1.5.
4. Arrastra `Expected Revenue` a **Rows**; debe quedar `AVG(Expected Revenue)` (si sale SUM, cámbialo a Average).
5. Arrastra `Zone Id` a **Color**.
6. Tipo de marca: **Bar**.
7. Renombra: `Escenarios de tarifa (elasticidad 0.5)`.
8. Agrega una nota de contexto en el dashboard: "Escenario ilustrativo, no es asesoría legal ni claim causal".

## 10. Hoja 7 (opcional) — Mejor multiplicador por zona

1. Crea una **New Worksheet**.
2. Fuente: **`price_recommendations`**.
3. Arrastra `Zone Id` a **Rows**.
4. Arrastra `Price Multiplier` a **Color**; si sale SUM, cámbialo a **Average**.
5. Tipo de marca: **Square** o **Bar**.
6. Renombra: `Multiplicador recomendado por zona`.

## 11. Armar el dashboard

1. Abajo, haz clic en el icono **New Dashboard** (cuadrícula, al lado de las pestañas de hojas).
2. Arrastra las hojas al lienzo en este orden:
   - Arriba izquierda: `Ocupación por zona y hora`.
   - Arriba derecha: `Ocupación horaria por zona`.
   - Centro: `Pronóstico ocupación p50`.
   - Abajo izquierda: `Ingresos SF por barrio`.
   - Abajo centro: `Duración promedio por barrio`.
   - Abajo derecha: `Escenarios de tarifa (elasticidad 0.5)`.
3. Para que un filtro aplique a todo el dashboard:
   - En una hoja del dashboard, haz clic en el menú de la hoja (esquina superior derecha de la tarjeta) → **Use as Filter** sobre `Zone Id`; o
   - Arrastra `Zone Id` a **Filters** y elige **Apply to All Worksheets** → **All Using This Data Source** / **All Using Related Data Sources** según la opción disponible.
4. Agrega un título al dashboard (doble clic en el encabezado) y una nota con fuentes y límites:
   "Datos públicos de Seattle y San Francisco. Montos en USD. Escenarios tarifarios ilustrativos bajo Ley 20.967; no es asesoría legal ni claim causal."
5. Haz clic en **Publish As...** (arriba a la derecha), pon un nombre como `Parking Revenue Management - Seattle & SF` y publica.

## 11b. Alternativa exacta: Floating + Layout (si los contenedores te complican)

En Tableau Web un contenedor dentro de otro ocupa el 100% del padre; por eso el segundo contenedor también aparece con sombra en toda la superficie. Si prefieres control exacto sin contenedores:

1. Crea un dashboard nuevo (**Dashboard → New Dashboard**) y en **Size** elige **Fixed size** con `1200 x 900`.
2. En **Objects**, selecciona **Floating** como opción para nuevos elementos (o mantén **Shift** al arrastrar cada hoja al lienzo para que quede flotante).
3. Arrastra las 6 hojas al lienzo. Inicialmente se superpondrán; se corrigen con coordenadas.
4. Haz clic en cada hoja del lienzo para seleccionarla y, en el panel izquierdo, abre la pestaña **Layout** (o presiona `T` si está disponible). Ahí aparecen los campos de posición y tamaño del elemento seleccionado.
5. Asigna coordenadas exactas:

| Elemento | X | Y | Ancho (W) | Alto (H) |
|---|---|---|---|---|
| `Heatmap` | 0 | 0 | 590 | 340 |
| `Ocupación promedio por hora` | 600 | 0 | 480 | 340 |
| `Pronóstico ocupación p50` | 0 | 350 | 590 | 260 |
| `Escenarios de tarifa` | 600 | 350 | 480 | 260 |
| `Ingresos SF por barrio` | 0 | 620 | 590 | 270 |
| `Duración promedio por barrio` | 600 | 620 | 480 | 270 |
| Leyenda `Zone Id` (una sola) | 1090 | 0 | 100 | 300 |

La columna derecha se reduce a 480 px para reservar una franja de 100 px a la derecha para una única leyenda `Zone Id`. Si aparecen varias leyendas `Zone Id` duplicadas, elimina las sobrantes desde el menú de cada leyenda → **Remove from Dashboard** y deja solo una.

6. Verifica que ninguna hoja quede como **Tiled**; si es necesario, abre su menú (esquina superior derecha) y elige **Floating**.
7. Para ocultar el título de una hoja si molesta: selecciónala y desmarca **Show title** en Layout.

Así cada hoja queda en su celda sin depender de las zonas grises de inserción.

## 12. Solución de problemas frecuentes

| Problema | Causa y solución |
|---|---|
| No veo `Occupancy Rate` | Estás en la fuente `f_sf_sessions`. Cambia el selector de fuente del panel izquierdo a `f_occupancy_hourly`. |
| No veo `AVG(Occupancy Rate)` | No existe como campo. Arrastra `Occupancy Rate` a Color/Rows; Tableau crea `AVG(...)` automáticamente. |
| La pill quedó como `SUM(Occupancy Rate)` | Clic en la pill → Measure → Average. |
| `Hora` aparece como `SUM(Hora)` | Clic en la pill verde `SUM(Hora)` → **Dimension**; clic de nuevo en la pill → **Discrete**. Debe quedar azul y mostrar valores de hora (8, 9, ..., 21), no un eje continuo. |
| En **Rows** aparecen dos pills `Zone Id` | **No las elimines si al hacerlo desaparecen las zonas.** Si la tabla muestra las zonas correctamente, deja Rows como está; el objetivo es que se vean las zonas y las horas. Solo ajusta Columns si `Hora` aparece como `SUM(Hora)`. |
| `Hour Ts` es `Abc` y no se puede usar como fecha | Crea `Fecha Hora` con `DATEPARSE("yyyy-MM-dd HH:mm:ss", LEFT([Hour Ts], 19))`. Si `Hour Ts` ya tiene icono de calendario, no uses DATEPARSE; úsalo directo. |
| Al hacer clic en Connections no cambia la tabla de campos | No uses esa pestaña para cambiar de fuente; hazlo desde el selector de fuente en la hoja (paso 2). |
| No aparece ninguna fuente en la hoja | Menú Data → New Data Source → Text file y sube/elige el CSV. |
| No hay vista previa / botón Update Now | Haz clic en Update Now o Create Extract y espera a que cargue. |
| No veo la tarjeta Marks | Actívala desde el panel lateral; si no, usa el menú de tipo de marca en la parte superior de la hoja. |
| El heatmap no se ve en cuadrados | En Marks cambia el tipo desplegable de Automatic a Square; si no aparece Square, arrastra de nuevo `Occupancy Rate` a Color. |
