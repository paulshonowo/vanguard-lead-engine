import json
import os
from typing import Dict, List

class DorkBuilder:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Resolves path relative to vanguard package root
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config.json")

        with open(config_path, "r") as f:
            self.raw_config = json.load(f)
        
        active_key = self.raw_config.get("active_profile", "gcp-secops-paul")
        self.profile = self.raw_config["profiles"][active_key]

    def build_ats_dorks(self) -> List[str]:
        """Generates Google Dorks targeting unindexed/direct ATS postings."""
        sites = " OR ".join([f"site:{ats}" for ats in self.profile["ats_platforms"]])
        cloud = " OR ".join([f'"{c}"' for c in self.profile["target_cloud"]])
        frameworks = " OR ".join([f'"{f}"' for f in self.profile["compliance_frameworks"]])
        exclusions = " ".join([f'-"{ex}"' for ex in self.profile["exclusion_keywords"]])

        ats_dork = f"({sites}) ({cloud}) AND ({frameworks}) {exclusions}"
        return [ats_dork]

    def build_linkedin_dorks(self) -> List[str]:
        """Generates LinkedIn job search Dorks based on target headcount and roles."""
        cloud = " OR ".join([f'"{c}"' for c in self.profile["target_cloud"]])
        roles = " OR ".join([f'"{r}"' for r in self.profile["target_roles"]])
        min_hc = self.profile["firmographics"]["min_headcount"]
        max_hc = self.profile["firmographics"]["max_headcount"]
        
        headcount_filter = f'"{min_hc}..{max_hc} employees"'
        linkedin_dork = f'site:linkedin.com/jobs ({cloud}) AND ({roles}) AND ({headcount_filter})'
        return [linkedin_dork]

    def get_all_queries(self) -> Dict[str, List[str]]:
        return {
            "ats_dorks": self.build_ats_dorks(),
            "linkedin_dorks": self.build_linkedin_dorks()
        }

if __name__ == "__main__":
    builder = DorkBuilder()
    queries = builder.get_all_queries()
    print("=" * 60)
    print("🔍 VANGUARD GENERATED OSINT DORKS")
    print("=" * 60)
    print("\n[1] ATS Target Dork:")
    print(queries["ats_dorks"][0])
    print("\n[2] LinkedIn Headcount Filter Dork:")
    print(queries["linkedin_dorks"][0])
    print("=" * 60)