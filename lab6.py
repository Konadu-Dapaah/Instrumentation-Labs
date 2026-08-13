import dash
from dash import dcc, html
from dash import Input, Output
import plotly.graph_objs as go
import paho.mqtt.client as mqtt
import json
from datetime import datetime
from collections import deque

# Bounded rolling queues for storing the last 20 telemetry values
MAX_POINTS = 20
temperature_data = deque(maxlen=MAX_POINTS)
humidity_data = deque(maxlen=MAX_POINTS)
light_data = deque(maxlen=MAX_POINTS)
distance_data = deque(maxlen=MAX_POINTS)
time_data = deque(maxlen=MAX_POINTS)  # sample counter, not a real timestamp

connection_status = {"connected": False, "last_message": None}

# --- MQTT Configuration ---
def on_connect(client, userdata, flags, rc, *args):
    print("Connected to MQTT Broker with code: " + str(rc))
    connection_status["connected"] = True
    client.subscribe("esp32/12345678/data")

def on_disconnect(client, userdata, rc, *args):
    connection_status["connected"] = False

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
        connection_status["last_message"] = datetime.now().strftime("%H:%M:%S")
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error parsing MQTT payload: {e}")

# Initialize MQTT Client
# Start background non-blocking MQTT loop
mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.on_connect = on_connect
mqtt_client.on_disconnect = on_disconnect
mqtt_client.on_message = on_message

try:
    mqtt_client.connect("localhost", 1883, 60)
    mqtt_client.loop_start()
except (ConnectionRefusedError, OSError) as e:
    print(f"Could not connect to MQTT broker: {e}")
    print("Dashboard will still start, but no data will appear until the broker is reachable.")

# --- Design tokens ---
BG = "#0B0F14"
PANEL = "#121820"
PANEL_BORDER = "#212B36"
GRID = "#1B242F"
TEXT_PRIMARY = "#E7EDF3"
TEXT_MUTED = "#7C8B9B"
TEXT_FAINT = "#4C5866"

SENSORS = {
    "temperature": {
        "label": "Temperature",
        "unit": "°C",
        "accent": "#FF6B5B",
        "accent_soft": "rgba(255, 107, 91, 0.12)",
        "data": temperature_data,
        "fmt": "{:.1f}",
    },
    "humidity": {
        "label": "Humidity",
        "unit": "%",
        "accent": "#4FC3E8",
        "accent_soft": "rgba(79, 195, 232, 0.12)",
        "data": humidity_data,
        "fmt": "{:.1f}",
    },
    "light": {
        "label": "Light Intensity",
        "unit": "raw",
        "accent": "#F5C542",
        "accent_soft": "rgba(245, 197, 66, 0.12)",
        "data": light_data,
        "fmt": "{:.0f}",
    },
    "distance": {
        "label": "Distance",
        "unit": "cm",
        "accent": "#6EE7B7",
        "accent_soft": "rgba(110, 231, 183, 0.12)",
        "data": distance_data,
        "fmt": "{:.1f}",
    },
}

FONT_MONO = "'IBM Plex Mono', 'SFMono-Regular', Consolas, monospace"
FONT_SANS = "'Inter', -apple-system, sans-serif"

# --- Dash App Setup ---
app = dash.Dash(__name__)
app.title = "Sensor Node · Live Telemetry"

