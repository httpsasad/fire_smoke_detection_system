import os
from dotenv import load_dotenv

# Load .env file if available
load_dotenv()

class Config:
    # Base paths
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DETECTIONS_DIR = os.path.join(BASE_DIR, "detections")
    ALARM_FILE = os.path.join(BASE_DIR, "alarm.mp3")
    LOG_FILE = os.path.join(DETECTIONS_DIR, "history.json")

    # Detection Engine Settings
    YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "yolov8n.pt")
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.40"))
    USE_HYBRID_MODE = os.getenv("USE_HYBRID_MODE", "True").lower() == "true"

    # Sound Alarm Settings
    AUDIO_ALARM_ENABLED = os.getenv("AUDIO_ALARM_ENABLED", "True").lower() == "true"
    ALARM_COOLDOWN_SEC = float(os.getenv("ALARM_COOLDOWN_SEC", "5.0"))

    # Email Notification Settings
    EMAIL_NOTIFICATIONS_ENABLED = os.getenv("EMAIL_NOTIFICATIONS_ENABLED", "False").lower() == "true"
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
    SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")
    RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "")

    # Telegram Notification Settings
    TELEGRAM_NOTIFICATIONS_ENABLED = os.getenv("TELEGRAM_NOTIFICATIONS_ENABLED", "False").lower() == "true"
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

    # Video Source
    VIDEO_SOURCE = os.getenv("VIDEO_SOURCE", "0") # 0 for default webcam, or URL/path string
