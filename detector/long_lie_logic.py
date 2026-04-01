"""
detector/long_lie_logic.py
──────────────────────────
State machine that decides when to raise a "long-lie" alert.

States
------
IDLE       → person is upright / not detected
DOWN       → person appears to be on the floor; timer running
ALERTING   → person has been down past threshold; alert fired

Transitions
-----------
IDLE  ──(is_down=True)──→ DOWN
DOWN  ──(timer ≥ threshold)──→ ALERTING  (fires on_alert callback)
DOWN  ──(is_down=False)──→ IDLE
ALERTING ──(is_down=False)──→ IDLE
"""

import time
from config import LONG_LIE_THRESHOLD_SECONDS, MOTION_STILLNESS_THRESHOLD
from config import get_severity, DEFAULT_ZONE
from utils.helpers import new_event_id, now_iso
from utils.logger import get_logger

log = get_logger(__name__)


class LongLieStateMachine:
    IDLE      = "idle"
    DOWN      = "down"
    ALERTING  = "alerting"

    def __init__(self, on_alert=None, zone: str = DEFAULT_ZONE):
        """
        on_alert: callable(event: dict) – called once when threshold is crossed
        zone    : room label stored in the event record
        """
        self.state        = self.IDLE
        self.on_alert     = on_alert or (lambda e: None)
        self.zone         = zone
        self._down_since  = None   # epoch timestamp when person went down
        self._event_id    = None

    def update(self, is_down: bool, posture_score: float,
               movement_score: float) -> dict:
        """
        Feed one frame's analysis result.

        Returns a status dict with keys:
          state, down_duration_seconds, alert_fired
        """
        now   = time.time()
        alert_fired = False

        if self.state == self.IDLE:
            if is_down and movement_score < MOTION_STILLNESS_THRESHOLD * 4:
                self.state       = self.DOWN
                self._down_since = now
                self._event_id   = new_event_id()
                log.info(f"State → DOWN  (event {self._event_id})")

        elif self.state == self.DOWN:
            if not is_down:
                log.info("State → IDLE  (person got up)")
                self.state       = self.IDLE
                self._down_since = None
            else:
                elapsed = now - self._down_since
                if elapsed >= LONG_LIE_THRESHOLD_SECONDS:
                    self.state = self.ALERTING
                    alert_fired = True
                    event = self._build_event(
                        posture_score, movement_score, elapsed
                    )
                    log.warning(f"ALERT raised – duration {elapsed:.0f}s")
                    self.on_alert(event)

        elif self.state == self.ALERTING:
            if not is_down:
                log.info("State → IDLE  (person got up after alert)")
                self.state       = self.IDLE
                self._down_since = None

        elapsed = (now - self._down_since) if self._down_since else 0.0

        return {
            "state"                : self.state,
            "down_duration_seconds": round(elapsed, 1),
            "alert_fired"          : alert_fired,
        }

    def _build_event(self, posture_score: float,
                     movement_score: float, duration: float) -> dict:
        ts_start = self._down_since
        ts_end   = ts_start + duration
        import datetime
        def epoch_to_iso(t):
            return datetime.datetime.utcfromtimestamp(t).isoformat()

        return {
            "event_id"        : self._event_id,
            "user_id"         : "resident_001",
            "timestamp_start" : epoch_to_iso(ts_start),
            "timestamp_end"   : epoch_to_iso(ts_end),
            "duration_seconds": round(duration),
            "severity"        : get_severity(round(duration)),
            "zone"            : self.zone,
            "status"          : "active",
            "movement_score"  : round(movement_score, 2),
            "posture_score"   : round(posture_score, 3),
        }
