"""
detector/motion_tracker.py
──────────────────────────
Tracks pixel-level motion between consecutive frames.

movement_score: float
  0   = completely still
  100 = high movement

A low movement_score combined with is_down=True is what triggers
the long-lie alarm.
"""

import cv2
import numpy as np


class MotionTracker:
    def __init__(self, history: int = 8):
        self._prev_gray  = None
        self._scores     = []   # rolling window
        self._history    = history

    def update(self, frame: np.ndarray) -> float:
        """
        Compute motion score for the current frame.
        Returns movement_score in [0, 100].
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (9, 9), 0)

        if self._prev_gray is None:
            self._prev_gray = gray
            return 0.0

        diff  = cv2.absdiff(self._prev_gray, gray)
        score = float(np.mean(diff))          # average pixel change 0-255
        score = min(score * 4.0, 100.0)       # scale to 0-100

        self._scores.append(score)
        if len(self._scores) > self._history:
            self._scores.pop(0)

        self._prev_gray = gray
        return round(float(np.mean(self._scores)), 2)
