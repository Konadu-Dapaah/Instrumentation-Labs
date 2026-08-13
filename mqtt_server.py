from flask import Flask, render_template, request
import paho.mqtt.client as mqtt
import json
app = Flask(__name__)
# Shared global dictionary to hold incoming sensor readings
sensor_data = {}
# Callback triggered when connected to Mosquitto
def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT Broker with code: " + str(rc))
    # Replace 12345678 with your actual Student ID or custom topic
    client.subscribe("esp32/lab4/dashboard")

# Callback triggered when an MQTT message arrives
def on_message(client, userdata, msg):
    global sensor_data
    payload = msg.payload.decode()
    print(f"Message received: {payload}") 
    try:
        sensor_data = json.loads(payload)
    except json.JSONDecodeError:
        print("Invalid JSON received")
# Configure MQTT Client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Connect to local Mosquitto broker
client.connect("localhost", 1883, 60)
client.loop_start()  # Runs MQTT loop in a background thread

# Flask Route to view current data in browser
@app.route('/')
def index():
    return sensor_data

if __name__ == '__main__':
    app.run(debug=True, port=5000)