app.index_string = """
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { box-sizing: border-box; }
            body {
                background-color: """ + BG + """;
                margin: 0;
                font-family: """ + FONT_SANS + """;
            }
            .card {
                background-color: """ + PANEL + """;
                border: 1px solid """ + PANEL_BORDER + """;
                border-radius: 10px;
                transition: border-color 0.2s ease;
            }
            .card:hover {
                border-color: #2E3B48;
            }
            .pulse-dot {
                animation: pulse 1.8s ease-in-out infinite;
            }
            @keyframes pulse {
                0%   { opacity: 1; }
                50%  { opacity: 0.35; }
                100% { opacity: 1; }
            }
            ::-webkit-scrollbar { width: 8px; height: 8px; }
            ::-webkit-scrollbar-track { background: """ + BG + """; }
            ::-webkit-scrollbar-thumb { background: """ + PANEL_BORDER + """; border-radius: 4px; }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""


def sensor_card(key):
    s = SENSORS[key]
    return html.Div(
        className="card",
        style={"padding": "20px 22px", "display": "flex", "flexDirection": "column", "gap": "10px"},
        children=[
            # Label row
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "8px"},
                children=[
                    html.Div(style={
                        "width": "8px", "height": "8px", "borderRadius": "2px",
                        "backgroundColor": s["accent"],
                    }),
                    html.Span(s["label"].upper(), style={
                        "fontFamily": FONT_MONO, "fontSize": "11px", "letterSpacing": "1.5px",
                        "color": TEXT_MUTED, "fontWeight": "600",
                    }),
                ],
            ),
            # Big value row
            html.Div(
                style={"display": "flex", "alignItems": "baseline", "gap": "6px"},
                children=[
                    html.Span(id=f"{key}-value", style={
                        "fontFamily": FONT_MONO, "fontSize": "34px", "fontWeight": "600",
                        "color": TEXT_PRIMARY, "lineHeight": "1",
                    }),
                    html.Span(s["unit"], style={
                        "fontFamily": FONT_MONO, "fontSize": "14px", "color": TEXT_FAINT,
                    }),
                ],
            ),
            # Sparkline graph
            dcc.Graph(
                id=f"{key}-graph",
                config={"displayModeBar": False},
                style={"height": "120px"},
            ),
        ],
    )


def status_pill():
    return html.Div(
        id="status-pill",
        style={
            "display": "flex", "alignItems": "center", "gap": "8px",
            "padding": "7px 14px", "borderRadius": "999px",
            "border": f"1px solid {PANEL_BORDER}", "backgroundColor": PANEL,
        },
        children=[
            html.Div(id="status-dot", className="pulse-dot", style={
                "width": "7px", "height": "7px", "borderRadius": "50%",
                "backgroundColor": "#6EE7B7",
            }),
            html.Span(id="status-text", style={
                "fontFamily": FONT_MONO, "fontSize": "11px", "letterSpacing": "1px",
                "color": TEXT_MUTED, "fontWeight": "600",
            }),
        ],
    )


app.layout = html.Div(
    style={
        "backgroundColor": BG, "minHeight": "100vh",
        "padding": "36px 40px 60px", "fontFamily": FONT_SANS,
    },
    children=[
        dcc.Interval(id="interval-component", interval=2000, n_intervals=0),

        # Header
        html.Div(
            style={
                "display": "flex", "justifyContent": "space-between", "alignItems": "flex-start",
                "marginBottom": "32px", "flexWrap": "wrap", "gap": "16px",
            },
            children=[
                html.Div(children=[
                    html.Div("SENSOR NODE · 12345678", style={
                        "fontFamily": FONT_MONO, "fontSize": "12px", "letterSpacing": "2px",
                        "color": TEXT_FAINT, "marginBottom": "6px", "fontWeight": "600",
                    }),
                    html.H1("Live Telemetry", style={
                        "fontFamily": FONT_SANS, "fontSize": "28px", "fontWeight": "700",
                        "color": TEXT_PRIMARY, "margin": "0",
                    }),
                    html.Div("ESP32 · MQTT · rolling window of last 20 samples", style={
                        "fontFamily": FONT_SANS, "fontSize": "13px", "color": TEXT_MUTED,
                        "marginTop": "6px",
                    }),
                ]),
                status_pill(),
            ],
        ),

        # Card grid
        html.Div(
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(auto-fit, minmax(260px, 1fr))",
                "gap": "18px",
            },
            children=[sensor_card(k) for k in SENSORS],
        ),

        # Footer
        html.Div(id="footer-note", style={
            "fontFamily": FONT_MONO, "fontSize": "11px", "color": TEXT_FAINT,
            "marginTop": "32px", "letterSpacing": "0.5px",
        }),
    ],
)


def make_figure(key):
    s = SENSORS[key]
    x_axis = list(time_data)
    y_axis = list(s["data"])

    fig = go.Figure(
        data=[
            go.Scatter(
                x=x_axis, y=y_axis, mode="lines",
                line=dict(color=s["accent"], width=2, shape="spline"),
                fill="tozeroy", fillcolor=s["accent_soft"],
                hovertemplate="%{y}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=4, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(
            showgrid=True, gridcolor=GRID, gridwidth=1,
            zeroline=False, showticklabels=True,
            tickfont=dict(color=TEXT_FAINT, size=9, family=FONT_MONO),
            ticks="",
        ),
        font=dict(family=FONT_MONO),
    )
    return fig


# --- Dash Callback ---
outputs = []
for key in SENSORS:
    outputs.append(Output(f"{key}-graph", "figure"))
for key in SENSORS:
    outputs.append(Output(f"{key}-value", "children"))
outputs += [
    Output("status-dot", "style"),
    Output("status-text", "children"),
    Output("footer-note", "children"),
]


@app.callback(outputs, [Input("interval-component", "n_intervals")])
def update_dashboard(n):
    figures = [make_figure(key) for key in SENSORS]

    values = []
    for key in SENSORS:
        s = SENSORS[key]
        d = s["data"]
        values.append(s["fmt"].format(d[-1]) if d else "—")

    connected = connection_status["connected"]
    dot_style = {
        "width": "7px", "height": "7px", "borderRadius": "50%",
        "backgroundColor": "#6EE7B7" if connected else "#4C5866",
    }
    status_text = "LIVE" if connected else "OFFLINE"

    last = connection_status["last_message"]
    count = len(time_data)
    footer = f"{count} / {MAX_POINTS} samples buffered"
    if last:
        footer += f"  ·  last update {last}"

    return (*figures, *values, dot_style, status_text, footer)


if __name__ == "__main__":
    # use_reloader=False is important here: Dash's debug reloader restarts this
    # script in a subprocess, which would create a second MQTT client and
    # duplicate every incoming data point.
    app.run(debug=True, port=8050, use_reloader=False)