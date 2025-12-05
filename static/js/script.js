// Update sensor data every 2 seconds
function updateSensorData() {
    fetch('/get_sensor_data')
        .then(response => response.json())
        .then(data => {
            // Update alcohol level
            document.getElementById('alcohol-level').textContent = data.alcohol.toFixed(2);
            document.getElementById('alcohol-level').className = 
                data.alcohol > 50 ? 'sensor-value status-danger' : 
                data.alcohol > 20 ? 'sensor-value status-warning' : 
                'sensor-value status-safe';
            
            // Update acceleration
            document.getElementById('accel-x').textContent = data.acceleration_x.toFixed(2);
            document.getElementById('accel-y').textContent = data.acceleration_y.toFixed(2);
            document.getElementById('accel-z').textContent = data.acceleration_z.toFixed(2);
            
            // Update crash status
            const crashStatus = document.getElementById('crash-status');
            if (data.crash_detected) {
                crashStatus.textContent = 'CRASH DETECTED!';
                crashStatus.className = 'sensor-status status-danger';
                showAlert('Crash Detected!', 'danger');
            } else {
                crashStatus.textContent = 'Normal';
                crashStatus.className = 'sensor-status status-safe';
            }
            
            // Update GPS
            document.getElementById('latitude').textContent = data.latitude.toFixed(6);
            document.getElementById('longitude').textContent = data.longitude.toFixed(6);
            document.getElementById('speed').textContent = data.speed.toFixed(1);
            
            // Update other sensors
            document.getElementById('temperature').textContent = data.temperature.toFixed(1);
            document.getElementById('heart-rate').textContent = data.heart_rate;
            document.getElementById('battery').textContent = data.battery;
            
            // Update battery indicator
            const batteryBar = document.getElementById('battery-bar');
            batteryBar.style.width = data.battery + '%';
            batteryBar.className = 
                data.battery > 70 ? 'progress-bar bg-success' :
                data.battery > 30 ? 'progress-bar bg-warning' :
                'progress-bar bg-danger';
        })
        .catch(error => console.error('Error fetching sensor data:', error));
}

// Start/Stop serial connection
function startSerial() {
    fetch('/start_serial')
        .then(response => response.json())
        .then(data => {
            showAlert('Serial connection started', 'success');
            document.getElementById('serial-status').textContent = 'Connected';
            document.getElementById('serial-status').className = 'sensor-status status-safe';
        });
}

function stopSerial() {
    fetch('/stop_serial')
        .then(response => response.json())
        .then(data => {
            showAlert('Serial connection stopped', 'info');
            document.getElementById('serial-status').textContent = 'Disconnected';
            document.getElementById('serial-status').className = 'sensor-status status-danger';
        });
}
// Crash-specific functions
function updateCrashDisplay(data) {
    const crashStatus = document.getElementById('crash-status');
    const emergencyActions = document.getElementById('emergency-actions');
    const accelMagnitude = document.getElementById('accel-magnitude');
    const accelProgress = document.getElementById('accel-progress');
    
    if (data.crash_detected) {
        crashStatus.innerHTML = '⚠️ CRASH DETECTED! ⚠️';
        crashStatus.style.color = '#f44336';
        crashStatus.style.animation = 'pulse 0.5s infinite';
        
        emergencyActions.style.display = 'block';
        
        // Play alert sound
        playCrashAlert();
        
        // Show browser notification
        if (Notification.permission === 'granted') {
            new Notification('CRASH DETECTED!', {
                body: 'Emergency services have been notified.',
                icon: '/static/alert-icon.png'
            });
        }
    } else {
        crashStatus.innerHTML = 'Normal';
        crashStatus.style.color = 'var(--accent-green)';
        crashStatus.style.animation = 'none';
        emergencyActions.style.display = 'none';
    }
    
    // Update acceleration magnitude
    const magnitude = Math.sqrt(
        data.acceleration_x**2 + 
        data.acceleration_y**2 + 
        data.acceleration_z**2
    ).toFixed(2);
    
    if (accelMagnitude) accelMagnitude.textContent = magnitude;
    
    // Update progress bar
    if (accelProgress) {
        const progressPercent = Math.min(100, (magnitude / 30) * 100);
        accelProgress.style.width = progressPercent + '%';
        accelProgress.style.background = magnitude > 20 ? '#f44336' : 
                                        magnitude > 15 ? '#ff9800' : '#4caf50';
    }
}

function playCrashAlert() {
    // Create and play alert sound
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    oscillator.frequency.value = 800;
    oscillator.type = 'sine';
    
    gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
    
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.5);
}

function cancelEmergency() {
    // Send request to cancel emergency
    fetch('/cancel_emergency', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ cancel: true })
    })
    .then(response => response.json())
    .then(data => {
        showAlert('Emergency cancelled', 'info');
        document.getElementById('emergency-actions').style.display = 'none';
    });
}

// Request notification permission
if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
}

// Update the main updateSensorData function to include crash display
function updateSensorData() {
    fetch('/get_sensor_data')
        .then(response => response.json())
        .then(data => {
            // Update all sensor values...
            updateCrashDisplay(data);
            // ... rest of your update code
        })
        .catch(error => console.error('Error:', error));
}
// Show alert message
function showAlert(message, type) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.getElementById('alert-container');
    container.appendChild(alertDiv);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

// Initialize map (simulated)
function initMap() {
    // In a real application, you would integrate with Google Maps or Leaflet
    const mapElement = document.getElementById('map');
    if (mapElement) {
        mapElement.innerHTML = `
            <div style="width:100%;height:100%;background:linear-gradient(135deg,#2c3e50,#4ca1af);
                        display:flex;align-items:center;justify-content:center;color:white;">
                <div style="text-align:center;">
                    <i class="fas fa-map-marker-alt" style="font-size:3rem;"></i>
                    <p>GPS Tracking Active</p>
                    <small>Live location tracking enabled</small>
                </div>
            </div>
        `;
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Update sensor data every 2 seconds
    setInterval(updateSensorData, 2000);
    
    // Initialize map
    initMap();
    
    // Update sensor data immediately
    updateSensorData();
    
    // Handle form submissions
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
    
    // Auto-start serial connection on sensors page
    if (window.location.pathname.includes('/sensors')) {
        setTimeout(startSerial, 1000);
    }
});

// Video stream controls for drowsiness page
function startVideoStream() {
    const videoContainer = document.getElementById('video-container');
    videoContainer.innerHTML = `
        <img src="/video_feed" class="video-feed" alt="Live Video Feed">
        <div class="alert-badge">Live</div>
    `;
    showAlert('Drowsiness detection started', 'success');
}

function stopVideoStream() {
    const videoContainer = document.getElementById('video-container');
    videoContainer.innerHTML = `
        <div style="padding:100px;text-align:center;color:#666;">
            <i class="fas fa-video" style="font-size:3rem;"></i>
            <p>Video stream stopped</p>
        </div>
    `;
    showAlert('Drowsiness detection stopped', 'info');
}