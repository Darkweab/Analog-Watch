// Quantum IDS Dashboard JavaScript

const API_BASE = window.location.origin;
const WS_URL = `ws://${window.location.host}/ws`;

let ws = null;
let alertsData = [];
let threatLevels = { critical: 0, high: 0, medium: 0, low: 0 };
let attackTypes = {};

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    initializeWebSocket();
    loadStatistics();
    setupEventListeners();
    
    // Auto-refresh statistics every 5 seconds
    setInterval(loadStatistics, 5000);
});

// WebSocket connection
function initializeWebSocket() {
    try {
        ws = new WebSocket(WS_URL);
        
        ws.onopen = () => {
            updateWSStatus('Connected', true);
            console.log('WebSocket connected');
        };
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            handleWebSocketMessage(data);
        };
        
        ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            updateWSStatus('Error', false);
        };
        
        ws.onclose = () => {
            updateWSStatus('Disconnected', false);
            console.log('WebSocket disconnected');
            
            // Attempt to reconnect after 5 seconds
            setTimeout(initializeWebSocket, 5000);
        };
    } catch (error) {
        console.error('Failed to initialize WebSocket:', error);
        updateWSStatus('Failed', false);
    }
}

function updateWSStatus(status, isConnected) {
    const statusElement = document.getElementById('ws-status');
    statusElement.textContent = status;
    statusElement.className = 'status-value ' + (isConnected ? 'status-active' : '');
}

function handleWebSocketMessage(data) {
    if (data.type === 'detection' && data.data) {
        addAlert(data.data);
        loadStatistics();
    } else if (data.type === 'connection') {
        console.log('Connection message:', data.message);
    }
}

// Load statistics from API
async function loadStatistics() {
    try {
        const response = await fetch(`${API_BASE}/statistics`);
        const stats = await response.json();
        
        updateStatistics(stats);
    } catch (error) {
        console.error('Error loading statistics:', error);
    }
}

function updateStatistics(stats) {
    document.getElementById('total-packets').textContent = stats.total_packets || 0;
    document.getElementById('intrusions-detected').textContent = stats.intrusions_detected || 0;
    document.getElementById('detection-rate').textContent = 
        ((stats.detection_rate || 0) * 100).toFixed(1) + '%';
    document.getElementById('avg-processing-time').textContent = 
        (stats.avg_processing_time_ms || 0).toFixed(2) + 'ms';
}

// Load recent alerts
async function loadAlerts() {
    try {
        const response = await fetch(`${API_BASE}/alerts?count=20`);
        const alerts = await response.json();
        
        alertsData = alerts;
        displayAlerts(alerts);
        updateThreatDistribution(alerts);
        updateAttackTypes(alerts);
    } catch (error) {
        console.error('Error loading alerts:', error);
    }
}

function displayAlerts(alerts) {
    const container = document.getElementById('alerts-container');
    
    if (alerts.length === 0) {
        container.innerHTML = '<p class="no-data">No intrusions detected yet</p>';
        return;
    }
    
    container.innerHTML = alerts.map(alert => `
        <div class="alert-item ${alert.threat_level}">
            <div class="alert-header">
                <span>${alert.attack_type.toUpperCase()}</span>
                <span>${alert.threat_level.toUpperCase()} - ${(alert.confidence * 100).toFixed(1)}%</span>
            </div>
            <div class="alert-body">
                <div>${alert.packet_info.src_ip}:${alert.packet_info.src_port} → 
                     ${alert.packet_info.dst_ip}:${alert.packet_info.dst_port}</div>
                <div>Protocol: ${alert.packet_info.protocol.toUpperCase()} | 
                     Time: ${new Date(alert.timestamp).toLocaleTimeString()}</div>
            </div>
        </div>
    `).join('');
}

function addAlert(alert) {
    if (!alert.is_intrusion) return;
    
    alertsData.unshift(alert);
    if (alertsData.length > 20) {
        alertsData.pop();
    }
    
    displayAlerts(alertsData);
    updateThreatDistribution(alertsData);
    updateAttackTypes(alertsData);
}

function updateThreatDistribution(alerts) {
    threatLevels = { critical: 0, high: 0, medium: 0, low: 0 };
    
    alerts.forEach(alert => {
        if (alert.is_intrusion && threatLevels.hasOwnProperty(alert.threat_level)) {
            threatLevels[alert.threat_level]++;
        }
    });
    
    const total = Object.values(threatLevels).reduce((a, b) => a + b, 0);
    
    Object.keys(threatLevels).forEach(level => {
        const percentage = total > 0 ? (threatLevels[level] / total * 100) : 0;
        document.getElementById(`${level}-bar`).style.width = percentage + '%';
        document.getElementById(`${level}-count`).textContent = threatLevels[level];
    });
}

function updateAttackTypes(alerts) {
    attackTypes = {};
    
    alerts.forEach(alert => {
        if (alert.is_intrusion) {
            const type = alert.attack_type;
            attackTypes[type] = (attackTypes[type] || 0) + 1;
        }
    });
    
    const container = document.getElementById('attack-types');
    
    if (Object.keys(attackTypes).length === 0) {
        container.innerHTML = '<p class="no-data">No attacks detected yet</p>';
        return;
    }
    
    const sortedTypes = Object.entries(attackTypes)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);
    
    container.innerHTML = sortedTypes.map(([type, count]) => `
        <div class="attack-item">
            <span class="attack-name">${type.replace(/_/g, ' ').toUpperCase()}</span>
            <span class="attack-count">${count}</span>
        </div>
    `).join('');
}

