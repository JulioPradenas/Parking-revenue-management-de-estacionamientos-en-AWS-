# Guía Tableau Public

## 1. Exportar extractos desde BigQuery Sandbox

```bash
python -m parking_mvp.cli export-tableau --project TU_PROJECT_ID --out-dir exports/tableau
```

Esto ejecuta un `SELECT *` sobre cada tabla gold (`dim_calendar`, `dim_zone`, `f_occupancy_hourly`, `f_sf_sessions`) y escribe CSV UTF-8 en `exports/tableau/`.

También puedes exportar localmente desde Parquet si aún no cargaste BigQuery:

```python
from pathlib import Path
import pandas as pd
from parking_mvp.export_tableau import export_tables

tables = {
    "dim_zone": pd.read_parquet("data/gold/dim_zone.parquet"),
    "f_occupancy_hourly": pd.read_parquet("data/gold/f_occupancy_hourly.parquet"),
    "f_sf_sessions": pd.read_parquet("data/gold/f_sf_sessions.parquet"),
}
export_tables(tables, Path("exports/tableau"))
```

No commitear archivos de `exports/` (están en `.gitignore`).

## 2. Conectar Tableau Public

Tableau Public gratuito no incluye conector nativo a BigQuery (solo archivos, Google Drive, OData y conectores web). Por eso usamos extractos CSV. Si tienes Tableau Desktop Free Edition (2026.2+), puedes conectarte directo a BigQuery y luego abrir el `.twbx` en Tableau Public Public Edition para publicarlo.

1. Abrir Tableau Public Desktop.
2. Conectar a archivo de texto → elegir `exports/tableau/f_occupancy_hourly.csv`.
3. Verificar tipos: `hour_ts` fecha/hora, `occupancy_rate` numérico, `zone_id` texto.
4. Unir con `dim_zone` y `dim_calendar` por zona/fecha si se requiere jerarquía o filtros.

## 3. Hojas sugeridas

- **Ocupación horaria por zona**: línea de `occupancy_rate` promedio vs `hour_ts`, color por `zone_id`.
- **Heatmap ocupación**: filas `zone_id`, columnas hora del día, color `occupancy_rate`.
- **Ingresos SF por barrio**: barras de `SUM(revenue_usd)` por `zone_id`.
- **Duración de sesiones**: histograma de `duration_min`.
- **Forecast vs real**: serie temporal con bandas `p10`-`p90` y línea `p50`.
- **Escenarios de tarifa**: barras de `expected_revenue` por `price_multiplier` y zona.

## 4. Dashboard

- Un panel por pregunta de negocio (ocupación, ingresos, forecast, tarifas).
- Filtros: ciudad, zona, rango de fechas.
- Anotar siempre: "Datos públicos de Seattle y San Francisco; escenarios de tarifas ilustrativos bajo Ley 20.967, no asesoría legal ni datos reales de operadores chilenos."

## 5. Publicación

Publicar desde Tableau Public Desktop y guardar el enlace en el README. No usar Tableau Cloud pagado ni guardar credenciales en el repositorio.
