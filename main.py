"""
main.py - Computer Vision detection loop
─────────────────────────────────────────
Run this script to start live webcam detection.
If no webcam is found (or MOCK_MODE=true) it prints simulated events.

Usage:
    python main.py                  # live webcam
    python main.py --mock           # simulated events, no webcam needed
    python main.py --video data.fall_vid.mp4 # use a video file instead of webcam
"""

import argparse
import time
import sys

from config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, MOCK_MODE
from detector.pose_detector  import PoseDetector
from detector.motion_tracker import MotionTracker
from detector.long_lie_logic import LongLieStateMachine
from supabase_client         import insert_event
from utils.logger            import get_logger
from utils.helpers           import seconds_to_human

log = get_logger("main")


def on_alert_fired(event: dict):
    """Callback – called by the state machine when a long-lie is detected."""
    log.warning("=" * 60)
    log.warning("⚠  LONG-LIE ALERT RAISED")
    log.warning(f"   Zone     : {event['zone']}")
    log.warning(f"   Duration : {seconds_to_human(event['duration_seconds'])}")
    log.warning(f"   Severity : {event['severity'].upper()}")
    log.warning(f"   Event ID : {event['event_id']}")
    log.warning("=" * 60)
    insert_event(event)


def run_live(source):
    """Main detection loop using OpenCV."""
    try:
        import cv2
    except ImportError:
        log.error("OpenCV not installed. Run: pip install opencv-python")
        sys.exit(1)

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        log.error(f"Cannot open video source: {source}")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    pose_det = PoseDetector()
    motion   = MotionTracker()
    fsm      = LongLieStateMachine(on_alert=on_alert_fired)

    log.info("Detection started. Press Q in the video window to quit.")

    while True:
        ok, frame = cap.read()
        if not ok:
            log.info("End of video / stream.")
            break

        pose_result    = pose_det.analyse(frame)
        movement_score = motion.update(frame)
        fsm_status     = fsm.update(
            is_down       = pose_result["is_down"],
            posture_score = pose_result["posture_score"],
            movement_score= movement_score,
        )

        # ── Overlay HUD ───────────────────────────────────────────────────────
        annotated = pose_result["annotated_frame"]
        state_colour = {
            "idle"     : (0, 200, 60),
            "down"     : (0, 165, 255),
            "alerting" : (0, 0, 220),
        }.get(fsm_status["state"], (200, 200, 200))

        lines = [
            f"State  : {fsm_status['state'].upper()}",
            f"Motion : {movement_score:.1f}",
            f"Posture: {pose_result['posture_score']:.2f}",
            f"Down   : {seconds_to_human(fsm_status['down_duration_seconds'])}",
        ]
        for i, line in enumerate(lines):
            cv2.putText(annotated, line, (10, 25 + i * 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, state_colour, 2)

        cv2.imshow("Long-Lie Detector", annotated)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


def run_mock():
    """Simulate a detection session without a webcam."""
    import random, math
    log.info("Running in MOCK simulation mode (no webcam needed).")
    log.info("Simulating a person going down and staying there...")

    fsm = LongLieStateMachine(on_alert=on_alert_fired)

    for tick in range(120):   # 120 'frames'
        # Simulate: person down from tick 10 onwards
        is_down       = tick >= 10
        posture_score = 0.15 if is_down else 0.85
        movement_score= max(0, random.gauss(0.5, 0.3)) if is_down else random.gauss(8, 2)

        result = fsm.update(is_down, posture_score, movement_score)
        log.info(
            f"tick={tick:3d}  state={result['state']:<10}  "
            f"down={seconds_to_human(result['down_duration_seconds']):<6}  "
            f"motion={movement_score:.2f}"
        )
        time.sleep(0.5)   # 0.5 s per tick → threshold hit around tick 70

    log.info("Mock simulation complete.")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Long-Lie Detector")
    parser.add_argument("--mock",  action="store_true", help="Simulate without webcam")
    parser.add_argument("--video", type=str, default="D:/Codes Attack/long_lie_detector/data/fall_vid.mp4", help="Path to video file")
    args = parser.parse_args()

    if args.mock or MOCK_MODE:
        run_mock()
    elif args.video:
        run_live(args.video)
    else:
        run_live(CAMERA_INDEX)
