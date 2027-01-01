# app.py

import glob
import json
import os
from flask import Flask, request, jsonify
from vanguard.main_pipeline import run_vanguard_pipeline
from vanguard.scraper_hook import ingest_scraped_jobs

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def run_engine():
    """Single-run endpoint triggered via HTTP by Cloud Scheduler or payload POSTs."""
    try:
        data = request.get_json(silent=True) or {}
        jobs = data.get("jobs", None)

        if jobs:
            print("🚀 Executing Vanguard via incoming payload POST...")
            results = ingest_scraped_jobs(jobs)
        else:
            print("🚀 Executing scheduled Vanguard OSINT search run...")
            results = run_vanguard_pipeline(sync_sheets=True)

        return jsonify({"status": "success", "results": results}), 200
    except Exception as e:
        print(f"❌ Vanguard execution failed: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/run-clients", methods=["POST"])
def run_all_clients():
    """Loops through all active clients/*.json configs and routes scored leads to each client's Sheet."""
    try:
        data = request.get_json(silent=True) or {}
        jobs = data.get("jobs", None)
        sync = data.get("sync_sheets", True)

        summary = []
        for path in sorted(glob.glob("clients/*.json")):
            if os.path.basename(path).startswith("_"):
                continue  # skip template files like _sample_b2b_saas.json

            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)

            if cfg.get("status") != "active":
                continue

            leads = run_vanguard_pipeline(raw_batch=jobs, sync_sheets=sync, client_config=cfg)
            summary.append({
                "client_id": cfg.get("client_id"),
                "qualified_count": len(leads),
                "spreadsheet_id": cfg.get("spreadsheet_id"),
            })

        return jsonify({"status": "success", "clients_processed": summary}), 200
    except Exception as e:
        print(f"❌ Multi-client run failed: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
