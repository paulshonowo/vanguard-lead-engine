# ~/sentinel-ingress/app.py

import os
from flask import Flask, request, jsonify
from vanguard.main_pipeline import run_vanguard_pipeline
from vanguard.scraper_hook import ingest_scraped_jobs

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def run_engine():
    """Triggered via HTTP by Cloud Scheduler or direct API payload posts."""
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

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)