import os
import json
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from config import Config

def generate_pdf_report(output_filename="incident_report.pdf", config=Config):
    """
    Generates a professional PDF audit report of fire & smoke detection history.
    """
    output_path = os.path.join(config.DETECTIONS_DIR, output_filename)
    doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a')
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#ef4444')
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155')
    )

    story = []

    # Title & Header
    story.append(Paragraph("🔥 GuardianAI Safety System - Incident Audit Report", title_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#cbd5e1'), spaceBefore=5, spaceAfter=15))

    # Read history log
    logs = []
    log_file = config.LOG_FILE
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
        except Exception:
            logs = []

    fire_count = sum(1 for l in logs if l.get("fire"))
    smoke_count = sum(1 for l in logs if l.get("smoke"))

    # Summary Statistics Table
    summary_data = [
        [Paragraph("<b>Metric</b>", body_style), Paragraph("<b>Value</b>", body_style)],
        ["Total Recorded Detections", str(len(logs))],
        ["Fire Incidents Detected", str(fire_count)],
        ["Smoke Incidents Detected", str(smoke_count)],
        ["Confidence Sensitivity", f"{config.CONFIDENCE_THRESHOLD * 100:.0f}%"],
        ["Hybrid HSV Fallback Mode", "Enabled" if config.USE_HYBRID_MODE else "Disabled"]
    ]

    t_summary = Table(summary_data, colWidths=[240, 280])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (1,0), colors.HexColor('#f1f5f9')),
        ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#0f172a')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
    ]))

    story.append(Paragraph("<b>1. Summary Overview</b>", styles['Heading2']))
    story.append(Spacer(1, 6))
    story.append(t_summary)
    story.append(Spacer(1, 15))

    # Incident History Table
    story.append(Paragraph("<b>2. Incident Log Timeline</b>", styles['Heading2']))
    story.append(Spacer(1, 6))

    history_data = [
        [Paragraph("<b>Timestamp</b>", body_style),
         Paragraph("<b>Threat Type</b>", body_style),
         Paragraph("<b>Confidence</b>", body_style),
         Paragraph("<b>Snapshot File</b>", body_style)]
    ]

    if logs:
        for entry in logs[:30]: # Include up to 30 recent records
            threats = []
            if entry.get("fire"): threats.append("FIRE 🔥")
            if entry.get("smoke"): threats.append("SMOKE 💨")
            threat_str = " & ".join(threats) if threats else "Clear"
            conf_str = f"{entry.get('confidence', 0.0)*100:.1f}%"
            snapshot = os.path.basename(entry.get("image_path", "N/A"))

            history_data.append([
                entry.get("timestamp", "N/A"),
                threat_str,
                conf_str,
                snapshot
            ])
    else:
        history_data.append(["No incidents recorded", "-", "-", "-"])

    t_history = Table(history_data, colWidths=[130, 130, 90, 170])
    t_history.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')])
    ]))

    story.append(t_history)
    story.append(Spacer(1, 20))
    story.append(Paragraph("<i>End of Official GuardianAI Security Report. Confidential Document.</i>", body_style))

    doc.build(story)
    return output_path
