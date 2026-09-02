import json
import os
import requests
from typing import Dict, Any

class ContactResolver:
    def __init__(self, config_path: str = None):
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config.json")

        with open(config_path, "r") as f:
            config = json.load(f)
            
        active_key = config.get("active_profile", "gcp-secops-paul")
        self.profile = config["profiles"][active_key]
        self.apollo_api_key = os.getenv("APOLLO_API_KEY", None)

    def resolve_decision_maker(self, company_name: str, domain: str) -> Dict[str, str]:
        """Resolves target decision maker (CTO/VP Eng) via API or generates targeted OSINT Dorks."""
        # Method A: Free OSINT Dork Generation (Fallback)
        dork = f'site:linkedin.com/in ("CTO" OR "VP of Engineering" OR "Founder") AND "{company_name}"'
        
        contact = {
            "first_name": "CTO",
            "full_name": "Decision Maker",
            "title": "CTO / Head of Engineering",
            "email": f"contact@{domain}",
            "contact_dork": dork,
            "resolution_method": "OSINT_DORK"
        }

        # Method B: Apollo API Resolution (If API Key is Set)
        if self.apollo_api_key:
            try:
                url = "https://api.apollo.io/v1/people/match"
                headers = {"Content-Type": "application/json", "Cache-Control": "no-cache"}
                payload = {
                    "api_key": self.apollo_api_key,
                    "domain": domain,
                    "titles": ["CTO", "Chief Technology Officer", "VP of Engineering", "Co-Founder"]
                }
                response = requests.post(url, headers=headers, json=payload, timeout=5)
                if response.status_code == 200:
                    person = response.json().get("person", {})
                    if person:
                        contact["first_name"] = person.get("first_name", "CTO")
                        contact["full_name"] = person.get("name", "Decision Maker")
                        contact["title"] = person.get("title", "CTO")
                        contact["email"] = person.get("email", f"contact@{domain}")
                        contact["resolution_method"] = "APOLLO_API"
            except Exception:
                pass  # Fall back to OSINT Dork gracefully

        return contact

if __name__ == "__main__":
    resolver = ContactResolver()
    res = resolver.resolve_decision_maker("CloudScale Health", "cloudscalehealth.com")
    print("=" * 60)
    print("👤 VANGUARD CONTACT RESOLVER TEST OUTPUT")
    print("=" * 60)
    print(json.dumps(res, indent=2))
    print("=" * 60)