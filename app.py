from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import threading
import json
import time
from datetime import datetime
import cv2
import numpy as np
from serial_reader import SerialReader
import os
from datetime import datetime
import time
# Initialize sensor_data with safe defaults
sensor_data = {
    "alcohol": 0.0,
    "acceleration_x": 0.0,
    "acceleration_y": 0.0,
    "acceleration_z": 0.0,
    "crash_detected": False,
    "latitude": 12.9716,
    "longitude": 77.5946,
    "speed": 0.0,
    "temperature": 25.0,
    "heart_rate": 75,
    "battery": 85
}
# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# # Global variables for sensor data
# sensor_data = {
#     "alcohol": 0,
#     "acceleration_x": 0,
#     "acceleration_y": 0,
#     "acceleration_z": 0,
#     "crash_detected": False,
#     "latitude": 0,
#     "longitude": 0,
#     "speed": 0,
#     "temperature": 25,
#     "heart_rate": 75,
#     "battery": 85
# }

# Serial reader thread
serial_thread = None
serial_reader = None

# User Model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    return render_template('index.html')

# Add this function before the routes
@app.context_processor
def utility_processor():
    def now():
        return datetime.now()
    return dict(now=now)

# Add the format_float filter
@app.template_filter('format_float')
def format_float_filter(value, precision=2):
    """Format float value with specified precision"""
    if value is None:
        return "0.00"
    try:
        return f"{float(value):.{precision}f}"
    except:
        return "0.00"
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'danger')
            return redirect(url_for('register'))
        
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', 
                         username=current_user.username,
                         sensor_data=sensor_data)

@app.route('/drowsiness')
@login_required
def drowsiness():
    return render_template('drowsiness.html')

@app.route('/sensors')
@login_required
def sensors():
    return render_template('sensors.html', sensor_data=sensor_data)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/get_sensor_data')
@login_required
def get_sensor_data():
    return jsonify(sensor_data)

@app.route('/video_feed')
@login_required
def video_feed():
    from drowsiness_detection import VideoCamera
    return Response(gen(VideoCamera()),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

def gen(camera):
    while True:
        frame = camera.get_frame()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

@app.route('/start_serial')
@login_required
def start_serial():
    global serial_thread, serial_reader
    if not serial_thread or not serial_thread.is_alive():
        serial_reader = SerialReader(callback=update_sensor_data)
        serial_thread = threading.Thread(target=serial_reader.start)
        serial_thread.daemon = True
        serial_thread.start()
        return jsonify({"status": "started"})
    return jsonify({"status": "already running"})

@app.route('/stop_serial')
@login_required
def stop_serial():
    global serial_reader
    if serial_reader:
        serial_reader.stop()
        return jsonify({"status": "stopped"})
    return jsonify({"status": "not running"})

def update_sensor_data(data):
    global sensor_data
    # Parse serial data and update sensor_data dictionary
    try:
        if len(data) >= 4:
            # Data format: [alcohol, accel_x, accel_y, accel_z]
            sensor_data["alcohol"] = float(data[0])
            sensor_data["acceleration_x"] = float(data[1])
            sensor_data["acceleration_y"] = float(data[2])
            sensor_data["acceleration_z"] = float(data[3])
            
            # Calculate acceleration magnitude for crash detection
            acceleration_magnitude = np.sqrt(
                sensor_data["acceleration_x"]**2 +
                sensor_data["acceleration_y"]**2 +
                sensor_data["acceleration_z"]**2
            )
            
            # Update crash detection status
            sensor_data["crash_detected"] = acceleration_magnitude > 15  # Adjust threshold as needed
            
            # Simulate other sensor data (replace with actual GPS when available)
            import random
            sensor_data["temperature"] = 25 + random.uniform(-5, 5)
            sensor_data["heart_rate"] = 75 + random.uniform(-10, 10)
            sensor_data["battery"] = max(0, min(100, sensor_data["battery"] - 0.01))
            
            # Simulate GPS movement based on acceleration
            if not sensor_data["crash_detected"]:
                # Normal movement
                sensor_data["latitude"] += random.uniform(-0.0001, 0.0001)
                sensor_data["longitude"] += random.uniform(-0.0001, 0.0001)
                sensor_data["speed"] = min(120, sensor_data["speed"] + random.uniform(-5, 5))
            else:
                # Crash detected - stop movement
                sensor_data["speed"] = 0
            
            # Log the received data
            print(f"Updated sensor data: Alcohol={sensor_data['alcohol']} PPM, "
                  f"Accel=({sensor_data['acceleration_x']:.2f}, "
                  f"{sensor_data['acceleration_y']:.2f}, "
                  f"{sensor_data['acceleration_z']:.2f}), "
                  f"Crash={sensor_data['crash_detected']}")
            
    except Exception as e:
        print(f"Error updating sensor data: {e}")
        import traceback
        traceback.print_exc()

# Initialize database
with app.app_context():
    db.create_all()
    
    # Create admin user if not exists
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', email='admin@smarthelmet.com')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
@app.route('/cancel_emergency', methods=['POST'])
@login_required
def cancel_emergency():
    global sensor_data
    sensor_data['crash_detected'] = False
    return jsonify({"status": "emergency cancelled"})
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)