"""
dashboard/analytics.py
───────────────────────
Pure functions that crunch event data for the dashboard.
All functions accept a list[dict] so they work with both
real Supabase rows and the sample CSV.
"""

from collections import Counter
from datetime import datetime


def _safe_float(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_dt(iso_str: str):
    """Best-effort ISO timestamp parse."""
    if not iso_str:
        return None
    try:
        return datetime.fromisoformat(iso_str.replace("Z", ""))
    except ValueError:
        return None


# ── KPI helpers ───────────────────────────────────────────────────────────────

def total_alerts(events: list[dict]) -> int:
    return len(events)


def active_alerts(events: list[dict]) -> int:
    return sum(1 for e in events if e.get("status") == "active")


def average_duration(events: list[dict]) -> float:
    durations = [_safe_float(e.get("duration_seconds")) for e in events]
    durations  = [d for d in durations if d > 0]
    return round(sum(durations) / len(durations), 1) if durations else 0.0


def max_duration(events: list[dict]) -> float:
    durations = [_safe_float(e.get("duration_seconds")) for e in events]
    return max(durations, default=0.0)


# ── Chart data helpers (return JSON-serialisable structures) ──────────────────

def incidents_over_time(events: list[dict]) -> dict:
    """Group alerts by date → {date_str: count}."""
    counts: Counter = Counter()
    for e in events:
        dt = _parse_dt(e.get("timestamp_start", ""))
        if dt:
            counts[dt.strftime("%Y-%m-%d")] += 1
    sorted_keys = sorted(counts)
    return {"labels": sorted_keys, "values": [counts[k] for k in sorted_keys]}


def severity_distribution(events: list[dict]) -> dict:
    """Return counts per severity label."""
    counts: Counter = Counter(e.get("severity", "unknown") for e in events)
    labels = ["low", "medium", "high"]
    return {"labels": labels, "values": [counts.get(l, 0) for l in labels]}


def zone_distribution(events: list[dict]) -> dict:
    counts: Counter = Counter(e.get("zone", "unknown") for e in events)
    return {"labels": list(counts.keys()), "values": list(counts.values())}


def avg_duration_by_zone(events: list[dict]) -> dict:
    from collections import defaultdict
    zone_totals: dict = defaultdict(list)
    for e in events:
        zone = e.get("zone", "unknown")
        zone_totals[zone].append(_safe_float(e.get("duration_seconds")))
    labels = sorted(zone_totals)
    avgs   = [round(sum(v) / len(v), 1) for k in labels for v in [zone_totals[k]]]
    return {"labels": labels, "values": avgs}