// Event listeners
function setupEventListeners() {
    // Test form submission
    document.getElementById('test-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        await testPacket();
    });
    
    // Simulate attack button
    document.getElementById('simulate-attack').addEventListener('click', simulateAttack);
    
    // Threshold slider
    const slider = document.getElementById('threshold-slider');
    slider.addEventListener('input', (e) => {
        const value = (e.target.value / 100).toFixed(2);
        document.getElementById('threshold-display').textContent = value;
        document.getElementById('threshold-value').textContent = value;
    });
    
    slider.addEventListener('change', async (e) => {
        const value = parseFloat((e.target.value / 100).toFixed(2));
        await updateThreshold(value);
    });
    
    // Control buttons
    document.getElementById('refresh-stats').addEventListener('click', () => {
        loadStatistics();
        loadAlerts();
    });
    
    document.getElementById('reset-stats').addEventListener('click', resetStatistics);
    document.getElementById('export-data').addEventListener('click', exportData);
    
    // Load initial alerts
    loadAlerts();
}

async function testPacket() {
    const packet = {
        src_ip: document.getElementById('src-ip').value,
        dst_ip: document.getElementById('dst-ip').value,
        src_port: parseInt(document.getElementById('src-port').value),
        dst_port: parseInt(document.getElementById('dst-port').value),
        protocol: document.getElementById('protocol').value,
        service: document.getElementById('service').value,
        flag: 'SF',
        duration: 0.5,
        src_bytes: 1024,
        dst_bytes: 2048,
        packet_count: 1
    };
    
    try {
        const response = await fetch(`${API_BASE}/detect`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(packet)
        });
        
        const result = await response.json();
        
        if (result.is_intrusion) {
            addAlert(result);
            alert(`⚠️ INTRUSION DETECTED!\n\nType: ${result.attack_type}\nThreat Level: ${result.threat_level}\nConfidence: ${(result.confidence * 100).toFixed(1)}%`);
        } else {
            alert(`✅ Normal Traffic\n\nConfidence: ${(result.confidence * 100).toFixed(1)}%`);
        }
        
        loadStatistics();
    } catch (error) {
        console.error('Error testing packet:', error);
        alert('Error testing packet. Please check the console.');
    }
}

async function simulateAttack() {
    const attackScenarios = [
        {
            name: 'Port Scan',
            packets: Array.from({ length: 10 }, (_, i) => ({
                src_ip: '192.168.1.100',
                dst_ip: '10.0.0.1',
                src_port: 54321 + i,
                dst_port: 20 + i,
                protocol: 'tcp',
                service: 'other',
                flag: 'S0',
                duration: 0.01,
                src_bytes: 40,
                dst_bytes: 0,
                packet_count: 1
            }))
        },
        {
            name: 'DoS Attack',
            packets: Array.from({ length: 5 }, (_, i) => ({
                src_ip: '192.168.1.100',
                dst_ip: '10.0.0.1',
                src_port: 54321,
                dst_port: 80,
                protocol: 'tcp',
                service: 'http',
                flag: 'SF',
                duration: 0.001,
                src_bytes: 5000,
                dst_bytes: 0,
                packet_count: 100 + i * 50
            }))
        }
    ];
    
    const scenario = attackScenarios[Math.floor(Math.random() * attackScenarios.length)];
    
    try {
        const response = await fetch(`${API_BASE}/detect/batch`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(scenario.packets)
        });
        
        const results = await response.json();
        
        const intrusions = results.filter(r => r.is_intrusion);
        
        alert(`🎯 Simulated ${scenario.name}\n\nPackets: ${results.length}\nIntrusions Detected: ${intrusions.length}`);
        
        intrusions.forEach(result => addAlert(result));
        loadStatistics();
    } catch (error) {
        console.error('Error simulating attack:', error);
        alert('Error simulating attack. Please check the console.');
    }
}

async function updateThreshold(value) {
    try {
        const response = await fetch(`${API_BASE}/threshold`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ threshold: value })
        });
        
        const result = await response.json();
        console.log('Threshold updated:', result);
    } catch (error) {
        console.error('Error updating threshold:', error);
    }
}

async function resetStatistics() {
    if (!confirm('Are you sure you want to reset all statistics?')) {
        return;
    }
    
    try {
        await fetch(`${API_BASE}/statistics/reset`, { method: 'POST' });
        
        alertsData = [];
        threatLevels = { critical: 0, high: 0, medium: 0, low: 0 };
        attackTypes = {};
        
        loadStatistics();
        displayAlerts([]);
        updateThreatDistribution([]);
        updateAttackTypes([]);
        
        alert('Statistics reset successfully!');
    } catch (error) {
        console.error('Error resetting statistics:', error);
        alert('Error resetting statistics.');
    }
}

function exportData() {
    const data = {
        alerts: alertsData,
        threatLevels: threatLevels,
        attackTypes: attackTypes,
        exportTime: new Date().toISOString()
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `quantum-ids-export-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    alert('Data exported successfully!');
}
