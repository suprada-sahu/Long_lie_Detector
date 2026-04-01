"""
supabase_client.py - Thin wrapper around the Supabase Python client.
Falls back gracefully when MOCK_MODE is True or credentials are missing.
"""

from config import SUPABASE_URL, SUPABASE_KEY, MOCK_MODE
from utils.logger import get_logger

log = get_logger(__name__)

_client = None  # lazily initialised


def get_client():
    """Return a Supabase client, or None in mock mode."""
    global _client
    if MOCK_MODE:
        return None
    if _client is not None:
        return _client
    if not SUPABASE_URL or not SUPABASE_KEY:
        log.warning("Supabase credentials missing – running in mock mode.")
        return None
    try:
        from supabase import create_client
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
        log.info("Supabase client created successfully.")
        return _client
    except Exception as exc:
        log.error(f"Could not create Supabase client: {exc}")
        return None


def insert_event(event: dict) -> bool:
    """
    Insert one alert event into the 'long_lie_events' table.
    Returns True on success, False on failure / mock mode.
    """
    client = get_client()
    if client is None:
        log.info(f"[MOCK] Would insert event: {event}")
        return False
    try:
        client.table("long_lie_events").insert(event).execute()
        log.info(f"Event saved to Supabase: {event.get('event_id')}")
        return True
    except Exception as exc:
        log.error(f"Failed to insert event: {exc}")
        return False


def fetch_events(limit: int = 200) -> list[dict]:
    """
    Fetch recent alert events for the dashboard.
    Returns sample data when in mock mode.
    """
    client = get_client()
    if client is None:
        return _load_sample_data()
    try:
        resp = (
            client.table("long_lie_events")
            .select("*")
            .order("timestamp_start", desc=True)
            .limit(limit)
            .execute()
        )
        return resp.data or []
    except Exception as exc:
        log.error(f"Failed to fetch events: {exc}")
        return _load_sample_data()


def _load_sample_data() -> list[dict]:
    """Load the bundled sample CSV as a list of dicts."""
    import csv, os
    from config import SAMPLE_CSV
    if not os.path.exists(SAMPLE_CSV):
        return []
    with open(SAMPLE_CSV, newline="") as f:
        return list(csv.DictReader(f))
