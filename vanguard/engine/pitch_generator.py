# ~/sentinel-ingress/vanguard/engine/pitch_generator.py

from typing import Dict, Any

class PitchGenerator:
    @staticmethod
    def generate_email(lead: Dict[str, Any]) -> str:
        company = lead.get("company_name", "your team")
        
        # Identify specific framework from job description
        frameworks = ["SOC 2", "ISO 27001", "HIPAA", "ISO 42001"]
        target_fw = "SOC 2 or ISO 27001"
        for fw in frameworks:
            if fw.lower() in lead.get("job_description", "").lower():
                target_fw = fw
                break

        pitch = f"""
Subject: GCP Security & IAM Baseline for {company}'s {target_fw} audit

Hello {company} Engineering Team,

Noticed {company} is expanding its engineering team while scaling on Google Cloud Platform—congrats on the recent growth.

When scaling B2B SaaS applications toward {target_fw} readiness, fast-growing teams often accumulate invisible GCP security technical debt—such as static service account keys in CI/CD pipelines, overly broad IAM roles, or unencrypted storage buckets.

I specialize in deploying automated, zero-trust GCP architecture baselines using Terraform. In a short engagement, I can implement:

1. Keyless CI/CD Pipelines: Replacing static service account JSON keys with Workload Identity Federation (WIF).
2. Preventive Org Guardrails: Terraform-enforced organization policies blocking public bucket access and unapproved external IPs.
3. Private Network Perimeters: Dynamic VPCs, Cloud NAT, and IAP-only ingress for zero-trust compute environments.

If you are currently preparing for upcoming compliance audits or hardening your cloud environment, I’d be glad to share a sample architectural framework.

Best regards,

Paul Shonowo
GCP Cloud Security & Infrastructure Architect
github.com/paulshonowo
""".strip()
        return pitch


if __name__ == "__main__":
    test_qualified_lead = {
        "company_name": "CloudScale Health",
        "job_description": "We build on Google Cloud Platform (GCP) and need to prepare for our upcoming SOC 2 Type II audit."
    }
    print("=" * 60)
    print("✉️ VANGUARD PITCH GENERATOR TEST OUTPUT")
    print("=" * 60)
    print(PitchGenerator.generate_email(test_qualified_lead))
    print("=" * 60)