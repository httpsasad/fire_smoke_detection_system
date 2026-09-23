const socket = io();

// UI Elements
const fireAlertCard = document.getElementById('fire-alert');
const smokeAlertCard = document.getElementById('smoke-alert');
const fireStatusText = document.getElementById('fire-status');
const smokeStatusText = document.getElementById('smoke-status');
const logsContainer = document.getElementById('logs');
const refreshLogsBtn = document.getElementById('refresh-logs-btn');
const muteAlarmBtn = document.getElementById('mute-alarm-btn');
const silenceBanner = document.getElementById('silence-banner');

// Controls
const toggleAudio = document.getElementById('toggle-audio');
const toggleHybrid = document.getElementById('toggle-hybrid');
const toggleEmail = document.getElementById('toggle-email');
const toggleTelegram = document.getElementById('toggle-telegram');
const confidenceRange = document.getElementById('confidence-range');
const confValLabel = document.getElementById('conf-val');

// Modal Elements
const modal = document.getElementById('image-modal');
const modalImg = document.getElementById('modal-img');
const closeModal = document.getElementById('close-modal');

let isSilenced = false;
let analyticsChart = null;
let lastDetectionTime = 0;
const LOG_THROTTLE_MS = 2000;

// Initialize Chart.js Analytics
function initChart() {
    const ctx = document.getElementById('analytics-chart').getContext('2d');
    analyticsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: Array.from({length: 24}, (_, i) => `${String(i).padStart(2, '0')}:00`),
            datasets: [
                {
                    label: 'Fire Incidents',
                    data: Array(24).fill(0),
                    backgroundColor: 'rgba(239, 68, 68, 0.7)',
                    borderColor: '#ef4444',
                    borderWidth: 1
                },
                {
                    label: 'Smoke Incidents',
                    data: Array(24).fill(0),
                    backgroundColor: 'rgba(148, 163, 184, 0.7)',
                    borderColor: '#94a3b8',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: '#94a3b8', font: { size: 10 } }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#94a3b8', beginAtZero: true }, grid: { color: 'rgba(255,255,255,0.05)' } }
            },
            plugins: {
                legend: { labels: { color: '#f8fafc', font: { size: 11 } } }
            }
        }
    });
}

// Fetch Analytics Data
async function loadAnalytics() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();
        if (data.success && analyticsChart) {
            analyticsChart.data.labels = data.labels;
            analyticsChart.data.datasets[0].data = data.fire_data;
            analyticsChart.data.datasets[1].data = data.smoke_data;
            analyticsChart.update();
        }
    } catch (e) {
        console.error('Error loading analytics:', e);
    }
}

// Silence / Reset Alarm Toggle Handler
async function toggleSilence() {
    try {
        const endpoint = isSilenced ? '/api/alarm/reset' : '/api/alarm/silence';
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ duration: 120 })
        });
        const data = await res.json();
        updateSilenceUI(data.silenced);
    } catch (e) {
        console.error('Failed to toggle silence:', e);
    }
}

function updateSilenceUI(silencedState) {
    isSilenced = silencedState;
    if (isSilenced) {
        muteAlarmBtn.innerText = '🔔 RESET ALARM';
        muteAlarmBtn.classList.add('is-silenced');
        silenceBanner.classList.remove('hidden');
    } else {
        muteAlarmBtn.innerText = '🔕 MUTE ALARM';
        muteAlarmBtn.classList.remove('is-silenced');
        silenceBanner.classList.add('hidden');
    }
}

if (muteAlarmBtn) {
    muteAlarmBtn.addEventListener('click', toggleSilence);
}

// Load System Settings
async function loadSettings() {
    try {
        const res = await fetch('/api/settings');
        const data = await res.json();
        toggleAudio.checked = data.audio_alarm;
        toggleHybrid.checked = data.hybrid_mode;
        toggleEmail.checked = data.email_alerts;
        toggleTelegram.checked = data.telegram_alerts;
        
        const confPercent = Math.round(data.confidence * 100);
        confidenceRange.value = confPercent;
        confValLabel.innerText = confPercent + '%';

        updateSilenceUI(data.silenced);
    } catch (e) {
        console.error('Failed to load settings:', e);
    }
}

