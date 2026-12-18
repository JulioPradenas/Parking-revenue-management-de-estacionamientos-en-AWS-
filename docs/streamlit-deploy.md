# Deploy de Streamlit (Community Cloud)

El repo ya está listo para desplegar la app `app.py` en Streamlit Community Cloud. La app tiene dos pestañas: **Dashboard Tableau** (iframe del dashboard público) y **Capa IA Gemini** (text-to-SQL con guardarraíles).

## 1. Prerrequisitos en GitHub
- Repo público: `JulioPradenas/Parking-revenue-management-de-estacionamientos-en-AWS-`
- Rama: `main`
- Archivo principal: `app.py`
- `requirements.txt`: instala `-e .[bigquery,gemini,demo]`

## 2. Crear servicio de Google para BigQuery (lectura)
El deploy no puede usar tu sesión local de `gcloud`; necesita una cuenta de servicio con permisos mínimos.

```bash
gcloud iam service-accounts create parking-streamlit \
  --display-name="Parking Streamlit" \
  --project=csa-obra-jp

gcloud projects add-iam-policy-binding csa-obra-jp \
  --member="serviceAccount:parking-streamlit@csa-obra-jp.iam.gserviceaccount.com" \
  --role="roles/bigquery.jobUser"
```

Dar lectura de datos **solo a los datasets del proyecto parking** (`bronze_parking`, `silver_parking`, `gold_parking`): en BigQuery Studio → dataset → Sharing → Permissions → Add principal → `parking-streamlit@csa-obra-jp.iam.gserviceaccount.com` → rol **BigQuery Data Viewer**. (No dar Data Viewer a nivel de proyecto para no exponer los datasets `csa_*`.)

Crear una key JSON local (fuera del repo):

```bash
mkdir -p ~/.config/gcloud
gcloud iam service-accounts keys create ~/.config/gcloud/parking-streamlit-key.json \
  --iam-account=parking-streamlit@csa-obra-jp.iam.gserviceaccount.com
```

No commitear ese JSON. Se pega en los Secrets de Streamlit Cloud.

## 3. Crear la app en Streamlit Community Cloud
1. Entra a https://share.streamlit.io con tu cuenta de GitHub (`JulioPradenas`).
2. **Create app** → Deploy a public app from GitHub.
3. Selecciona:
   - Repository: `JulioPradenas/Parking-revenue-management-de-estacionamientos-en-AWS-`
   - Branch: `main`
   - Main file path: `app.py`
4. En **Advanced settings** → **Secrets**, pega esto en formato TOML:

```toml
BIGQUERY_PROJECT = "csa-obra-jp"
BIGQUERY_LOCATION = "US"
GEMINI_API_KEY = "tu_clave_gemini"
APP_PASSWORD = "elige-una-clave-para-tu-demo"

[gcp_service_account]
type = "service_account"
project_id = "csa-obra-jp"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "parking-streamlit@csa-obra-jp.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "..."
```

Copia los campos desde `~/.config/gcloud/parking-streamlit-key.json`. `APP_PASSWORD` es opcional pero recomendado: si se define, la app pide una clave antes de mostrar contenido y evita que cualquiera consuma tu cuota de Gemini o consulte BigQuery.

5. Deploy. La app queda en una URL `https://<nombre>.streamlit.app`.

## 4. Verificación post-deploy
- Pestaña **Dashboard Tableau** carga el dashboard público.
- Pestaña **Capa IA Gemini** con `APP_PASSWORD` pide acceso; luego pregunta de ejemplo debe devolver SQL + tabla.
- Si aparece error de credenciales: revisa `[gcp_service_account]` en Secrets y los permisos Data Viewer en los 3 datasets.
- Si aparece 429/503 de Gemini: cuota gratuita diaria o alta demanda; no es fallo de la app.

## 5. Seguridad y costos
- Servicio de Google con permisos mínimos (`bigquery.jobUser` + Data Viewer por dataset); no usar tu cuenta personal ni dataset `csa_*`.
- API key de Gemini solo en Streamlit Secrets; nunca en GitHub ni en el chat.
- `APP_PASSWORD` recomendado para demo pública.
- Guardarraíles SQL en `text_to_sql.py`: solo SELECT/WITH, sin DML/DDL, sin comentarios ni múltiples sentencias, `LIMIT 1000`.
- BigQuery Sandbox y Gemini free tier: revisar cuotas; no habilitar billing.
