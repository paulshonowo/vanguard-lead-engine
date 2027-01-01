# vanguard/engine/sheets_sync.py

import os
import subprocess
import gspread
from google.oauth2.credentials import Credentials
from typing import List, Dict, Any, Optional


class SheetsSync:
    def __init__(
        self,
        sheet_name: str = "Vanguard GCP Leads CRM",
        spreadsheet_id: Optional[str] = None,
        tab_name: str = "RAW_DATA",
    ):
        self.sheet_name = sheet_name
        self.spreadsheet_id = spreadsheet_id
        self.tab_name = tab_name
        self.client = None

    def authenticate(self):
        """Authenticates keylessly by impersonating the output Service Account with explicit Drive scopes."""
        sa_email = os.environ.get(
            "VANGUARD_SHEETS_SA",
            "vanguard-sheets-sa@cloud-scraper-prod.iam.gserviceaccount.com",
        )
        scopes = "https://www.googleapis.com/auth/drive,https://www.googleapis.com/auth/spreadsheets"

        try:
            token = subprocess.check_output(
                [
                    "gcloud", "auth", "print-access-token",
                    f"--impersonate-service-account={sa_email}",
                    f"--scopes={scopes}",
                ],
                text=True,
            ).strip()

            credentials = Credentials(token=token)
            self.client = gspread.authorize(credentials)
        except Exception as e:
            print(f"⚠️  Sheets Impersonation Warning: {e}")

    def _open_worksheet(self):
        """Opens target spreadsheet by ID (preferred) or title, returning the target tab."""
        if self.spreadsheet_id:
            wb = self.client.open_by_key(self.spreadsheet_id)
            try:
                return wb.worksheet(self.tab_name)
            except gspread.WorksheetNotFound:
                return wb.sheet1
        return self.client.open(self.sheet_name).sheet1

    def sync_leads(self, leads: List[Dict[str, Any]]) -> bool:
        """Appends deduplicated, qualified leads directly to the Google Sheet."""
        if not self.client:
            self.authenticate()

        if not self.client:
            print("❌ Sheets Sync Failed: Could not authenticate.")
            return False

        try:
            sheet = self._open_worksheet()

            existing_records = sheet.get_all_values()
            if not existing_records:
                sheet.append_row([
                    "Timestamp", "Company Name", "Domain", "Score", "Tier",
                    "Title", "Email Pattern", "LinkedIn Dork", "Job Title",
                    "Direct Source Link", "Pitch Draft",
                ])
                seen_links = set()
            else:
                # Deduplicate on Direct Source Link (col J / index 9) or Company Name (col B / index 1)
                seen_links = {
                    (row[9].strip() if len(row) > 9 and row[9].strip() else row[1].strip())
                    for row in existing_records[1:]
                    if len(row) > 1
                }

            pushed = 0
            for lead in leads:
                source_url = (lead.get("job_url") or lead.get("company_url") or "").strip()
                dedupe_key = source_url or lead.get("company_name", "").strip()
                if dedupe_key in seen_links:
                    continue

                score = lead.get("lead_score", 0)
                tier = "Hot" if score >= 80 else "Warm"

                sheet.append_row([
                    lead.get("timestamp", ""),
                    lead.get("company_name", ""),
                    lead.get("domain", ""),
                    score,
                    tier,
                    lead.get("contact_title", "CTO / VP Eng"),
                    lead.get("contact_email", ""),
                    lead.get("contact_dork", ""),
                    lead.get("job_title", ""),
                    source_url,
                    lead.get("pitch_draft", ""),
                ])
                seen_links.add(dedupe_key)
                pushed += 1

            target = self.spreadsheet_id or self.sheet_name
            print(f"✅ Successfully synced {pushed} new lead(s) to '{target}' (skipped {len(leads) - pushed} duplicates).")
            return True
        except Exception as e:
            print(f"❌ Google Sheets Sync Warning: {e}")
            return False
