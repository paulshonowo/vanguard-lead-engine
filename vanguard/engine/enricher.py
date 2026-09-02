import json
import os
import dns.resolver
from typing import Dict, Any

class LeadEnricher:
    def __init__(self, config_path: str = None):
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config.json")

        with open(config_path, "r") as f:
            config = json.load(f)
            
        active_key = config.get("active_profile", "gcp-secops-paul")
        self.profile = config["profiles"][active_key]
        self.weights = self.profile["lead_scoring_weights"]

    def check_google_workspace_dns(self, domain: str) -> bool:
        """Inspects DNS MX records to verify if the domain uses Google Workspace."""
        try:
            answers = dns.resolver.resolve(domain, 'MX')
            for rdata in answers:
                exchange = str(rdata.exchange).lower()
                if "google" in exchange or "aspmx" in exchange:
                    return True
        except Exception:
            pass
        return False

    def score_lead(self, raw_lead: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates a weighted 0-100 Vanguard Lead Score based on firmographics & tech stack."""
        score = 0
        breakdown = {}

        # 1. Tech Stack Check (GCP in description or Google Workspace via DNS)
        uses_gsuite = self.check_google_workspace_dns(raw_lead.get("domain", ""))
        gcp_in_job = any(cloud.lower() in raw_lead.get("job_description", "").lower() 
                         for cloud in self.profile["target_cloud"])

        if uses_gsuite or gcp_in_job:
            score += self.weights["gcp_confirmed"]
            breakdown["gcp_confirmed"] = self.weights["gcp_confirmed"]

        # 2. Explicit Compliance Needs
        has_compliance = any(fw.lower() in raw_lead.get("job_description", "").lower() 
                             for fw in self.profile["compliance_frameworks"])
        if has_compliance:
            score += self.weights["compliance_need_explicit"]
            breakdown["compliance_need_explicit"] = self.weights["compliance_need_explicit"]

        # 3. Absence of Dedicated Security Leadership
        has_ciso = any(ex.lower() in raw_lead.get("job_description", "").lower() 
                       for ex in self.profile["exclusion_keywords"])
        if not has_ciso:
            score += self.weights["no_dedicated_security_team"]
            breakdown["no_dedicated_security_team"] = self.weights["no_dedicated_security_team"]

        # 4. Target Headcount Range (30 - 150)
        headcount = raw_lead.get("estimated_headcount", 0)
        min_hc = self.profile["firmographics"]["min_headcount"]
        max_hc = self.profile["firmographics"]["max_headcount"]
        if min_hc <= headcount <= max_hc:
            score += self.weights["headcount_in_range"]
            breakdown["headcount_in_range"] = self.weights["headcount_in_range"]

        # 5. Recent Funding
        if raw_lead.get("funding_age_days", 999) <= self.profile["firmographics"]["max_funding_age_days"]:
            score += self.weights["recent_funding"]
            breakdown["recent_funding"] = self.weights["recent_funding"]

        enriched_lead = raw_lead.copy()
        
        # Ensure URLs are formatted cleanly
        domain = raw_lead.get("domain", "")
        enriched_lead["company_url"] = raw_lead.get("company_url", f"https://{domain}" if domain else "")
        enriched_lead["job_url"] = raw_lead.get("job_url", "")
        
        enriched_lead["lead_score"] = score
        enriched_lead["score_breakdown"] = breakdown
        enriched_lead["is_qualified"] = score >= 70

        return enriched_lead


if __name__ == "__main__":
    enricher = LeadEnricher()
    
    # Test Payload: High-Value Target with URLs
    test_lead = {
        "company_name": "CloudScale Health",
        "domain": "google.com",
        "company_url": "https://cloudscalehealth.com",
        "job_url": "https://jobs.lever.co/cloudscalehealth/devops-lead-12345",
        "job_title": "Senior DevOps Engineer",
        "job_description": "We build on Google Cloud Platform (GCP) and need to prepare for our upcoming SOC 2 Type II audit. Looking for someone to manage Terraform and IAM.",
        "estimated_headcount": 85,
        "funding_age_days": 45
    }

    result = enricher.score_lead(test_lead)
    print("=" * 60)
    print("📊 VANGUARD ENRICHER TEST OUTPUT (WITH URL TRACKING)")
    print("=" * 60)
    print(f"Company: {result['company_name']}")
    print(f"Domain: {result['domain']}")
    print(f"Company URL: {result['company_url']}")
    print(f"Job Post URL: {result['job_url']}")
    print(f"Vanguard Score: {result['lead_score']}/100")
    print(f"Qualified: {'✅ YES' if result['is_qualified'] else '❌ NO'}")
    print(f"Score Breakdown: {json.dumps(result['score_breakdown'], indent=2)}")
    print("=" * 60)