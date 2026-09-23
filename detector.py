import cv2
import numpy as np
import os
import time
import logging
from datetime import datetime
from config import Config
from notifier import NotificationManager

logger = logging.getLogger("FireSmokeDetector")

class FireSmokeDetector:
    def __init__(self, config=Config):
        self.config = config
        self.notifier = NotificationManager(config)
        self.yolo_model = None
        self.last_saved_time = 0
        self.save_cooldown = 3.0
        self.roi_exclusions = getattr(config, 'ROI_EXCLUSIONS', [])

        # HSV Color Ranges
        self.lower_fire = np.array([0, 50, 50])
        self.upper_fire = np.array([35, 255, 255])
        self.lower_smoke = np.array([0, 0, 50])
        self.upper_smoke = np.array([180, 50, 220])

        self._init_yolo_model()

    def _init_yolo_model(self):
        try:
            from ultralytics import YOLO
            model_path = self.config.YOLO_MODEL_PATH
            logger.info(f"Loading YOLO model from: {model_path}")
            self.yolo_model = YOLO(model_path)
            logger.info("YOLOv8 AI Model loaded successfully!")
        except Exception as e:
            logger.warning(f"Failed to load YOLO model ({e}). System operating in HSV Hybrid Mode.")
            self.yolo_model = None

    def set_roi_exclusions(self, exclusions):
        """Update ROI exclusion bounding boxes [[x1, y1, x2, y2], ...]"""
        self.roi_exclusions = exclusions
        logger.info(f"Updated ROI Exclusions: {self.roi_exclusions}")

    def _is_excluded(self, x1, y1, x2, y2):
        """Check if bounding box center falls inside any ROI exclusion zone."""
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        for zone in self.roi_exclusions:
            if len(zone) == 4:
                ex1, ey1, ex2, ey2 = zone
                if ex1 <= cx <= ex2 and ey1 <= cy <= ey2:
                    return True
        return False

    def detect(self, frame):
        """
        Perform detection on frame with ROI Exclusion Zone filtering.
        Returns: (processed_frame, status_dict)
        """
        if frame is None:
            return None, {"detected": False, "fire": False, "smoke": False, "confidence": 0.0, "objects": []}

        frame_resized = cv2.resize(frame, (800, 600))
        status = {
            "fire": False,
            "smoke": False,
            "detected": False,
            "confidence": 0.0,
            "objects": []
        }

        detected_objects = []
        max_confidence = 0.0

        # Draw ROI Exclusion Zones if configured
        for zone in self.roi_exclusions:
            if len(zone) == 4:
                ex1, ey1, ex2, ey2 = zone
                cv2.rectangle(frame_resized, (ex1, ey1), (ex2, ey2), (255, 191, 0), 2)
                cv2.putText(frame_resized, "ROI EXCLUSION", (ex1 + 5, max(ey1 - 5, 15)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 191, 0), 1)

        # --- 1. YOLOv8 Deep Learning Detection ---
        if self.yolo_model is not None:
            try:
                results = self.yolo_model(frame_resized, conf=self.config.CONFIDENCE_THRESHOLD, verbose=False)
                for r in results:
                    boxes = r.boxes
                    for box in boxes:
                        cls_id = int(box.cls[0])
                        class_name = self.yolo_model.names[cls_id].lower()
                        conf = float(box.conf[0])

                        is_fire = "fire" in class_name or "flame" in class_name
                        is_smoke = "smoke" in class_name or "fog" in class_name

                        if is_fire or is_smoke:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])

                            # Skip if inside ROI exclusion zone
                            if self._is_excluded(x1, y1, x2, y2):
                                cv2.rectangle(frame_resized, (x1, y1), (x2, y2), (255, 191, 0), 2)
                                cv2.putText(frame_resized, "EXCLUDED (ROI)", (x1, max(y1 - 5, 20)),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 191, 0), 2)
                                continue

                            if conf > max_confidence:
                                max_confidence = conf

                            if is_fire:
                                status["fire"] = True
                                label = f"FIRE {conf*100:.1f}%"
                                color = (0, 0, 255)
                            else:
                                status["smoke"] = True
                                label = f"SMOKE {conf*100:.1f}%"
                                color = (128, 128, 128)

                            detected_objects.append({
                                "class": "fire" if is_fire else "smoke",
                                "confidence": conf,
                                "bbox": [x1, y1, x2, y2]
                            })

                            cv2.rectangle(frame_resized, (x1, y1), (x2, y2), color, 3)
                            cv2.putText(frame_resized, label, (x1, max(y1 - 10, 25)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            except Exception as e:
                logger.error(f"YOLO inference error: {e}")

        # --- 2. Hybrid HSV Detection Engine ---
        if self.config.USE_HYBRID_MODE or self.yolo_model is None:
            hsv = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2HSV)

            # Fire HSV
            fire_mask = cv2.inRange(hsv, self.lower_fire, self.upper_fire)
            fire_pixels = cv2.countNonZero(fire_mask)
            if fire_pixels > 15000:
                contours, _ = cv2.findContours(fire_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                for contour in contours:
                    if cv2.contourArea(contour) > 800:
                        x, y, w, h = cv2.boundingRect(contour)
                        if not self._is_excluded(x, y, x + w, y + h):
                            status["fire"] = True
                            cv2.rectangle(frame_resized, (x, y), (x + w, y + h), (0, 0, 255), 2)
                            cv2.putText(frame_resized, "FIRE (HSV)", (x, max(y - 5, 20)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            # Smoke HSV
            smoke_mask = cv2.inRange(hsv, self.lower_smoke, self.upper_smoke)
            smoke_pixels = cv2.countNonZero(smoke_mask)
            if smoke_pixels > 20000:
                contours, _ = cv2.findContours(smoke_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                for contour in contours:
                    if cv2.contourArea(contour) > 1000:
                        x, y, w, h = cv2.boundingRect(contour)
                        if not self._is_excluded(x, y, x + w, y + h):
                            status["smoke"] = True
                            cv2.rectangle(frame_resized, (x, y), (x + w, y + h), (140, 140, 140), 2)
                            cv2.putText(frame_resized, "SMOKE (HSV)", (x, max(y - 5, 20)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (140, 140, 140), 2)

        # --- 3. Process Detection Status & Actions ---
        status["detected"] = status["fire"] or status["smoke"]
        status["confidence"] = max_confidence if max_confidence > 0 else (0.85 if status["detected"] else 0.0)
        status["objects"] = detected_objects

        if status["detected"]:
            header_text = []
            if status["fire"]: header_text.append("🔥 FIRE DETECTED!")
            if status["smoke"]: header_text.append("💨 SMOKE DETECTED!")
            cv2.putText(frame_resized, " | ".join(header_text), (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255) if status["fire"] else (140, 140, 140), 3)

            self.notifier.trigger_alarm()

            now = time.time()
            if now - self.last_saved_time >= self.save_cooldown:
                self.last_saved_time = now
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                image_path = os.path.join(self.config.DETECTIONS_DIR, f"detection_{timestamp}.jpg")
                cv2.imwrite(image_path, frame_resized)
                status["image_path"] = image_path

                self.notifier.log_detection(status, image_path)
                self.notifier.dispatch_notifications(status, image_path)

        return frame_resized, status
