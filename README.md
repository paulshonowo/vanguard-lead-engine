# Vanguard | GCP Lead Intelligence & Cloud Audit Engine

Vanguard is an automated, cloud-native lead generation and OSINT intelligence engine built on Google Cloud Platform (GCP). It identifies target engineering opportunities, performs custom lead scoring, generates context-aware outreach strategies, and syncs qualified leads directly to a central Google Sheets CRM using keyless IAM impersonation.

Designed as both an internal consulting tool and a showcase of enterprise GCP Security Architecture, Vanguard demonstrates zero-trust IAM design, serverless container execution, and SOC 2-compliant secretless integration patterns.

--------------------------------------------------
ARCHITECTURE & SECURITY POSTURE
--------------------------------------------------

Workflow Diagram:

[ OSINT / Ingestion Payload ]
          |
          v
[ GCP Cloud Run (Flask / Gunicorn) ] <-- (Optional: Cloud Scheduler OIDC Trigger)
          |
   IAM Impersonation (Short-Lived OAuth Tokens)
          |
          v
[ Google Sheets / Drive API ]

- Compute: Containerized Flask application hosted on GCP Cloud Run (Serverless, auto-scaling, scale-to-zero).
- Zero-Trust IAM: Uses Google-recommended Service Account Impersonation (iam.serviceAccountTokenCreator) to generate short-lived OAuth2 tokens on demand. Zero static JSON credentials or long-lived API keys are stored in code or containers.
- Granular Scopes: OAuth access is strictly bounded to required Google Sheets and Drive endpoints (spreadsheets, drive.file).
- Containerization: Built via Google Cloud Build and stored in Artifact Registry using minimal slim Python runtime images.

--------------------------------------------------
FEATURES
--------------------------------------------------

- Automated OSINT Ingestion: Ingests target company hiring signals, GCP security challenges, and cloud audit requirements.
- Lead Scoring Engine: Evaluates opportunities against predefined consulting criteria (IAM governance, Terraform IaC, compliance requirements).
- CRM Synchronization: Automatically creates and updates Google Sheets CRM records with zero-key authentication.
- REST API Entrypoint: Modular Flask API designed to process both scheduled cron requests and direct POST payloads from custom webhooks/scrapers.

--------------------------------------------------
DIRECTORY STRUCTURE
--------------------------------------------------

vanguard-lead-engine/
├── app.py                  # Flask API Entrypoint for Cloud Run
├── Dockerfile              # Container runtime specification
├── requirements.txt        # Production dependencies
├── .gitignore              # Strict credential and artifact filtering
├── README.md               # Architecture & operational guide
└── vanguard/               # Core Engine Package
    ├── __init__.py
    ├── main_pipeline.py    # Pipeline orchestration & scoring
    ├── scraper_hook.py     # Payload ingestion hook
    └── engine/
        ├── __init__.py
        └── sheets_sync.py # Keyless Google Sheets integration engine

--------------------------------------------------
GETTING STARTED & LOCAL DEVELOPMENT
--------------------------------------------------

Prerequisites:
- Python 3.11+
- Google Cloud SDK (gcloud CLI)
- A GCP Project with Cloud Run, Cloud Build, and Service Account Token Creator APIs enabled.

1. Local Setup:
Clone the repository and install dependencies:
git clone git@github.com:paulshonowo/vanguard-lead-engine.git
cd vanguard-lead-engine

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

2. Local Execution (ADC Impersonation):
Authenticate using Application Default Credentials (ADC) to test service account impersonation locally:
gcloud auth application-default login
python -c "from vanguard.main_pipeline import run_vanguard_pipeline; run_vanguard_pipeline(sync_sheets=True)"

--------------------------------------------------
GCP DEPLOYMENT GUIDE
--------------------------------------------------

1. Container Build:
Build and push the container image to Google Artifact Registry / Container Registry using Cloud Build:
gcloud builds submit . --tag gcr.io/YOUR_PROJECT_ID/vanguard-engine:latest --project=YOUR_PROJECT_ID

2. Cloud Run Deployment:
Deploy the service using a dedicated service account (vanguard-sheets-sa):
gcloud run deploy vanguard-engine \
  --image gcr.io/YOUR_PROJECT_ID/vanguard-engine:latest \
  --platform managed \
  --region us-central1 \
  --service-account vanguard-sheets-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com \
  --no-allow-unauthenticated \
  --project=YOUR_PROJECT_ID

3. On-Demand Execution:
Trigger the Cloud Run service via an OIDC-authenticated HTTP POST request:
SERVICE_URL=$(gcloud run services describe vanguard-engine --region us-central1 --format='value(status.url)')

curl -X POST "${SERVICE_URL}/" \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H "Content-Type: application/json"

--------------------------------------------------
OPTIONAL: CLOUD SCHEDULER SETUP
--------------------------------------------------

For enterprise clients requiring automated daily runs, configure Cloud Scheduler with an OIDC token trigger:

gcloud run services add-iam-policy-binding vanguard-engine \
  --region us-central1 \
  --member="serviceAccount:vanguard-scheduler-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

gcloud scheduler jobs create http vanguard-daily-sync \
  --schedule="0 8 * * *" \
  --uri="${SERVICE_URL}/" \
  --http-method=POST \
  --oidc-service-account-email="vanguard-scheduler-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --location=us-central1

--------------------------------------------------
SECURITY COMPLIANCE & CONTROLS
--------------------------------------------------

- Authentication: Secretless service account impersonation (iam.serviceAccountTokenCreator).
- Data Protection: Enforced OAuth2 scoped access to Google Sheets & Drive APIs.
- Container Security: Minimal non-root python-slim container base image.
- Secret Management: Standardized .gitignore preventing static credential leakage (*.json, *.pem).