// Update Settings
async function updateSettings() {
    const payload = {
        audio_alarm: toggleAudio.checked,
        hybrid_mode: toggleHybrid.checked,
        email_alerts: toggleEmail.checked,
        telegram_alerts: toggleTelegram.checked,
        confidence: parseFloat(confidenceRange.value) / 100.0
    };

    try {
        await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
    } catch (e) {
        console.error('Failed to save settings:', e);
    }
}

toggleAudio.addEventListener('change', updateSettings);
toggleHybrid.addEventListener('change', updateSettings);
toggleEmail.addEventListener('change', updateSettings);
toggleTelegram.addEventListener('change', updateSettings);
confidenceRange.addEventListener('input', (e) => {
    confValLabel.innerText = e.target.value + '%';
});
confidenceRange.addEventListener('change', updateSettings);

// Fetch History Logs
async function loadLogs() {
    try {
        const res = await fetch('/api/logs');
        const data = await res.json();
        if (data.success && data.logs) {
            logsContainer.innerHTML = '';
            data.logs.forEach(log => {
                const entry = document.createElement('div');
                entry.className = 'log-entry ' + (log.fire ? 'fire' : 'smoke');
                
                let text = log.fire ? '🔥 FIRE DETECTED' : '💨 SMOKE DETECTED';
                let imgHtml = '';
                if (log.image_path) {
                    const filename = log.image_path.split('\\').pop().split('/').pop();
                    imgHtml = `<img src="/detections/${filename}" class="log-thumb" onclick="openModal('/detections/${filename}')">`;
                }

                entry.innerHTML = `
                    <div>
                        <strong>${text}</strong>
                        <div class="time">${log.timestamp} | Conf: ${(log.confidence * 100).toFixed(0)}%</div>
                    </div>
                    ${imgHtml}
                `;
                logsContainer.appendChild(entry);
            });
        }
    } catch (e) {
        console.error('Error fetching logs:', e);
    }
}

if (refreshLogsBtn) {
    refreshLogsBtn.addEventListener('click', loadLogs);
}

// SocketIO Updates
socket.on('detection_update', (status) => {
    if (status.silenced !== undefined) {
        updateSilenceUI(status.silenced);
    }

    if (status.fire) {
        fireAlertCard.classList.add('alert-active-fire');
        fireStatusText.innerText = '🔥 DANGER DETECTED';
        fireStatusText.style.color = '#ef4444';
    } else {
        fireAlertCard.classList.remove('alert-active-fire');
        fireStatusText.innerText = 'Clear';
        fireStatusText.style.color = 'inherit';
    }

    if (status.smoke) {
        smokeAlertCard.classList.add('alert-active-smoke');
        smokeStatusText.innerText = '⚠️ SMOKE DETECTED';
        smokeStatusText.style.color = '#94a3b8';
    } else {
        smokeAlertCard.classList.remove('alert-active-smoke');
        smokeStatusText.innerText = 'Clear';
        smokeStatusText.style.color = 'inherit';
    }

    const now = Date.now();
    if (status.detected && (now - lastDetectionTime > LOG_THROTTLE_MS)) {
        lastDetectionTime = now;
        loadLogs();
        loadAnalytics();
    }
});

// Modal Preview
function openModal(imgSrc) {
    modal.style.display = 'flex';
    modalImg.src = imgSrc;
}

closeModal.onclick = () => { modal.style.display = 'none'; };
window.onclick = (event) => { if (event.target === modal) modal.style.display = 'none'; };

// Heartbeat
setInterval(() => {
    const systemStatus = document.getElementById('system-status');
    const statusText = document.getElementById('status-text');
    if (socket.connected) {
        systemStatus.style.backgroundColor = '#10b981';
        statusText.innerText = 'System Active';
    } else {
        systemStatus.style.backgroundColor = '#ef4444';
        statusText.innerText = 'System Offline';
    }
}, 3000);

// Initialize Page
initChart();
loadSettings();
loadLogs();
loadAnalytics();
