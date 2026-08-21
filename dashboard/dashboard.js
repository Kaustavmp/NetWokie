const API_BASE = window.NETWOKIE_API_BASE || (window.location && window.location.origin && window.location.origin !== 'null'
    ? window.location.origin
    : 'http://localhost:5000');

let trafficChart;
const maxDataPoints = 15;
let isAiAnalyzing = false;
let currentSummary = {};
let realtimeSocket = null;

document.addEventListener('DOMContentLoaded', () => {
    initChart();
    registerServiceWorker();
    initRealtime();
    fetchNetworkData();
    // Keep a slow fallback poll in case realtime transport is unavailable.
    setInterval(fetchNetworkData, 30000);

    document.getElementById('refreshAiBtn').addEventListener('click', () => {
        triggerAiAnalysis(currentSummary);
    });
});

function initChart() {
    const ctx = document.getElementById('trafficChart').getContext('2d');

    // Gradient fill
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(59, 130, 246, 0.5)');
    gradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

    trafficChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Active Devices',
                data: [],
                borderColor: '#3b82f6',
                backgroundColor: gradient,
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    display: false
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', beginAtZero: true, stepSize: 1 }
                }
            },
            animation: {
                duration: 400
            }
        }
    });
}

function updateChart(deviceCount) {
    const now = new Date().toLocaleTimeString();

    if (trafficChart.data.labels.length > maxDataPoints) {
        trafficChart.data.labels.shift();
        trafficChart.data.datasets[0].data.shift();
    }

    trafficChart.data.labels.push(now);
    trafficChart.data.datasets[0].data.push(deviceCount);
    trafficChart.update();
}

async function fetchNetworkData() {
    try {
        const [healthRes, scanRes] = await Promise.all([
            fetch(`${API_BASE}/network-health`),
            fetch(`${API_BASE}/scan-network`)
        ]);

        if (healthRes.ok && scanRes.ok) {
            const healthData = await healthRes.json();
            const scanData = await scanRes.json();

            updateDashboard(healthData, scanData);
            updateDeviceGrid(scanData.arp_devices || []);
            updateAlerts(scanData.alerts || []);
            updateCaptureStatus(scanData.capture || null);

            currentSummary = {
                total_devices: scanData.total_devices,
                health_score: healthData.health_score,
                anomalies: scanData.anomalies,
                devices: scanData.devices
            };
        }
    } catch (error) {
        console.error('API Error:', error);
    }
}

function updateDashboard(healthData, scanData) {
    // Update Health Card
    document.getElementById('healthScoreVal').textContent = healthData.health_score;
    const healthText = document.getElementById('healthStatusText');
    const healthBar = document.getElementById('healthBar');

    healthText.textContent = `Status: ${healthData.status}`;
    healthBoxClass(healthText, healthData.status);

    healthBar.style.width = `${healthData.health_score}%`;
    healthBoxBg(healthBar, healthData.status);

    // Update Stats Card
    document.getElementById('totalDevicesVal').textContent = scanData.total_devices || 0;
    document.getElementById('anomaliesVal').textContent = scanData.anomalies || 0;

    // Update Chart
    updateChart(scanData.total_devices || 0);

    // Update Table
    updateTable(scanData.devices || []);
}

function updateTable(devices) {
    const tbody = document.querySelector('#devicesTable tbody');
    tbody.innerHTML = '';

    if (devices.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#94a3b8">No devices detected on network</td></tr>';
        return;
    }

    devices.forEach(device => {
        const tr = document.createElement('tr');
        const isSuspicious = device.is_suspicious;
        const statusBadge = isSuspicious
            ? '<span class="badge badge-suspicious">Suspicious</span>'
            : '<span class="badge badge-normal">Normal</span>';
        const threatLabel = device.threat_type || device.device_type || 'Normal';

        tr.innerHTML = `
            <td style="font-family: monospace;">${device.ip}</td>
            <td><strong>${threatLabel}</strong></td>
            <td>${device.confidence}%</td>
            <td>${device.metrics ? device.metrics.packet_rate : 0} p/s</td>
            <td>${statusBadge}</td>
        `;
        tbody.appendChild(tr);
    });
}

function updateDeviceGrid(devices) {
    const grid = document.getElementById('deviceGrid');

    if (!devices || devices.length === 0) {
        grid.innerHTML = `
            <div class="card device-card device-empty" id="deviceEmpty">
                <h3>No devices discovered yet</h3>
                <div class="device-icon">NET</div>
                <p>ARP scan results will show up here as soon as the capture backend is running.</p>
            </div>
        `;
        return;
    }

    grid.innerHTML = '';

    devices.forEach(device => {
        const card = document.createElement('div');
        card.className = 'card device-card';
        card.innerHTML = `
            <h3>${device.ip}</h3>
            <div class="device-icon">IP</div>
            <p><strong>MAC:</strong> ${device.mac}</p>
            <p><strong>Status:</strong> <span class="badge badge-normal">Online</span></p>
        `;
        grid.appendChild(card);
    });
}

