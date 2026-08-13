import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import paho.mqtt.client as mqtt
import json
from collections import deque

# Bounded rolling queues for storing the last 20 telemetry values
MAX_POINTS = 20
temperature_data = deque(maxlen=MAX_POINTS)
humidity_data = deque(maxlen=MAX_POINTS)
light_data = deque(maxlen=MAX_POINTS)
distance_data = deque(maxlen=MAX_POINTS)
time_data = deque(maxlen=MAX_POINTS)  # sample counter, not a real timestamp

# --- MQTT Configuration ---
def on_connect(client, userdata, flags, rc, *args):
    print("Connected to MQTT Broker with code: " + str(rc))
    client.subscribe("esp32/12345678/data")
def on_message(client, userdata, msg):
    global temperature_data, humidity_data, light_data, distance_data, time_data
    try:
        payload = json.loads(msg.payload.decode())
        temperature_data.append(payload.get("temperature", 0))
        humidity_data.append(payload.get("humidity", 0))
        light_data.append(payload.get("light", 0))
        distance_data.append(payload.get("distance", 0))

        next_time = (time_data[-1] + 1) if time_data else 1
        time_data.append(next_time)
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error parsing MQTT payload: {e}")

# Initialize MQTT Client
# Start background non-blocking MQTT loop
mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

try:
    mqtt_client.connect("localhost", 1883, 60)
    mqtt_client.loop_start()
except (ConnectionRefusedError, OSError) as e:
    print(f"Could not connect to MQTT broker: {e}")
    print("Dashboard will still start, but no data will appear until the broker is reachable.")

# --- Dash App Setup ---
app = dash.Dash(__name__)
app.title = "Real-Time Sensor Dashboard"

app.layout = html.Div([
    html.H2("ESP32 Real-Time Sensor Dashboard", style={'textAlign': 'center'}),

    # Refresh interval set to 2000 ms (2 seconds)
    dcc.Interval(id='interval-component', interval=2000, n_intervals=0),

    html.Div([
        html.Div([dcc.Graph(id='temp-graph')], style={'width': '50%', 'display': 'inline-block'}),
        html.Div([dcc.Graph(id='humidity-graph')], style={'width': '50%', 'display': 'inline-block'}),
    ]),
    html.Div([
        html.Div([dcc.Graph(id='light-graph')], style={'width': '50%', 'display': 'inline-block'}),
        html.Div([dcc.Graph(id='distance-graph')], style={'width': '50%', 'display': 'inline-block'}),
    ])
])

# --- Dash Callback ---
@app.callback(
    [Output('temp-graph', 'figure'),
     Output('humidity-graph', 'figure'),
     Output('light-graph', 'figure'),
     Output('distance-graph', 'figure')],
    [Input('interval-component', 'n_intervals')]
)
def update_graphs(n):
    x_axis = list(time_data)

    fig1 = go.Figure(data=[go.Scatter(x=x_axis, y=list(temperature_data), mode='lines+markers', line=dict(color='#e53e3e'))])
    fig1.update_layout(title='Temperature (°C)', xaxis_title='Sample Count', yaxis_title='°C', template='plotly_white')

    fig2 = go.Figure(data=[go.Scatter(x=x_axis, y=list(humidity_data), mode='lines+markers', line=dict(color='#3182ce'))])
    fig2.update_layout(title='Humidity (%)', xaxis_title='Sample Count', yaxis_title='%', template='plotly_white')

    fig3 = go.Figure(data=[go.Scatter(x=x_axis, y=list(light_data), mode='lines+markers', line=dict(color='#d69e2e'))])
    fig3.update_layout(title='Light Intensity', xaxis_title='Sample Count', yaxis_title='Analog Value', template='plotly_white')

    fig4 = go.Figure(data=[go.Scatter(x=x_axis, y=list(distance_data), mode='lines+markers', line=dict(color='#38a169'))])
    fig4.update_layout(title='Distance (cm)', xaxis_title='Sample Count', yaxis_title='cm', template='plotly_white')

    return fig1, fig2, fig3, fig4

if __name__ == '__main__':
    # use_reloader=False is important here: Dash's debug reloader restarts this
    # script in a subprocess, which would create a second MQTT client and
    # duplicate every incoming data point.
    app.run(debug=True, port=8050)