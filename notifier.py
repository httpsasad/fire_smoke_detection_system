import os
import json
import time
import threading
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime
import requests
import winsound

from config import Config

logger = logging.getLogger("NotificationManager")

class NotificationManager:
    def __init__(self, config=Config):
        self.config = config
        self.last_alarm_time = 0
        self.last_email_time = 0
        self.last_telegram_time = 0

        # Silence & Mute state
        self.is_silenced = False
        self.silenced_until = 0

        # Cooldown intervals in seconds
        self.alarm_cooldown = config.ALARM_COOLDOWN_SEC
        self.email_cooldown = 30.0
        self.telegram_cooldown = 15.0

        os.makedirs(self.config.DETECTIONS_DIR, exist_ok=True)

    def silence_alarm(self, duration_sec=120):
        """Mute active audio alarm for duration_sec seconds."""
        self.is_silenced = True
        self.silenced_until = time.time() + duration_sec
        # Stop active winsound playback immediately
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        logger.info(f"Alarm silenced for {duration_sec} seconds.")

    def reset_alarm(self):
        """Reset alarm state to active monitoring."""
        self.is_silenced = False
        self.silenced_until = 0
        logger.info("Alarm state reset to active monitoring.")

    def check_silence_status(self):
        """Check if silence window has expired."""
        if self.is_silenced:
            if self.silenced_until > 0 and time.time() > self.silenced_until:
                self.is_silenced = False
                self.silenced_until = 0
                logger.info("Silence period expired. Alarm re-armed.")
        return self.is_silenced

    def trigger_alarm(self):
        """Play non-blocking sound alarm with cooldown & silence checks."""
        if not self.config.AUDIO_ALARM_ENABLED or self.check_silence_status():
            return

        now = time.time()
        if now - self.last_alarm_time >= self.alarm_cooldown:
            self.last_alarm_time = now
            threading.Thread(target=self._play_sound_worker, daemon=True).start()

    def _play_sound_worker(self):
        try:
            if os.path.exists(self.config.ALARM_FILE):
                winsound.PlaySound(self.config.ALARM_FILE, winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                winsound.Beep(2000, 1000)
        except Exception as e:
            logger.error(f"Error playing alarm sound: {e}")

    def log_detection(self, status, image_path):
        """Append detection record to history.json."""
        try:
            record = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "fire": status.get("fire", False),
                "smoke": status.get("smoke", False),
                "confidence": status.get("confidence", 0.0),
                "detections_count": len(status.get("objects", [])),
                "image_path": image_path
            }

            log_file = self.config.LOG_FILE
            history = []
            if os.path.exists(log_file):
                try:
                    with open(log_file, "r") as f:
                        history = json.load(f)
                except Exception:
                    history = []

            history.insert(0, record)
            history = history[:100]

            with open(log_file, "w") as f:
                json.dump(history, f, indent=2)

        except Exception as e:
            logger.error(f"Error writing detection log: {e}")

    def dispatch_notifications(self, status, image_path):
        """Dispatch async Email and Telegram alerts if enabled."""
        now = time.time()

        if self.config.EMAIL_NOTIFICATIONS_ENABLED and (now - self.last_email_time >= self.email_cooldown):
            self.last_email_time = now
            threading.Thread(target=self._send_email_worker, args=(status, image_path), daemon=True).start()

        if self.config.TELEGRAM_NOTIFICATIONS_ENABLED and (now - self.last_telegram_time >= self.telegram_cooldown):
            self.last_telegram_time = now
            threading.Thread(target=self._send_telegram_worker, args=(status, image_path), daemon=True).start()

    def _send_email_worker(self, status, image_path):
        try:
            if not self.config.SENDER_EMAIL or not self.config.RECIPIENT_EMAIL:
                return

            threats = []
            if status.get("fire"): threats.append("FIRE 🔥")
            if status.get("smoke"): threats.append("SMOKE 💨")
            threat_str = " & ".join(threats)

            msg = MIMEMultipart()
            msg["Subject"] = f"🚨 GuardianAI ALERT: {threat_str} Detected!"
            msg["From"] = self.config.SENDER_EMAIL
            msg["To"] = self.config.RECIPIENT_EMAIL

            body = f"""
            <h2>GuardianAI Fire & Smoke Detection System Alert</h2>
            <p><strong>Threat Detected:</strong> {threat_str}</p>
            <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>Confidence:</strong> {status.get('confidence', 0.0)*100:.1f}%</p>
            <p>Please check your monitoring dashboard immediately.</p>
            """
            msg.attach(MIMEText(body, "html"))

            if image_path and os.path.exists(image_path):
                with open(image_path, "rb") as f:
                    img_data = f.read()
                    image = MIMEImage(img_data, name=os.path.basename(image_path))
                    msg.attach(image)

            with smtplib.SMTP(self.config.SMTP_SERVER, self.config.SMTP_PORT) as server:
                server.starttls()
                server.login(self.config.SENDER_EMAIL, self.config.SENDER_PASSWORD)
                server.send_message(msg)

            logger.info("Email alert dispatched successfully.")
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")

    def _send_telegram_worker(self, status, image_path):
        try:
            bot_token = self.config.TELEGRAM_BOT_TOKEN
            chat_id = self.config.TELEGRAM_CHAT_ID
            if not bot_token or not chat_id:
                return

            threats = []
            if status.get("fire"): threats.append("🔥 FIRE")
            if status.get("smoke"): threats.append("💨 SMOKE")
            caption = f"🚨 <b>ALERT: {', '.join(threats)} DETECTED!</b>\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\nConfidence: {status.get('confidence', 0.0)*100:.1f}%"

            if image_path and os.path.exists(image_path):
                url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
                with open(image_path, "rb") as photo:
                    payload = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
                    files = {"photo": photo}
                    requests.post(url, data=payload, files=files, timeout=10)
            else:
                url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
                payload = {"chat_id": chat_id, "text": caption, "parse_mode": "HTML"}
                requests.post(url, data=payload, timeout=10)

            logger.info("Telegram alert dispatched successfully.")
        except Exception as e:
            logger.error(f"Failed to send Telegram alert: {e}")
