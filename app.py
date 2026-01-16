from flask import Flask, request, jsonify, render_template
import csv
import os
import time

recording = False

app = Flask(__name__)

# ================= CONFIG =================
SHOT_FILES = {
    "pull": "pull.csv",
    "defense": "defense.csv",
    "coverdrive": "coverdrive.csv"
}

current_shot = None
current_swing_id = None

# ================= CSV INIT =================
def init_csv(file_name):
    if not os.path.exists(file_name):
        with open(file_name, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "swing_id", "timestamp",
                "ax", "ay", "az", "gx", "gy", "gz"
            ])

def get_next_swing_id(file_name):
    if not os.path.exists(file_name):
        return 1

    last_id = 0
    with open(file_name, "r", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row:
                try:
                    last_id = max(last_id, int(row[0]))
                except:
                    pass
    return last_id + 1

# ================= ROUTES =================
@app.route("/")
def home():
    return jsonify({"status": "backend running"})

@app.route("/select_shot", methods=["POST"])
def select_shot():
    global current_shot

    shot = request.json.get("shot")

    if shot not in SHOT_FILES:
        return jsonify({"error": "invalid shot"}), 400

    current_shot = shot
    init_csv(SHOT_FILES[shot])

    return jsonify({
        "status": "shot selected",
        "shot": current_shot
    })

@app.route("/start_swing", methods=["POST"])
def start_swing():
    global current_swing_id, recording

    if not current_shot:
        return jsonify({"error": "select shot first"}), 400

    file_name = SHOT_FILES[current_shot]
    current_swing_id = get_next_swing_id(file_name)
    recording = True

    return jsonify({
        "status": "swing started",
        "shot": current_shot,
        "swing_id": current_swing_id
    })


@app.route("/stop_swing", methods=["POST"])
def stop_swing():
    global recording, current_swing_id
    recording = False
    current_swing_id = None
    return jsonify({"status": "swing stopped"})

@app.route("/ui")
def ui():
    return render_template("test.html")
@app.route("/data", methods=["POST"])
def receive_data():
    data = request.json
    print("Received IMU data:", data)
    return {"status": "data received"}
@app.route("/imu_data", methods=["POST"])
def imu_data():
    global recording, current_swing_id

    if not recording or not current_swing_id or not current_shot:
        return {"status": "ignored"}

    data = request.json.get("data")

    try:
        ax, ay, az, gx, gy, gz = map(float, data.split(","))
    except:
        return {"status": "bad data"}

    timestamp = time.time()
    file_name = SHOT_FILES[current_shot]

    with open(file_name, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            current_swing_id,
            timestamp,
            ax, ay, az,
            gx, gy, gz
        ])

    return {"status": "saved"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

