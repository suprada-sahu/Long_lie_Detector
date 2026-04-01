"""
detector/pose_detector.py
─────────────────────────
Lightweight posture estimator using OpenCV background subtraction +
bounding-box aspect ratio heuristic.

Strategy
--------
We detect a person's bounding box in each frame using a simple
background-subtraction MOG2 algorithm. If the bounding box is wider
than it is tall (aspect ratio < RATIO_THRESHOLD) the person is
considered to be "down" (lying / fallen). No GPU or heavy model needed.

posture_score: float in [0.0, 1.0]
  1.0 = clearly upright  |  0.0 = clearly horizontal
"""

import cv2
import numpy as np

# If width/height ratio > this, the bounding box is landscape → person down
RATIO_THRESHOLD = 1.1   # width > 1.1 × height → "horizontal"
MIN_BLOB_AREA   = 3_000  # ignore small blobs (noise / pets)


class PoseDetector:
    def __init__(self):
        # MOG2 is fast and works well for indoor static cameras
        self._bg = cv2.createBackgroundSubtractorMOG2(
            history=200, varThreshold=50, detectShadows=False
        )

    def analyse(self, frame: np.ndarray) -> dict:
        """
        Run posture analysis on one BGR frame.

        Returns
        -------
        dict with keys:
          posture_score  : float  – 1 upright, 0 lying
          is_down        : bool
          bounding_box   : (x, y, w, h) | None
          annotated_frame: BGR frame with overlay drawn
        """
        fg_mask  = self._bg.apply(frame)
        fg_mask  = cv2.medianBlur(fg_mask, 5)
        contours, _ = cv2.findContours(
            fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        best_box   = None
        best_area  = 0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < MIN_BLOB_AREA:
                continue
            if area > best_area:
                best_area = area
                best_box  = cv2.boundingRect(cnt)

        posture_score = 1.0  # default: assume upright
        is_down       = False
        annotated     = frame.copy()

        if best_box is not None:
            x, y, w, h = best_box
            ratio = w / max(h, 1)

            # Score: 1 when very tall, 0 when very wide
            # Clamp to [0, 1] – ratio 0.5 = very upright, 2.0 = very horizontal
            posture_score = float(np.clip(1.0 - (ratio - 0.5) / 1.5, 0.0, 1.0))
            is_down       = ratio > RATIO_THRESHOLD

            colour = (0, 0, 220) if is_down else (0, 200, 60)
            label  = f"DOWN ({ratio:.2f})" if is_down else f"OK ({ratio:.2f})"
            cv2.rectangle(annotated, (x, y), (x + w, y + h), colour, 2)
            cv2.putText(annotated, label, (x, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2)

        return {
            "posture_score" : round(posture_score, 3),
            "is_down"       : is_down,
            "bounding_box"  : best_box,
            "annotated_frame": annotated,
        }
