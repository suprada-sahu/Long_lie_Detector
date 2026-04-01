"""
app.py - Flask web application
──────────────────────────────
Routes:
  GET  /              → index (How it Works)
  GET  /dashboard     → analytics dashboard
  GET  /api/events    → JSON list of events
  GET  /api/kpis      → JSON KPI summary
  POST /api/seed      → insert sample data (mock mode helper)
"""

import json
from flask import Flask, render_template, jsonify, request

from config import MOCK_MODE, TEMPLATES_DIR, STATIC_DIR
from supabase_client import fetch_events, insert_event
from dashboard.analytics import (
    total_alerts, active_alerts, average_duration, max_duration,
)
from dashboard.charts import build_chart_data, to_json
from utils.logger import get_logger

log = get_logger(__name__)

app = Flask(
    __name__,
    template_folder=TEMPLATES_DIR,
    static_folder=STATIC_DIR,
)


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", mock_mode=MOCK_MODE)


@app.route("/dashboard")
def dashboard():
    events     = fetch_events()
    kpis       = _build_kpis(events)
    chart_data = to_json(build_chart_data(events))
    # Pass only the 20 most recent events to the table
    recent     = events[:20]
    return render_template(
        "dashboard.html",
        kpis=kpis,
        chart_data=chart_data,
        events=recent,
        mock_mode=MOCK_MODE,
    )


# ── API ───────────────────────────────────────────────────────────────────────

@app.route("/api/events")
def api_events():
    events = fetch_events()
    return jsonify(events)


@app.route("/api/kpis")
def api_kpis():
    events = fetch_events()
    return jsonify(_build_kpis(events))


@app.route("/api/seed", methods=["POST"])
def api_seed():
    """Insert sample CSV rows into Supabase (useful for first-time setup)."""
    import csv
    from config import SAMPLE_CSV
    inserted = 0
    with open(SAMPLE_CSV, newline="") as f:
        for row in csv.DictReader(f):
            row["duration_seconds"] = int(row["duration_seconds"])
            row["movement_score"]   = float(row["movement_score"])
            row["posture_score"]    = float(row["posture_score"])
            if insert_event(row):
                inserted += 1
    return jsonify({"inserted": inserted})


# ── Helper ────────────────────────────────────────────────────────────────────

def _build_kpis(events: list[dict]) -> dict:
    return {
        "total_alerts"    : total_alerts(events),
        "active_alerts"   : active_alerts(events),
        "average_duration": average_duration(events),
        "max_duration"    : max_duration(events),
    }


if __name__ == "__main__":
    log.info("Starting Flask dashboard on http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
