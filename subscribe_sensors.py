import paho.mqtt.client as mqtt

# Callback when connected
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to Mosquitto MQTT Broker!")
        # Subscribe to all sensor topics
        client.subscribe("esp32/sensors/#")
    else:
        print(f"Failed to connect, return code {rc}")

# Callback when a message is received
def on_message(client, userdata, msg):
    print(f"Topic: {msg.topic} -> Message: {msg.payload.decode('utf-8')}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Connect to local Mosquitto broker
client.connect("localhost", 1883, 60)

# Keep running and listening for messages
client.loop_forever()