function updateAlerts(alerts) {
    const list = document.getElementById('alertsList');
    if (!list) return;

    if (!alerts || alerts.length === 0) {
        list.innerHTML = `
            <li class="alert-item alert-empty" id="alertsEmpty">
                <div>
                    <strong>No live alerts yet</strong>
                    <div class="alert-subtext">Alerts will appear here once the capture pipeline detects anomalies.</div>
                </div>
                <span class="alert-time">Waiting</span>
            </li>
        `;
        return;
    }

    list.innerHTML = '';
    alerts.slice(0, 8).forEach(alert => {
        const item = document.createElement('li');
        item.className = `alert-item risk-${alert.severity || 'Low'}`;
        item.innerHTML = `
            <div>
                <strong>${alert.threat_type || 'Suspicious Activity'}</strong> detected from ${alert.ip || 'unknown'}
                <div class="alert-subtext">Confidence: ${alert.confidence || 0}%</div>
            </div>
            <span class="alert-time">${formatRelativeTime(alert.timestamp)}</span>
        `;
        list.appendChild(item);
    });
}

function updateCaptureStatus(capture) {
    const statusText = document.getElementById('captureStatusText');
    if (!statusText) return;

    if (!capture) {
        statusText.textContent = 'Live data status unknown';
        return;
    }

    const mode = capture.mode || 'unknown';
    const interfaceName = capture.interface ? ` on ${capture.interface}` : '';

    if (mode === 'packet_capture') {
        statusText.textContent = `Live packet capture active${interfaceName}`;
        return;
    }

    if (mode === 'wifi_telemetry') {
        statusText.textContent = `WiFi telemetry fallback active${interfaceName}`;
        return;
    }

    if (capture.last_error) {
        statusText.textContent = `Live data fallback active${interfaceName}`;
        return;
    }

    statusText.textContent = 'Connecting to live data...';
}

function formatRelativeTime(timestamp) {
    if (!timestamp) return 'Just now';
    const diffSeconds = Math.max(0, Math.floor(Date.now() / 1000 - timestamp));
    if (diffSeconds < 60) return 'Just now';
    if (diffSeconds < 3600) return `${Math.floor(diffSeconds / 60)} min ago`;
    return `${Math.floor(diffSeconds / 3600)} hr ago`;
}

function initRealtime() {
    if (typeof io !== 'function') {
        return;
    }

    realtimeSocket = io(API_BASE, {
        transports: ['websocket', 'polling'],
        upgrade: true
    });

    realtimeSocket.on('network_update', payload => {
        if (payload.health) {
            updateDashboard(payload.health, payload);
        }
        if (payload.arp_devices) {
            updateDeviceGrid(payload.arp_devices);
        }
        if (payload.alerts) {
            updateAlerts(payload.alerts);
        }
        updateCaptureStatus(payload.capture || null);

        currentSummary = {
            total_devices: payload.total_devices || 0,
            health_score: payload.health ? payload.health.health_score : 100,
            anomalies: payload.anomalies || 0,
            devices: payload.devices || []
        };
    });
}

function registerServiceWorker() {
    if (!('serviceWorker' in navigator)) {
        return;
    }

    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/service-worker.js').catch(err => {
            console.warn('Service worker registration failed:', err);
        });
    });
}

function triggerAiAnalysis(summary) {
    if (isAiAnalyzing) return;

    isAiAnalyzing = true;
    document.getElementById('aiLoading').style.display = 'block';
    document.getElementById('aiResponse').style.display = 'none';
    document.getElementById('refreshAiBtn').disabled = true;
    document.getElementById('refreshAiBtn').textContent = 'Analyzing...';

    fetch(`${API_BASE}/ai-analysis`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(summary)
    })
        .then(res => res.json())
        .then(data => {
            document.getElementById('aiLoading').style.display = 'none';
            document.getElementById('aiResponse').style.display = 'block';

            const badge = document.getElementById('riskBadge');
            badge.textContent = `Risk: ${data.risk_level}`;
            badge.className = `risk-badge risk-${data.risk_level === 'Unknown' ? 'Low' : data.risk_level}`;

            document.getElementById('aiExplanation').textContent = data.explanation;
            document.getElementById('aiAction').textContent = data.recommended_action;
        })
        .catch(err => {
            console.error(err);
            document.getElementById('aiLoading').style.display = 'none';
            document.getElementById('aiResponse').style.display = 'block';
            document.getElementById('aiExplanation').textContent = 'Failed to communicate with API Server for AI analysis.';
        })
        .finally(() => {
            isAiAnalyzing = false;
            document.getElementById('refreshAiBtn').disabled = false;
            document.getElementById('refreshAiBtn').textContent = 'Refresh AI Insight';
        });
}

function healthBoxClass(el, status) {
    el.className = '';
    if (status === 'Good') el.classList.add('status-good');
    else if (status === 'Warning') el.classList.add('status-warning');
    else el.classList.add('status-critical');
}

function healthBoxBg(el, status) {
    if (status === 'Good') el.style.background = 'linear-gradient(90deg, #10b981, #34d399)';
    else if (status === 'Warning') el.style.background = 'linear-gradient(90deg, #f59e0b, #fbbf24)';
    else el.style.background = 'linear-gradient(90deg, #ef4444, #f87171)';
}

// --- TAB SWITCHING LOGIC ---
function switchTab(tabId) {
    document.querySelectorAll('.view-section').forEach(el => {
        el.classList.remove('active');
    });

    document.getElementById(`view-${tabId}`).classList.add('active');

    document.querySelectorAll('.nav li').forEach(el => {
        el.classList.remove('active');
    });
    document.getElementById(`nav-${tabId}`).classList.add('active');
}
