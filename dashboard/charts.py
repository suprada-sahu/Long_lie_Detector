"""
dashboard/charts.py
────────────────────
Converts analytics output into Chart.js-ready payload dicts.
Returned dicts are passed to json.dumps() and injected into templates.
"""

import json
from dashboard.analytics import (
    incidents_over_time, severity_distribution,
    zone_distribution, avg_duration_by_zone,
)


def build_chart_data(events: list[dict]) -> dict:
    """Return all chart datasets as one JSON-serialisable dict."""
    return {
        "incidents_over_time"  : incidents_over_time(events),
        "severity_distribution": severity_distribution(events),
        "zone_distribution"    : zone_distribution(events),
        "avg_duration_by_zone" : avg_duration_by_zone(events),
    }


def to_json(data: dict) -> str:
    return json.dumps(data, default=str)
