import os
import cv2
import json
import logging
from flask import Flask, render_template, Response, jsonify, request, send_from_directory
from flask_socketio import SocketIO
from config import Config
from camera import CameraManager
from detector import FireSmokeDetector
from reporter import generate_pdf_report

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WebApp")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'guardianai_secret_key!'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# Initialize global components
config = Config()
camera_manager = CameraManager(config.VIDEO_SOURCE)
detector = FireSmokeDetector(config)

def gen_frames(cam_id="cam_1"):
    """MJPEG Frame Generator function for Flask HTTP video feed."""
    while True:
        ret, frame = camera_manager.read_camera(cam_id)
        if not ret or frame is None:
            import time
            time.sleep(0.03)
            continue

        processed_frame, status = detector.detect(frame)

        if status.get("detected"):
            status["silenced"] = detector.notifier.check_silence_status()
            socketio.emit('detection_update', status)

        ret, buffer = cv2.imencode('.jpg', processed_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        if not ret:
            continue

        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
@app.route('/video_feed/<cam_id>')
def video_feed(cam_id="cam_1"):
    return Response(gen_frames(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/detections/<path:filename>')
def serve_detection_image(filename):
    return send_from_directory(config.DETECTIONS_DIR, filename)

@app.route('/api/alarm/silence', methods=['POST'])
def silence_alarm():
    data = request.json or {}
    duration = int(data.get('duration', 120))
    detector.notifier.silence_alarm(duration)
    return jsonify({"success": True, "silenced": True, "message": f"Alarm muted for {duration} seconds."})

@app.route('/api/alarm/reset', methods=['POST'])
def reset_alarm():
    detector.notifier.reset_alarm()
    return jsonify({"success": True, "silenced": False, "message": "Alarm reset to active monitoring."})

@app.route('/api/reports/pdf', methods=['GET'])
def download_pdf_report():
    try:
        pdf_path = generate_pdf_report("guardianai_incident_report.pdf", config)
        filename = os.path.basename(pdf_path)
        return send_from_directory(config.DETECTIONS_DIR, filename, as_attachment=True)
    except Exception as e:
        logger.error(f"Error generating PDF report: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    log_file = config.LOG_FILE
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
        except Exception:
            logs = []

    # Calculate hourly distribution
    hours = [0] * 24
    fire_hours = [0] * 24
    smoke_hours = [0] * 24

    for log in logs:
        try:
            ts = datetime.strptime(log["timestamp"], "%Y-%m-%d %H:%M:%S")
            h = ts.hour
            hours[h] += 1
            if log.get("fire"): fire_hours[h] += 1
            if log.get("smoke"): smoke_hours[h] += 1
        except Exception:
            pass

    return jsonify({
        "success": True,
        "labels": [f"{h:02d}:00" for h in range(24)],
        "fire_data": fire_hours,
        "smoke_data": smoke_hours
    })

@app.route('/api/roi', methods=['GET', 'POST'])
def handle_roi():
    if request.method == 'POST':
        data = request.json or {}
        exclusions = data.get('exclusions', [])
        detector.set_roi_exclusions(exclusions)
        return jsonify({"success": True, "exclusions": exclusions})

    return jsonify({"exclusions": detector.roi_exclusions})

@app.route('/api/settings', methods=['GET', 'POST'])
def handle_settings():
    if request.method == 'POST':
        data = request.json or {}
        if 'confidence' in data:
            config.CONFIDENCE_THRESHOLD = float(data['confidence'])
        if 'audio_alarm' in data:
            config.AUDIO_ALARM_ENABLED = bool(data['audio_alarm'])
        if 'hybrid_mode' in data:
            config.USE_HYBRID_MODE = bool(data['hybrid_mode'])
        if 'email_alerts' in data:
            config.EMAIL_NOTIFICATIONS_ENABLED = bool(data['email_alerts'])
        if 'telegram_alerts' in data:
            config.TELEGRAM_NOTIFICATIONS_ENABLED = bool(data['telegram_alerts'])

        return jsonify({"success": True, "message": "Settings updated successfully"})

    return jsonify({
        "confidence": config.CONFIDENCE_THRESHOLD,
        "audio_alarm": config.AUDIO_ALARM_ENABLED,
        "hybrid_mode": config.USE_HYBRID_MODE,
        "email_alerts": config.EMAIL_NOTIFICATIONS_ENABLED,
        "telegram_alerts": config.TELEGRAM_NOTIFICATIONS_ENABLED,
        "silenced": detector.notifier.check_silence_status(),
        "cameras": camera_manager.get_active_cameras()
    })

@app.route('/api/logs', methods=['GET'])
def get_logs():
    log_file = config.LOG_FILE
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
            return jsonify({"success": True, "logs": logs})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
    return jsonify({"success": True, "logs": []})

if __name__ == '__main__':
    print("🚀 Starting GuardianAI Enterprise Web Server on http://0.0.0.0:5000 ...")
    socketio.run(app, debug=False, host='0.0.0.0', port=5000)
