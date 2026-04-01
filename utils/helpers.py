"""utils/helpers.py - Small utility functions."""

import uuid
import datetime


def new_event_id() -> str:
    return str(uuid.uuid4())


def now_iso() -> str:
    return datetime.datetime.utcnow().isoformat()


def seconds_to_human(seconds: float) -> str:
    seconds = int(seconds)
    m, s = divmod(seconds, 60)
    if m:
        return f"{m}m {s}s"
    return f"{s}s"
