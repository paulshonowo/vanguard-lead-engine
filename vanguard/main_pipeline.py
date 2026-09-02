# ~/sentinel-ingress/vanguard/main_pipeline.py

import sys
import os
from datetime import datetime

# Ensure repository root is added to Python path for seamless internal imports
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.append(REPO_ROOT)

import json
import csv

from vanguard.engine.dork_builder import DorkBuilder
from vanguard.engine.enricher import LeadEnricher
from vanguard.engine.pitch_generator import PitchGenerator
from vanguard.engine.contact_resolver import ContactResolver
from vanguard.engine.sheets_sync import SheetsSync


def run_vanguard_pipeline(raw_batch=None, sync_sheets=False):
    """
    Core execution pipeline for Vanguard Lead Engine.
    Processes raw job payloads through enrichment, scoring, OSINT contact resolution,
    outreach drafting, CSV reporting, and Google Sheets CRM streaming.
    """
    print("=" * 65)
    print("🚀 VANGUARD LEAD ENGINE: MAIN PIPELINE EXECUTION")
    print("=" * 65)

    # 1. Instantiate Core Engine Modules
    builder = DorkBuilder()
    enricher = LeadEnricher()
    pitcher = PitchGenerator()
    resolver = ContactResolver()
    sheets = SheetsSync()

    # 2. Display Generated Search Strategy
    queries = builder.get_all_queries()
    print("\n[1/5] Active OSINT Search Dorks:")
    print(f"  • ATS Strategy:      {queries['ats_dorks'][0][:75]}...")
    print(f"  • LinkedIn Strategy: {queries['linkedin_dorks'][0][:75]}...")

    # 3. Ingest Payload Batch (Scraper Output or Fallback Test Data)
    print("\n[2/5] Ingesting Job Payloads...")
    batch = raw_batch or [
        {
            "company_name": "CloudScale Health",
            "domain": "cloudscalehealth.com",
            "company_url": "https://cloudscalehealth.com",
            "job_url": "https://jobs.lever.co/cloudscalehealth/devops-lead-12345",
            "job_title": "Senior DevOps Engineer",
            "job_description": "We build on Google Cloud Platform (GCP) and need to prepare for our upcoming SOC 2 Type II audit. Looking for someone to manage Terraform and IAM.",
            "estimated_headcount": 85,
            "funding_age_days": 45
        },
        {
            "company_name": "Legacy Enterprise Inc",
            "domain": "microsoft.com",
            "company_url": "https://legacyenterprise.com",
            "job_url": "https://linkedin.com/jobs/view/987654",
            "job_title": "VP of Security",
            "job_description": "Seeking a CISO to lead our enterprise security team across AWS and GCP.",
            "estimated_headcount": 1200,
            "funding_age_days": 400
        }
    ]

    # 4. Score, Enrich, & Resolve Contacts
    print("\n[3/5] Scoring Leads & Resolving Contact Intelligence...")
    qualified_leads = []

    for raw in batch:
        enriched = enricher.score_lead(raw)
        score = enriched["lead_score"]
        status = "✅ QUALIFIED" if enriched["is_qualified"] else "❌ REJECTED"
        print(f"  • {enriched['company_name']:<22} | Score: {score}/100 [{status}]")

        if enriched["is_qualified"]:
            # OSINT Resolution (Generates targeted decision-maker LinkedIn dork)
            contact = resolver.resolve_decision_maker(enriched["company_name"], enriched["domain"])
            enriched["contact_title"] = contact["title"]
            enriched["contact_email"] = contact["email"]
            enriched["contact_dork"] = contact.get("contact_dork", "")

            # Generate Formal Outreach Pitch
            enriched["pitch_draft"] = pitcher.generate_email(enriched)
            enriched["timestamp"] = datetime.now().isoformat()

            qualified_leads.append(enriched)

    # 5. Output Local CSV & Stream to CRM
    output_dir = os.path.join(REPO_ROOT, "vanguard", "output")
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_file = os.path.join(output_dir, f"vanguard_qualified_leads_{timestamp}.csv")

    if qualified_leads:
        print(f"\n[4/5] Exporting {len(qualified_leads)} Lead(s) to CSV: {csv_file}...")
        fieldnames = [
            "timestamp", "company_name", "domain", "lead_score", 
            "contact_title", "contact_email", "contact_dork", 
            "job_title", "pitch_draft"
        ]
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(qualified_leads)

        # Google Sheets Real-Time Sync
        print("\n[5/5] Google Sheets Live Sync...")
        if sync_sheets:
            sheets.sync_leads(qualified_leads)
        else:
            print("  • Sheets sync disabled for test run (Set sync_sheets=True to stream to CRM).")

        print("\n" + "=" * 65)
        print("✉️  SAMPLE GENERATED OUTREACH PITCH")
        print("=" * 65)
        print(qualified_leads[0]["pitch_draft"])
        print(f"\nTarget Email Pattern: {qualified_leads[0]['contact_email']}")
        print(f"LinkedIn Decision-Maker Dork: {qualified_leads[0]['contact_dork']}")
        print("=" * 65)
    else:
        print("\n[4/5] No qualified leads met the threshold (Score >= 70) in this batch.")

    return qualified_leads


# =====================================================================
# SCRAPER & INGESTION HOOKS
# =====================================================================

def process_scraped_payload(scraped_item: dict, sync_sheets: bool = True):
    """
    Hook for single-item scraper outputs (e.g., Pub/Sub messages, webhooks).
    Passes a single scraped job dictionary into Vanguard.
    """
    return run_vanguard_pipeline(raw_batch=[scraped_item], sync_sheets=sync_sheets)


def process_scraped_batch(scraped_batch: list, sync_sheets: bool = True):
    """
    Hook for batch scraper outputs (e.g., batch jobs, bulk scrapes).
    Passes a list of scraped job dictionaries into Vanguard.
    """
    return run_vanguard_pipeline(raw_batch=scraped_batch, sync_sheets=sync_sheets)


if __name__ == "__main__":
    # Standard CLI execution test
    run_vanguard_pipeline(sync_sheets=False)