
import network
import socket
import time
import json
from machine import Pin, time_pulse_us

# ==========================================
# 1. WIFI ACCESS POINT
# ==========================================

ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(essid="Smart_Traffic", password="Traffic123")

while not ap.active():
    time.sleep(1)

print("WIFI STARTED")
print("IP ADDRESS:", ap.ifconfig()[0])

# ==========================================
# 2. PHONE DASHBOARD
# ==========================================

HTML = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Traffic Dashboard</title>
<style>
body {
    font-family: Arial;
    background: #101827;
    color: white;
    text-align: center;
    margin: 0;
    padding: 15px;
}
h1 { color: #38bdf8; }
h2 { color: #cbd5e1; }
.status {
    background: #1e293b;
    padding: 15px;
    margin: 12px auto;
    border-radius: 12px;
    max-width: 500px;
}
.roads {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    max-width: 500px;
    margin: auto;
}
.road {
    background: #1e293b;
    border-radius: 12px;
    padding: 15px 5px;
}
.lights {
    display: flex;
    justify-content: center;
    gap: 9px;
    margin: 12px;
}
.light {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #475569;
}
.red.on { background: #ef4444; }
.yellow.on { background: #facc15; }
.green.on { background: #22c55e; }
.value {
    font-size: 19px;
    font-weight: bold;
}
.small { color: #94a3b8; font-size: 13px; }
</style>
</head>
<body>

<h1>SMART TRAFFIC</h1>
<h2>Live Monitoring Dashboard</h2>

<div class="status">
    <div class="small">CURRENT GREEN GROUP</div>
    <div class="value" id="group">Connecting...</div>
    <div class="small" id="phase">Loading...</div>
</div>
<div class="status">
    <div class="small">GREEN ELAPSED</div>
    <div class="value" id="green-elapsed">0 seconds</div>

    <div class="small">TOTAL RED WAITING</div>
    <div class="value" id="total-wait">0.0 seconds</div>
</div>

<div class="roads">

<div class="road">
<h2>North</h2>
<div class="lights">
<div id="North-red" class="light red"></div>
<div id="North-yellow" class="light yellow"></div>
<div id="North-green" class="light green"></div>
</div>
<div class="value" id="North-distance">--</div>
<div class="small">Distance (cm)</div>
<div class="value" id="North-wait">0 s</div>
<div class="small">Waiting time</div>
<div id="North-vehicle">No vehicle</div>
</div>

<div class="road">
<h2>South</h2>
<div class="lights">
<div id="South-red" class="light red"></div>
<div id="South-yellow" class="light yellow"></div>
<div id="South-green" class="light green"></div>
</div>
<div class="value" id="South-distance">--</div>
<div class="small">Distance (cm)</div>
<div class="value" id="South-wait">0 s</div>
<div class="small">Waiting time</div>
<div id="South-vehicle">No vehicle</div>
</div>

<div class="road">
<h2>East</h2>
<div class="lights">
<div id="East-red" class="light red"></div>
<div id="East-yellow" class="light yellow"></div>
<div id="East-green" class="light green"></div>
</div>
<div class="value" id="East-distance">--</div>
<div class="small">Distance (cm)</div>
<div class="value" id="East-wait">0 s</div>
<div class="small">Waiting time</div>
<div id="East-vehicle">No vehicle</div>
</div>

<div class="road">
<h2>West</h2>
<div class="lights">
<div id="West-red" class="light red"></div>
<div id="West-yellow" class="light yellow"></div>
<div id="West-green" class="light green"></div>
</div>
<div class="value" id="West-distance">--</div>
<div class="small">Distance (cm)</div>
<div class="value" id="West-wait">0 s</div>
<div class="small">Waiting time</div>
<div id="West-vehicle">No vehicle</div>
</div>

</div>

<div class="status">
<div class="small">LAST UPDATE</div>
<div id="updated">Waiting for data...</div>
</div>

<script>
async function updateDashboard() {
    try {
        const response = await fetch("/data");
        const data = await response.json();

        document.getElementById("group").textContent =
            data.group + " GREEN";

        document.getElementById("phase").textContent =
            data.phase;
        document.getElementById("green-elapsed").textContent =
            data.green_elapsed + " seconds";

        document.getElementById("total-wait").textContent =
            data.total_wait + " seconds";

        for (const road of ["North","South","East","West"]) {
            const info = data.roads[road];

            for (const colour of ["red","yellow","green"]) {
                const light = document.getElementById(
                    road + "-" + colour
                );

                light.classList.toggle(
                    "on",
                    info.signal === colour
                );
            }

            document.getElementById(road + "-distance").textContent =
                info.distance === null ? "--" :
                Number(info.distance).toFixed(1);

            document.getElementById(road + "-wait").textContent =
                (info.wait / 1000).toFixed(1) + " s";

            document.getElementById(road + "-vehicle").textContent =
                info.vehicle ? "Vehicle detected" : "No vehicle";
        }

        document.getElementById("updated").textContent =
            new Date().toLocaleTimeString();

    } catch (error) {
        document.getElementById("updated").textContent =
            "Connection lost - retrying";
    }
}

updateDashboard();
setInterval(updateDashboard, 500);
</script>

</body>
</html>
"""

# ==========================================
# 3. WEB SERVER
# ==========================================

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 80))
server.listen(3)
server.settimeout(0)

print("WEB SERVER READY")
print("Open http://192.168.4.1/ on your phone")

# Dashboard data
distance_values = {
    "North": None,
    "South": None,
    "East": None,
    "West": None
}

signal_state = {
    "North": "red",
    "South": "red",
    "East": "red",
    "West": "red"
}

current_group_display = "NS"
phase_display = "Starting"
green_elapsed_display = 0
total_wait_display = 0.0


def send_response(conn, content, content_type):
    if isinstance(content, str):
        content = content.encode()

    header = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: " + content_type + "\r\n"
        "Content-Length: " + str(len(content)) + "\r\n"
        "Connection: close\r\n"
        "Cache-Control: no-store\r\n\r\n"
    )

    conn.sendall(header.encode() + content)


def web_service():
    try:
        conn, address = server.accept()
    except OSError:
        return

    try:
        conn.settimeout(0.2)
        request = conn.recv(1024)

        if not request:
            conn.close()
            return

        request_line = request.decode().split("\r\n")[0]
        path = request_line.split(" ")[1]

        if path == "/" or path.startswith("/?"):
            send_response(conn, HTML, "text/html")

        elif path.startswith("/data"):
            data = {
                "group": current_group_display,
                "phase": phase_display,
                "green_elapsed": green_elapsed_display,
                "total_wait": round(total_wait_display, 1),
                "roads": {}
            }

            for road in sensors:
                data["roads"][road] = {
                    "signal": signal_state[road],
                    "distance": distance_values[road],
                    "vehicle": vehicle_present[road],
                    "wait": waiting[road]
                }

            send_response(
                conn,
                json.dumps(data),
                "application/json"
            )

        else:
            send_response(conn, "Not found", "text/plain")

    except Exception as error:
        print("WEB ERROR:", error)

    finally:
        conn.close()


def wait_with_web(seconds):
    end_time = time.ticks_add(
        time.ticks_ms(),
        int(seconds * 1000)
    )

    while time.ticks_diff(end_time, time.ticks_ms()) > 0:
        web_service()
        time.sleep_ms(50)


# ==========================================
# 4. SENSOR AND LED CONFIGURATION
# ==========================================

sensors = {
    "North": (4, 34),
    "South": (5, 35),
    "East": (32, 36),
    "West": (33, 39)
}

lights = {
    "North": {"red": 13, "yellow": 14, "green": 16},
    "South": {"red": 17, "yellow": 18, "green": 19},
    "East": {"red": 21, "yellow": 22, "green": 23},
    "West": {"red": 25, "yellow": 26, "green": 27}
}

GROUPS = {
    "NS": ("North", "South"),
    "EW": ("East", "West")
}

DETECTION_ENTER_CM = 4.0
DETECTION_EXIT_CM = 2.0

BASELINE_SAMPLES = 21
MAX_ATTEMPTS = 42
MIN_VALID_READINGS = 15

CONFIRM_READINGS = 3
SENSOR_GAP_MS = 60

PRIORITY_CHECK = 35
PRIORITY_WAIT_MS = 45000
MAX_GREEN = 60

YELLOW_TIME = 5
ALL_RED_TIME = 0

baseline = {}

vehicle_present = {
    road: False for road in sensors
}

waiting = {
    road: 0 for road in sensors
}

candidate_state = {
    road: False for road in sensors
}

candidate_count = {
    road: 0 for road in sensors
}

sensor_pins = {}

for road, pins in sensors.items():
    trig_pin, echo_pin = pins
    trig = Pin(trig_pin, Pin.OUT)
    echo = Pin(echo_pin, Pin.IN)
    trig.value(0)
    sensor_pins[road] = (trig, echo)

led_pins = {}

for road, pins in lights.items():
    led_pins[road] = {
        "red": Pin(pins["red"], Pin.OUT),
        "yellow": Pin(pins["yellow"], Pin.OUT),
        "green": Pin(pins["green"], Pin.OUT)
    }


# ==========================================
# 5. SENSOR FUNCTIONS
# ==========================================

def get_distance(road):
    trig, echo = sensor_pins[road]

    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)

    trig.value(0)

    try:
        duration = time_pulse_us(echo, 1, 30000)
    except OSError:
        return None

    if duration <= 0:
        return None

    return (duration * 0.0343) / 2


def calibrate_sensors():
    print("\n================================")
    print(" SENSOR CALIBRATION STARTED")
    print("================================")
    print("Keep all four roads EMPTY.")

    wait_with_web(2)

    for road in sensors:
        readings = []
        attempts = 0

        print("\nCalibrating:", road)

        while (
            len(readings) < BASELINE_SAMPLES
            and attempts < MAX_ATTEMPTS
        ):
            web_service()

            distance = get_distance(road)
            attempts += 1

            if distance is not None:
                readings.append(distance)

            wait_with_web(0.1)

        if len(readings) < MIN_VALID_READINGS:
            raise RuntimeError(
                "Calibration failed for " + road
            )

        readings.sort()
        middle = len(readings) // 2
        baseline[road] = readings[middle]

        print(
            road,
            "Baseline:",
            round(baseline[road], 2),
            "cm"
        )

    print("\nCalibration completed!")


def detect_vehicle(road, distance):
    if distance is None:
        return

    difference = baseline[road] - distance
    current_state = vehicle_present[road]

    if current_state:
        if difference <= DETECTION_EXIT_CM:
            desired_state = False
        else:
            desired_state = True
    else:
        if difference >= DETECTION_ENTER_CM:
            desired_state = True
        else:
            desired_state = False

    if desired_state == current_state:
        candidate_state[road] = current_state
        candidate_count[road] = 0
        return

    if desired_state == candidate_state[road]:
        candidate_count[road] += 1
    else:
        candidate_state[road] = desired_state
        candidate_count[road] = 1

    if candidate_count[road] >= CONFIRM_READINGS:
        vehicle_present[road] = desired_state
        candidate_count[road] = 0

        if desired_state:
            print("\nVehicle detected on", road)
        else:
            print("\nVehicle left", road)
            waiting[road] = 0


def update_waiting(road, distance, dt_ms, red_group):
    detect_vehicle(road, distance)

    if road in GROUPS[red_group]:
        if vehicle_present[road]:
            waiting[road] += dt_ms


def group_waiting_time(group):
    road1, road2 = GROUPS[group]
    return waiting[road1] + waiting[road2]


def clear_group_waiting(group):
    for road in GROUPS[group]:
        waiting[road] = 0


# ==========================================
# 6. TRAFFIC LIGHT FUNCTIONS
# ==========================================

def all_red():
    global phase_display

    phase_display = "ALL ROADS RED"

    for road in lights:
        led_pins[road]["red"].value(1)
        led_pins[road]["yellow"].value(0)
        led_pins[road]["green"].value(0)
        signal_state[road] = "red"


def set_group_green(group):
    global current_group_display, phase_display

    all_red()

    current_group_display = group
    phase_display = group + " GREEN"

    for road in GROUPS[group]:
        led_pins[road]["red"].value(0)
        led_pins[road]["green"].value(1)
        signal_state[road] = "green"

    print("\n", group, "GREEN")


def set_group_yellow(group):
    global phase_display

    phase_display = group + " YELLOW"

    for road in GROUPS[group]:
        led_pins[road]["green"].value(0)
        led_pins[road]["yellow"].value(1)
        signal_state[road] = "yellow"

    print("\n", group, "YELLOW")


def switch_group(current_group, next_group):
    print("\n================================")
    print(" TRAFFIC LIGHT TRANSITION")
    print("================================")
    print(current_group, "->", next_group)

    set_group_yellow(current_group)
    wait_with_web(YELLOW_TIME)

    all_red()
    print("\nALL ROADS RED")

    wait_with_web(ALL_RED_TIME)

    clear_group_waiting(next_group)
    set_group_green(next_group)

    print("\nTransition completed!")


# ==========================================
# 7. MAIN TRAFFIC CONTROL ALGORITHM
# ==========================================

def main():
    global current_group_display
    global green_elapsed_display, total_wait_display

    print("\n================================")
    print(" SMART TRAFFIC LIGHT SYSTEM")
    print("================================")

    all_red()
    calibrate_sensors()

    current_group = "NS"
    set_group_green(current_group)

    green_start = time.ticks_ms()
    last_loop = green_start
    priority_checked = False

    while True:

        web_service()

        if current_group == "NS":
            red_group = "EW"
        else:
            red_group = "NS"

        now = time.ticks_ms()
        dt_ms = time.ticks_diff(now, last_loop)
        last_loop = now

        for road in sensors:
            web_service()

            distance = get_distance(road)
            distance_values[road] = (
                round(distance, 2)
                if distance is not None else None
            )

            update_waiting(
                road,
                distance,
                dt_ms,
                red_group
            )

            if distance is not None:
                difference = baseline[road] - distance

                print(
                    road,
                    "| Distance:",
                    round(distance, 1),
                    "cm | Drop:",
                    round(difference, 1),
                    "cm | Vehicle:",
                    vehicle_present[road],
                    "| Wait:",
                    round(waiting[road] / 1000, 1),
                    "sec"
                )

            wait_with_web(SENSOR_GAP_MS / 1000)

        now = time.ticks_ms()

        green_elapsed = (
            time.ticks_diff(now, green_start) // 1000
        )

        total_red_wait = group_waiting_time(red_group)
        total_red_wait_seconds = total_red_wait / 1000

        green_elapsed_display = green_elapsed
        total_wait_display = total_red_wait_seconds

        print("\n-------------------------------")

        print("Current GREEN:", current_group)
        print("Current RED:", red_group)
        print("Green elapsed:", green_elapsed, "seconds")

        print(
            "Total RED waiting:",
            round(total_red_wait_seconds, 1),
            "seconds"
        )

        wait_with_web(0.1)

        if (
            green_elapsed >= PRIORITY_CHECK
            and not priority_checked
        ):
            priority_checked = True

            print("\n35 SECOND PRIORITY CHECK")

            if total_red_wait >= PRIORITY_WAIT_MS:
                print("\nPRIORITY CONDITION SATISFIED!")

                next_group = red_group

                switch_group(current_group, next_group)

                current_group = next_group
                green_start = time.ticks_ms()
                last_loop = green_start
                priority_checked = False

                continue

            else:
                print("\nPriority condition not satisfied.")
                print("No further priority checks this cycle.")

        if green_elapsed >= MAX_GREEN:
            print("\nMAXIMUM GREEN TIME REACHED!")

            next_group = red_group

            switch_group(current_group, next_group)

            current_group = next_group
            green_start = time.ticks_ms()
            last_loop = green_start
            priority_checked = False

            continue


# ==========================================
# 8. START SYSTEM
# ==========================================

try:
    main()

except KeyboardInterrupt:
    all_red()
    print("\nProgram stopped by user.")

except Exception as error:
    all_red()
    print("\nSYSTEM ERROR:", error)
    print("All lights set to RED.")

