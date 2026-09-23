import cv2
import sys
import time
import logging
from config import Config
from camera import ThreadedCamera
from detector import FireSmokeDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DesktopApp")

def main():
    print("=" * 60)
    print("🔥 GuardianAI - Fire & Smoke Detection System (Desktop Mode)")
    print("=" * 60)

    config = Config()
    detector = FireSmokeDetector(config)
    camera = ThreadedCamera(config.VIDEO_SOURCE)

    print("System active. Press 'q' in the window to quit.")

    try:
        while True:
            ret, frame = camera.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            processed_frame, status = detector.detect(frame)

            cv2.imshow("GuardianAI - Fire & Smoke Detection System", processed_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("Exiting system...")
                break

            # Check if OpenCV window was closed
            if cv2.getWindowProperty("GuardianAI - Fire & Smoke Detection System", cv2.WND_PROP_VISIBLE) < 1:
                break

    except KeyboardInterrupt:
        print("\nKeyboard Interrupt received. Stopping...")
    finally:
        camera.stop()
        cv2.destroyAllWindows()
        print("System stopped cleanly.")

if __name__ == '__main__':
    main()
