# ~/sentinel-ingress/vanguard/scraper_hook.py

from vanguard.main_pipeline import process_scraped_batch

def ingest_scraped_jobs(scraped_jobs: list) -> dict:
    """
    Direct ingestion entrypoint inside sentinel-ingress.
    Accepts raw scraped job dictionaries and syncs qualified leads to Sheets.
    """
    print(f"📥 [sentinel-ingress] Ingesting {len(scraped_jobs)} raw job payload(s)...")
    
    # Pass positionally to avoid keyword mismatch
    summary = process_scraped_batch(
        scraped_jobs,
        sync_sheets=True
    )
    
    return summary

# Direct test runner inside sentinel-ingress
if __name__ == "__main__":
    sample_payloads = [
        {
            "company_name": "Apex Cloud Systems",
            "job_title": "Senior Cloud Infrastructure Engineer",
            "job_description": "Seeking a GCP Engineer to migrate workloads using Terraform, IAM baselines, SOC 2 compliance, and Workload Identity Federation.",
            "url": "https://boards.greenhouse.io/apexcloud/jobs/101"
        },
        {
            "company_name": "Legacy General Services",
            "job_title": "Office Systems Assistant",
            "job_description": "Helpdesk support for localized hardware, desktop printers, and local networks.",
            "url": "https://jobs.lever.co/legacygen/202"
        }
    ]
    
    ingest_scraped_jobs(sample_payloads)