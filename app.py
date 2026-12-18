"""Streamlit demo: Tableau Public dashboard + optional Gemini text-to-SQL AI layer."""

from __future__ import annotations

import hmac
import os
from typing import Any

import pandas as pd
import streamlit as st
from streamlit.components.v1 import iframe

from parking_mvp.ai_service import GOLD_SCHEMA, SUGGESTED_QUESTIONS, answer_question
from parking_mvp.config import load_dotenv_into_environ, load_settings
from parking_mvp.export_tableau import DEFAULT_EXPORT_DIR

TABLEAU_PUBLIC_URL = (
    "https://public.tableau.com/views/ParkingRevenueManagement-SeattleSF/Dashboard1"
)
TABLEAU_EMBED_URL = f"{TABLEAU_PUBLIC_URL}?:showVizHome=no&:embed=true"


def _load_secrets() -> dict[str, Any]:
    try:
        return dict(st.secrets)
    except Exception:
        return {}


def _apply_secrets_to_env(secrets: dict[str, Any]) -> None:
    for key in ("GEMINI_API_KEY", "BIGQUERY_PROJECT", "BIGQUERY_LOCATION"):
        value = secrets.get(key)
        if value is not None and not os.environ.get(key):
            os.environ[key] = str(value)


def _build_bigquery_client(project: str | None, secrets: dict[str, Any]) -> Any:
    service_account_info = secrets.get("gcp_service_account")
    if not project or not service_account_info:
        return None
    from google.cloud import bigquery
    from google.oauth2 import service_account

    credentials = service_account.Credentials.from_service_account_info(
        dict(service_account_info),
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    return bigquery.Client(project=project, credentials=credentials)


secrets = _load_secrets()
_apply_secrets_to_env(secrets)
load_dotenv_into_environ()
settings = load_settings()

st.set_page_config(
    page_title="Parking Revenue Management - Dashboard + Capa IA",
    layout="wide",
)

st.title("Parking Revenue Management - Seattle & SF")
st.caption(
    "Dashboard de negocio en Tableau Public + capa IA opcional de Gemini "
    "text-to-SQL sobre gold_parking."
)

app_password = str(secrets.get("APP_PASSWORD", "")).strip()
if app_password and not st.session_state.get("authenticated"):
    st.subheader("Acceso restringido")
    entered = st.text_input("Clave de acceso", type="password")
    if st.button("Entrar"):
        if hmac.compare_digest(entered, app_password):
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("Clave incorrecta")
    st.stop()

with st.sidebar:
    st.subheader("Configuración")
    st.write(f"**Proyecto BigQuery:** `{settings.bigquery_project or 'no configurado'}`")
    st.write(f"**Ubicación:** `{settings.bigquery_location}`")
    st.write(f"**Export Tableau:** `{DEFAULT_EXPORT_DIR}`")
    st.markdown("**Guardarraíles activos (capa IA)**")
    st.markdown(
        "- Solo `SELECT` / `WITH ... SELECT`\n"
        "- Sin DML/DDL\n"
        "- Sin múltiples sentencias\n"
        "- Sin comentarios SQL\n"
        "- `LIMIT 1000` automático\n"
        "- Máx. 50 MB facturados por consulta"
    )
    st.divider()
    st.markdown(f"[Abrir dashboard en Tableau Public]({TABLEAU_PUBLIC_URL})")

dashboard_tab, ai_tab = st.tabs(["Dashboard Tableau", "Capa IA Gemini"])

with dashboard_tab:
    st.subheader("Dashboard de negocio")
    st.caption(
        "Ocupación, pronóstico, escenarios de tarifa, ingresos y duración de "
        "sesiones por zona."
    )
    iframe(TABLEAU_EMBED_URL, height=900, scrolling=True)
    st.link_button("Abrir en Tableau Public", TABLEAU_PUBLIC_URL)

with ai_tab:
    st.subheader("Capa IA con Gemini")
    st.caption(
        "Gemini traduce preguntas de negocio a SQL de solo lectura sobre "
        "gold_parking. Los guardarraíles rechazan DML/DDL, múltiples sentencias "
        "y comentarios; si falta LIMIT agrega LIMIT 1000. Las decisiones de tarifa "
        "salen de reglas, forecast y escenarios determinísticos, no del LLM."
    )

    if not settings.bigquery_project:
        st.error("Configura BIGQUERY_PROJECT en .env antes de usar la capa IA.")
    else:
        if "result" not in st.session_state:
            st.session_state.result = None
        if "error" not in st.session_state:
            st.session_state.error = None

        st.markdown("**Pregunta en lenguaje natural**")
        example = st.selectbox(
            "Preguntas prediseñadas",
            SUGGESTED_QUESTIONS,
            index=None,
            placeholder="Elige una pregunta de ejemplo...",
        )
        typed = st.text_input(
            "¿O prefieres escribir tu propia pregunta?",
            value="",
            placeholder="Escribe aquí tu pregunta (deja vacío para usar la de ejemplo)",
        )
        question = (typed or example or "").strip()

        col1, col2 = st.columns([1, 5])
        with col1:
            ask_clicked = st.button("Preguntar", type="primary", width="stretch")
        with col2:
            clear_clicked = st.button("Limpiar", width="content")

        if clear_clicked:
            st.session_state.result = None
            st.session_state.error = None

        if ask_clicked:
            if not question:
                st.session_state.result = None
                st.session_state.error = (
                    "Selecciona una pregunta de ejemplo o escribe tu propia pregunta."
                )
            else:
                with st.spinner(
                    "Generando SQL con Gemini y ejecutando en BigQuery Sandbox..."
                ):
                    try:
                        bq_client = _build_bigquery_client(
                            settings.bigquery_project, secrets
                        )
                        if bq_client is None:
                            st.session_state.result = answer_question(
                                question, project=settings.bigquery_project
                            )
                        else:
                            st.session_state.result = answer_question(
                                question,
                                project=settings.bigquery_project,
                                client=bq_client,
                            )
                        st.session_state.error = None
                    except Exception as exc:
                        st.session_state.result = None
                        st.session_state.error = f"{type(exc).__name__}: {exc}"

        if st.session_state.error:
            st.error(st.session_state.error)
            st.info(
                "Si es error 429/503 de Gemini, es límite de cuota diaria o alta "
                "demanda del modelo; reintenta más tarde o usa otra API key."
            )

        if st.session_state.result:
            result = st.session_state.result
            st.markdown("### SQL generado")
            st.code(result["sql"], language="sql")
            st.success(
                f"Guardarraíl OK · {result['row_count']} filas devueltas · "
                f"BigQuery procesó {result['bytes_processed']} bytes"
            )
            if result["rows"]:
                st.dataframe(pd.DataFrame(result["rows"]), width="stretch")
            else:
                st.warning(
                    "La consulta se ejecutó pero devolvió 0 filas. Puede ser un "
                    "filtro de valor categórico (por ejemplo city) o una tabla vacía."
                )

        with st.expander("Esquema gold_parking disponible para Gemini"):
            st.code(GOLD_SCHEMA, language="text")

        with st.expander("Pruebas de guardarraíl (ejemplos)"):
            st.markdown(
                "- `DROP TABLE gold_parking.dim_zone` → rechazado\n"
                "- `SELECT 1; SELECT 2` → rechazado\n"
                "- `SELECT 1 -- comentario` → rechazado\n"
                "- `SELECT zone_id FROM gold_parking.dim_zone` → permitido y con "
                "`LIMIT 1000`"
            )
