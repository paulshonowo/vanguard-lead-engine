# ~/sentinel-ingress/vanguard/engine/sheets_sync.py

import os
import subprocess
import gspread
from google.oauth2.credentials import Credentials
from typing import List, Dict, Any

class SheetsSync:
    def __init__(self, sheet_name: str = "Vanguard GCP Leads CRM"):
        self.sheet_name = sheet_name
        self.client = None

    def authenticate(self):
        """Authenticates keylessly by impersonating the output Service Account with explicit Drive scopes."""
        sa_email = "vanguard-sheets-sa@cloud-scraper-prod.iam.gserviceaccount.com"
        scopes = "https://www.googleapis.com/auth/drive,https://www.googleapis.com/auth/spreadsheets"
        
        try:
            # Request explicit OAuth scopes during token impersonation
            token = subprocess.check_output(
                [
                    "gcloud", "auth", "print-access-token",
                    f"--impersonate-service-account={sa_email}",
                    f"--scopes={scopes}"
                ], 
                text=True
            ).strip()

            credentials = Credentials(token=token)
            self.client = gspread.authorize(credentials)
        except Exception as e:
            print(f"⚠️ Sheets Impersonation Warning: {e}")

    def sync_leads(self, leads: List[Dict[str, Any]]) -> bool:
        """Appends qualified leads directly to the Google Sheet."""
        if not self.client:
            self.authenticate()
        
        if not self.client:
            print("❌ Sheets Sync Failed: Could not authenticate.")
            return False

        try:
            sheet = self.client.open(self.sheet_name).sheet1
            
            # Ensure Header Exists
            existing_records = sheet.get_all_values()
            if not existing_records:
                sheet.append_row([
                    "Timestamp", "Company Name", "Domain", "Score", 
                    "Title", "Email Pattern", "LinkedIn Dork", "Job Title", "Pitch Draft"
                ])

            for lead in leads:
                sheet.append_row([
                    lead.get("timestamp", ""),
                    lead.get("company_name", ""),
                    lead.get("domain", ""),
                    lead.get("lead_score", 0),
                    lead.get("contact_title", "CTO / VP Eng"),
                    lead.get("contact_email", ""),
                    lead.get("contact_dork", ""),
                    lead.get("job_title", ""),
                    lead.get("pitch_draft", "")
                ])
            print(f"✅ Successfully synced {len(leads)} lead(s) to Google Sheet: '{self.sheet_name}'")
            return True
        except Exception as e:
            print(f"❌ Google Sheets Sync Warning: {e}")
            return False