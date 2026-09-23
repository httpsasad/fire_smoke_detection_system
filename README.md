# 🔥 GuardianAI - Fire & Smoke Detection System (v2.5 Enterprise)

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![YOLOv8](https://img.shields.io/badge/AI-YOLOv8%20Object%20Detection-orange.svg)](https://github.com/ultralytics/ultralytics)
[![Flask & SocketIO](https://img.shields.io/badge/Web-Flask%20%2B%20SocketIO-green.svg)](https://flask-socketio.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An enterprise-grade Computer Vision & AI surveillance platform built with **OpenCV**, **YOLOv8 Deep Learning**, **Flask**, and **WebSockets**. Features real-time multi-camera streaming, instant audio siren alarms with live mute controls, multi-channel email/Telegram alerts, ROI exclusion zone filtering, Chart.js analytics, and 1-click PDF incident audit report generation.

---

## 🌟 Key Features

* **🤖 YOLOv8 AI Object Detection Engine**: High-precision detection of flames and smoke plumes with confidence scoring and dynamic bounding boxes.
* **🎨 Hybrid HSV Fallback**: Integrates traditional OpenCV HSV color segmentation for zero-latency detection fallback.
* **🔕 Live Siren Mute & Reset**: Web Dashboard toggle to immediately silence audio alarms for 2 minutes during active alerts.
* **📹 Multi-Source & Threaded Camera Manager**: Supports webcams (`0`), video files (`.mp4`), and RTSP IP camera streams (`rtsp://...`) with a thread-safe frame buffer.
* **📧 Multi-Channel Alerts**: Async email notifications (SMTP) and Telegram Bot photo snapshots sent automatically upon threat detection.
* **🎯 ROI Exclusion Zone Masking**: Ignore known heat sources (stoves, gas flames, lamps) by defining exclusion coordinate bounding boxes.
* **📊 Chart.js Hourly Analytics**: 24-hour incident timeline breakdown displaying fire vs. smoke frequency.
* **📄 1-Click PDF Report Export**: Generates professional PDF security audit reports powered by `reportlab`.
* **💎 Glassmorphism Dashboard UI**: Premium dark mode dashboard with real-time SocketIO WebSocket updates and interactive snapshot image modals.

---

## 📁 Project Architecture

```
fire_smoke_detection_system/
├── app.py              # Flask Backend Server, REST Endpoints & SocketIO Generator
├── detector.py         # YOLOv8 + HSV Hybrid Detection Engine & ROI Filtering
├── camera.py           # Thread-Safe Multi-Source Camera Stream Manager
├── notifier.py         # Async Email, Telegram, Audio Siren & JSON History Logger
├── reporter.py         # ReportLab PDF Incident Audit Report Generator
├── config.py           # Centralized Configuration & Environment Variables
├── main.py             # Standalone OpenCV Desktop Application
├── templates/
│   └── index.html      # Glassmorphism HTML5 Web Dashboard
├── static/
│   ├── css/style.css   # Custom CSS3 Design System & Pulse Animations
│   └── js/main.js      # SocketIO Client, Chart.js Controller & REST Sync
├── detections/         # Automated Snapshot Archives & PDF Reports
├── requirements.txt    # Python Project Dependencies
└── README.md           # Documentation
```

---

## ⚡ Quick Start & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/httpsasad/fire_smoke_detection_system.git
cd fire_smoke_detection_system
```

### 2. Create Virtual Environment & Install Dependencies
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Environment Configuration (Optional)
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

---

## 🚀 Running the System

### 🌐 Mode A: Web Application Dashboard (Recommended)
```bash
python app.py
```
Open your browser and navigate to: **`http://localhost:5000`**

### 🖥️ Mode B: Standalone Desktop Mode
```bash
python main.py
```
Press **`Q`** in the video window to quit.

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for more details.
