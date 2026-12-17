# Parking Revenue Management MVP (AWS + Redshift)

> **Estado:** diseño y plan aprobados. Implementación en curso.

MVP de portafolio basado en datos públicos de estacionamientos (Seattle y San Francisco) con contexto regulatorio chileno (Ley 20.967). Demuestra ingesta, calidad de datos, modelado con dbt/Redshift, pronóstico probabilístico de ocupación, simulación de tarifas y visualización.

## Alcance del MVP

- **Seattle Paid Parking Occupancy:** últimos ~90 días disponibles, 30–40 blockfaces de 4–5 áreas tarifarias.
- **SFMTA Meter Transactions:** últimos ~6 meses, 100–150 parquímetros de 4–5 barrios.
- **S3:** Parquet particionado (detalle minuto a minuto se queda en S3).
- **Redshift Serverless:** agregados horarios y marts; sin cargar cientos de millones de filas.
- **dbt-redshift:** staging → intermediate → marts y tests de calidad.
- **Forecast:** LightGBM cuantílico por zona-hora con backtesting temporal.
- **Pricing:** elasticidad observacional/escenarios y optimización bajo Ley 20.967; sin claim causal.
- **Gemini:** text-to-SQL con guardarraíles y resumen de KPIs (opcional).
- **Tableau Public** a partir de extractos de las tablas gold.

No se usan MWAA, SageMaker, QuickSight ni Redshift ML obligatorio en la ruta crítica. Orquestación local (Makefile/Python); Step Functions/EventBridge queda como extensión.

## Documentos

- [Diseño aprobado](docs/superpowers/specs/2026-12-17-parking-mvp-design.md)
- [Plan de implementación](docs/superpowers/plans/2026-12-17-parking-mvp.md)

## Seguridad y costos

- Usa una cuenta AWS nueva/elegible en Free plan y Redshift Serverless solo durante sesiones de trabajo.
- Configura AWS Budgets, límites de RPU-horas y borra el workgroup al terminar.
- Nunca guardes claves, tokens ni archivos de servicio en el repositorio.
- Los datos son públicos; no ingresar columnas sensibles innecesarias de transacciones.

## Instalación y ejecución local

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
source .venv/bin/activate
cp .env.example .env
python -m parking_mvp.cli status
pytest -q
```

## Próximo paso

Ejecutar las tareas del [plan](docs/superpowers/plans/2026-12-17-parking-mvp.md) en orden. Este README se ampliará con despliegue AWS y demo cuando las tareas estén implementadas.
