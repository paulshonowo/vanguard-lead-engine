# vanguard/main_pipeline.py

import sys
import os
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.append(REPO_ROOT)

import csv

from vanguard.engine.dork_builder import DorkBuilder
from vanguard.engine.enricher import LeadEnricher
from vanguard.engine.pitch_generator import PitchGenerator
from vanguard.engine.contact_resolver import ContactResolver
from vanguard.engine.sheets_sync import SheetsSync


def run_vanguard_pipeline(raw_batch=None, sync_sheets=False, client_config=None):
    """
    Core execution pipeline for Vanguard Lead Engine.
    Supports both single-run defaults and isolated per-client JSON configs.
    """
    cfg = client_config or {}
    client_id = cfg.get("client_id", "default")
    min_score = cfg.get("min_score", 70)
    target_volume = cfg.get("target_volume", 25)
    spreadsheet_id = cfg.get("spreadsheet_id")
    raw_tab = cfg.get("raw_tab", "RAW_DATA")

    print("=" * 65)
    print(f"🚀 VANGUARD LEAD ENGINE: PIPELINE RUN [{client_id}]")
    print("=" * 65)

    builder = DorkBuilder()
    enricher = LeadEnricher()
    pitcher = PitchGenerator()
    resolver = ContactResolver()
    sheets = SheetsSync(
        spreadsheet_id=spreadsheet_id if spreadsheet_id and not spreadsheet_id.startswith("REPLACE_") else None,
        tab_name=raw_tab,
    )

    queries = builder.get_all_queries()
    print("\n[1/5] Active OSINT Search Dorks:")
    print(f"  • ATS Strategy:      {queries['ats_dorks'][0][:75]}...")
    print(f"  • LinkedIn Strategy: {queries['linkedin_dorks'][0][:75]}...")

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

    print(f"\n[3/5] Scoring Leads (Threshold >= {min_score}) & Resolving Contacts...")
    qualified_leads = []

    for raw in batch:
        enriched = enricher.score_lead(raw)
        score = enriched["lead_score"]
        is_qualified = enriched["is_qualified"] or (client_config and score >= min_score)
        status = "✅ QUALIFIED" if is_qualified else "❌ REJECTED"
        print(f"  • {enriched['company_name']:<22} | Score: {score}/100 [{status}]")

        if is_qualified:
            contact = resolver.resolve_decision_maker(enriched["company_name"], enriched["domain"])
            enriched["contact_title"] = contact["title"]
            enriched["contact_email"] = contact["email"]
            enriched["contact_dork"] = contact.get("contact_dork", "")
            enriched["pitch_draft"] = pitcher.generate_email(enriched)
            enriched["timestamp"] = datetime.now().isoformat()
            qualified_leads.append(enriched)

    # Sort highest score first and cap to client target_volume
    qualified_leads.sort(key=lambda x: x.get("lead_score", 0), reverse=True)
    qualified_leads = qualified_leads[:target_volume]

    output_dir = os.path.join(REPO_ROOT, "vanguard", "output")
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_file = os.path.join(output_dir, f"vanguard_{client_id}_{timestamp}.csv")

    if qualified_leads:
        print(f"\n[4/5] Exporting {len(qualified_leads)} Lead(s) to CSV: {csv_file}...")
        fieldnames = [
            "timestamp", "company_name", "domain", "lead_score",
            "contact_title", "contact_email", "contact_dork",
            "job_title", "job_url", "pitch_draft"
        ]
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(qualified_leads)

        print("\n[5/5] Google Sheets Live Sync...")
        if sync_sheets:
            sheets.sync_leads(qualified_leads)
        else:
            print("  • Sheets sync disabled for test run (Set sync_sheets=True to stream to CRM).")
    else:
        print(f"\n[4/5] No qualified leads met the threshold (Score >= {min_score}) in this batch.")

    return qualified_leads


def process_scraped_payload(scraped_item: dict, sync_sheets: bool = True, client_config=None):
    return run_vanguard_pipeline(raw_batch=[scraped_item], sync_sheets=sync_sheets, client_config=client_config)


def process_scraped_batch(scraped_batch: list, sync_sheets: bool = True, client_config=None):
    return run_vanguard_pipeline(raw_batch=scraped_batch, sync_sheets=sync_sheets, client_config=client_config)


if __name__ == "__main__":
    run_vanguard_pipeline(sync_sheets=False)
