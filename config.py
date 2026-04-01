"""
config.py - Central configuration for the Long-Lie Detection System.
All tunable parameters live here so you only need to change one file.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Supabase ──────────────────────────────────────────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# ── App behaviour ─────────────────────────────────────────────────────────────
# Run without Supabase / webcam (uses sample CSV data)
MOCK_MODE = os.getenv("MOCK_MODE", "true").lower() == "true"

# ── Detection thresholds ──────────────────────────────────────────────────────
# Seconds a person must stay "down" before an alert is raised
LONG_LIE_THRESHOLD_SECONDS = int(os.getenv("LONG_LIE_THRESHOLD", "30"))

# Frames per second assumed for the motion tracker
ASSUMED_FPS = 15

# How many consecutive frames below this motion score counts as "still"
MOTION_STILLNESS_THRESHOLD = 5.0   # pixel-diff units

# Posture score below this means person is considered "down"
POSTURE_DOWN_THRESHOLD = 0.4       # 0 = fully down, 1 = fully upright

# ── Alert severity levels ─────────────────────────────────────────────────────
def get_severity(duration_seconds: int) -> str:
    if duration_seconds < 60:
        return "low"
    elif duration_seconds < 180:
        return "medium"
    else:
        return "high"

# ── Zones / rooms ─────────────────────────────────────────────────────────────
DEFAULT_ZONE = os.getenv("ZONE", "living_room")
AVAILABLE_ZONES = ["living_room", "bedroom", "bathroom", "kitchen", "hallway"]

# ── Webcam ────────────────────────────────────────────────────────────────────
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
FRAME_WIDTH  = 640
FRAME_HEIGHT = 480

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR          = os.path.dirname(__file__)
SAMPLE_CSV        = os.path.join(BASE_DIR, "data", "sample_events.csv")
STATIC_DIR        = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR     = os.path.join(BASE_DIR, "templates")
