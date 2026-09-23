import cv2
import threading
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CameraManager")

class ThreadedCamera:
    """Thread-safe single camera capture wrapper."""
    def __init__(self, source=0):
        if isinstance(source, str) and source.isdigit():
            self.source = int(source)
        else:
            self.source = source

        self.cap = None
        self.lock = threading.Lock()
        self.running = False
        self.frame = None
        self.status = False
        self.thread = None

        self._start_capture()

    def _start_capture(self):
        try:
            self.cap = cv2.VideoCapture(self.source)
            if not self.cap.isOpened():
                logger.error(f"Failed to open video source: {self.source}")
                self.status = False
                return

            self.status, self.frame = self.cap.read()
            self.running = True
            self.thread = threading.Thread(target=self._update_loop, daemon=True)
            self.thread.start()
            logger.info(f"ThreadedCamera started for source: {self.source}")
        except Exception as e:
            logger.error(f"Error initializing ThreadedCamera: {e}")
            self.status = False

    def _update_loop(self):
        while self.running:
            if self.cap is not None and self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret:
                    with self.lock:
                        self.frame = frame
                        self.status = True
                else:
                    if isinstance(self.source, str) and not self.source.startswith("rtsp"):
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    else:
                        time.sleep(2)
                        with self.lock:
                            self.status = False
            else:
                time.sleep(0.1)

    def read(self):
        with self.lock:
            if self.frame is not None:
                return self.status, self.frame.copy()
            return False, None

    def stop(self):
        self.running = False
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap is not None:
            self.cap.release()

class CameraManager:
    """Manages multiple camera instances for multi-stream and grid view surveillance."""
    def __init__(self, default_source=0):
        self.cameras = {}
        self.add_camera("cam_1", default_source)

    def add_camera(self, cam_id, source):
        if cam_id in self.cameras:
            self.cameras[cam_id].stop()
        self.cameras[cam_id] = ThreadedCamera(source)
        logger.info(f"Registered camera '{cam_id}' with source '{source}'")

    def get_camera(self, cam_id="cam_1"):
        return self.cameras.get(cam_id)

    def read_camera(self, cam_id="cam_1"):
        cam = self.cameras.get(cam_id)
        if cam:
            return cam.read()
        return False, None

    def get_active_cameras(self):
        return list(self.cameras.keys())

    def stop_all(self):
        for cam_id, cam in self.cameras.items():
            cam.stop()
        self.cameras.clear()
