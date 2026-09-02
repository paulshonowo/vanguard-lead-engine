# Vanguard | GCP Lead Intelligence & Cloud Audit Engine

Vanguard is an automated, cloud-native lead generation engine built on Google Cloud Platform. It ingests OSINT job payloads, applies custom lead scoring for GCP security/governance opportunities, generates tailored outreach strategies, and syncs leads directly to a Google Sheets CRM via keyless IAM impersonation.

## Architecture & Infrastructure
* **Compute:** Containerized Flask API running on **GCP Cloud Run** (Serverless, scale-to-zero).
* **Zero-Trust IAM:** Uses Google-recommended **Service Account Impersonation** (`iam.serviceAccountTokenCreator`) for short-lived access tokens—zero static JSON credentials stored in code or containers.
* **Integrations:** OAuth-scoped impersonation syncing CRM data via Google Sheets and Drive APIs.
* **Deployment:** Packaged using custom Docker builds targeting Google Artifact Registry.

## Enterprise Security Controls
- Zero hardcoded secrets or static service account keys (`*.json` ignored).
- Granular IAM role bindings strictly scoped to dedicated Service Accounts.
- SOC 2 compliant architecture using short-lived tokens and Application Default Credentials (ADC).
