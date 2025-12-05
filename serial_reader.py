import serial
import time
import threading
import re
import telepot
bot=telepot.Bot('8500891911:AAFh7hPbEiQtPB8aL4CXL5nSwL-RPQpOBHQ')
class SerialReader:
    def __init__(self, port='COM3', baudrate=9600, callback=None):
        self.port = port
        self.baudrate = baudrate
        self.callback = callback
        self.running = False
        self.serial_conn = None
        self.buffer = ""  # Buffer for partial lines
        self.data_buffer = {
            'alcohol': 0,
            'acceleration_x': 0,
            'acceleration_y': 0,
            'acceleration_z': 0,
            'crash_detected': False
        }
        
    def start(self):
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS,
                timeout=1
            )
            print(f"Connected to {self.port} at {self.baudrate} baud")
            
            self.running = True
            while self.running:
                if self.serial_conn.in_waiting > 0:
                    try:
                        # Read raw bytes
                        raw_data = self.serial_conn.readline()
                        
                        # Decode with error handling
                        try:
                            decoded_data = raw_data.decode('utf-8', errors='ignore').strip()
                        except UnicodeDecodeError:
                            decoded_data = raw_data.decode('ascii', errors='ignore').strip()
                        
                        # Process the data
                        if decoded_data:
                            self.process_line(decoded_data)
                            
                    except Exception as e:
                        print(f"Error reading serial data: {e}")
                
                time.sleep(0.01)  # Small delay to prevent CPU overload
                
        except serial.SerialException as e:
            print(f"Serial connection error: {e}")
            print("Starting simulation mode...")
            self.simulate_data()
            
        finally:
            if self.serial_conn:
                self.serial_conn.close()
    
    def process_line(self, line):
        """Parse different types of serial data lines"""
        print(f"Raw line: '{line}'")  # Debug print
        
        # Handle ALCOHOL LEVEL data
        if 'ALCOHOL LEVEL' in line:
            try:
                # Extract number using regex
                match = re.search(r'ALCOHOL LEVEL\s*:?\s*([-+]?\d*\.?\d+)', line)
                if match:
                    alcohol_value = float(match.group(1))
                    self.data_buffer['alcohol'] = alcohol_value
                    print(f"Alcohol: {alcohol_value} PPM")
                    
                    # Send update if we have complete data
                    self.check_and_send_data()
            except ValueError as e:
                print(f"Error parsing alcohol data: {e}")
        
        # Handle acceleration values (single numbers)
        elif re.match(r'^[-+]?\d*\.?\d+$', line.strip()) and 'X:' not in line:
            try:
                value = float(line.strip())
                
                # Determine which acceleration value this is based on context
                if self.data_buffer['acceleration_x'] == 0:
                    self.data_buffer['acceleration_x'] = value
                elif self.data_buffer['acceleration_y'] == 0:
                    self.data_buffer['acceleration_y'] = value
                elif self.data_buffer['acceleration_z'] == 0:
                    self.data_buffer['acceleration_z'] = value
                    print(f"Acceleration: X={self.data_buffer['acceleration_x']}, "
                          f"Y={self.data_buffer['acceleration_y']}, "
                          f"Z={self.data_buffer['acceleration_z']}")
                    
                    # Check for crash based on acceleration magnitude
                    self.check_crash()
                    
                    # Send update
                    self.check_and_send_data()
            except ValueError as e:
                print(f"Error parsing acceleration data: {e}")
        
        # Handle formatted acceleration line (X: 8.67  Y: -1.06  Z: 1.88  m/s^2)
        elif 'X:' in line and 'Y:' in line and 'Z:' in line:
            try:
                # Extract all numbers using regex
                matches = re.findall(r'[-+]?\d*\.?\d+', line)
                if len(matches) >= 3:
                    self.data_buffer['acceleration_x'] = float(matches[0])
                    self.data_buffer['acceleration_y'] = float(matches[1])
                    self.data_buffer['acceleration_z'] = float(matches[2])
                    print(f"Formatted Accel: X={self.data_buffer['acceleration_x']}, "
                          f"Y={self.data_buffer['acceleration_y']}, "
                          f"Z={self.data_buffer['acceleration_z']}")
                    
                    # Check for crash
                    self.check_crash()
                    
                    # Send update
                    self.check_and_send_data()
            except ValueError as e:
                print(f"Error parsing formatted acceleration: {e}")
        
        # Handle crash detection messages
        elif any(crash_msg in line.upper() for crash_msg in ['CRASH DETECTED', 'ACCIDENT DETECTED']):
            self.data_buffer['crash_detected'] = True
            print("CRASH DETECTED!")
            bot.sendMessage('1990509450',str('CRASH DETECTED AT https://maps.app.goo.gl/n9E5oX5MLgaWsZk7A?g_st=aw'))
            
            # Send immediate crash alert
            self.send_data()
        
        # Reset crash status if message doesn't indicate crash
        elif line.strip() and not any(crash_msg in line.upper() for crash_msg in ['CRASH DETECTED', 'ACCIDENT DETECTED']):
            self.data_buffer['crash_detected'] = False
    
    def check_crash(self):
        """Check if acceleration indicates a crash"""
        x = self.data_buffer['acceleration_x']
        y = self.data_buffer['acceleration_y']
        z = self.data_buffer['acceleration_z']
        
        # Calculate magnitude
        magnitude = (x**2 + y**2 + z**2)**0.5
        
        # Crash detection logic
        if magnitude > 20:  # Adjust threshold as needed
            self.data_buffer['crash_detected'] = True
            print(f"Crash detected! Magnitude: {magnitude}")
        else:
            self.data_buffer['crash_detected'] = False
    
    def check_and_send_data(self):
        """Send data if we have complete alcohol and acceleration values"""
        if (self.data_buffer['alcohol'] > 0 and 
            self.data_buffer['acceleration_x'] != 0 and
            self.data_buffer['acceleration_y'] != 0 and
            self.data_buffer['acceleration_z'] != 0):
            self.send_data()
    
    def send_data(self):
        """Send parsed data to callback"""
        if self.callback:
            # Convert to list format expected by the callback
            data_list = [
                str(self.data_buffer['alcohol']),
                str(self.data_buffer['acceleration_x']),
                str(self.data_buffer['acceleration_y']),
                str(self.data_buffer['acceleration_z'])
            ]
            self.callback(data_list)
            
            # Reset acceleration values (but keep alcohol value)
            self.data_buffer['acceleration_x'] = 0
            self.data_buffer['acceleration_y'] = 0
            self.data_buffer['acceleration_z'] = 0
    
    def simulate_data(self):
        """Simulate data for development purposes"""
        import random
        import time
        
        print("Starting data simulation...")
        self.running = True
        
        message_patterns = [
            lambda: f"ALCOHOL LEVEL :{random.uniform(10, 200):.2f}\r\n",
            lambda: f"{random.uniform(-10, 10):.2f}\r\n",
            lambda: f"{random.uniform(-10, 10):.2f}\r\n",
            lambda: f"X: {random.uniform(-10, 10):.2f}  Y: {random.uniform(-10, 10):.2f}  Z: {random.uniform(-10, 10):.2f}  m/s^2\r\n",
            lambda: "CRASH DETECTED\r\n" if random.random() < 0.1 else "ACCIDENT DETECTED\r\n" if random.random() < 0.05 else "\r\n"
        ]
        
        pattern_index = 0
        while self.running:
            # Generate simulated message
            message = message_patterns[pattern_index]()
            print(f"Simulated: {message.strip()}")
            
            # Process the simulated message
            self.process_line(message.strip())
            
            # Move to next pattern
            pattern_index = (pattern_index + 1) % len(message_patterns)
            
            time.sleep(1)  # Simulate real sensor timing
    
    def stop(self):
        self.running = False
        if self.serial_conn:
            self.serial_conn.close()