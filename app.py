from flask import Flask, request, jsonify, send_from_directory, redirect, session, render_template
from datetime import datetime, time, timedelta
from utils.ml_predictor import predict_failure
from utils.notifier import send_shutdown_alert, send_restart_alert
from pymongo import MongoClient
from flask_cors import CORS
import logging
import secrets
from dotenv import load_dotenv
load_dotenv()

# Logging setup
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app, supports_credentials=True)
app.secret_key = secrets.token_hex(16)

# Admin credentials
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client['smart_maintenance']
collection = db['machine_data']
event_log = db['event_log']

machine_state = {}

COLLEGE_START = time(9, 0)
COLLEGE_END = time(16, 30)

def is_college_time():
    now = datetime.now().time()
    return COLLEGE_START <= now <= COLLEGE_END

@app.route("/")
def home():
    return send_from_directory('.', 'login.html')

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect("/")
    return render_template("dashboard.html")

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if data["username"] == ADMIN_USER and data["password"] == ADMIN_PASS:
        session["logged_in"] = True
        return jsonify({"success": True})
    return jsonify({"success": False})

@app.route("/logout", methods=["POST"])
def logout():
    data = request.get_json()
    if data.get("password") == ADMIN_PASS:
        session.clear()
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Invalid password"})

@app.route('/api/all-data')
def get_all_data():
    severity = request.args.get("severity")
    hours = request.args.get("hours", type=int)
    query = {}
    if severity:
        query["severity"] = severity
    if hours:
        time_limit = datetime.utcnow() - timedelta(hours=hours)
        query["timestamp"] = {"$gte": time_limit}
    
    data = list(collection.find(query).sort("timestamp", -1))
    
    # Convert timestamp for frontend
    for d in data:
        d["_id"] = str(d["_id"])
        if isinstance(d.get("timestamp"), datetime):
            d["timestamp"] = d["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
    
    return jsonify(data)

@app.route("/api/history")
def get_history_by_date():
    date_str = request.args.get("date")
    if not date_str:
        return jsonify([])

    start = datetime.strptime(date_str, "%Y-%m-%d")
    end = start + timedelta(days=1)

    records = list(collection.find({
        "timestamp": {"$gte": start, "$lt": end}
    }))

    for r in records:
        r["_id"] = str(r["_id"])
        r["timestamp"] = r["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(records)

@app.route("/api/event-log", methods=["GET"])
def get_event_log():
    try:
        logs = list(event_log.find({
            "event": {"$in": ["Auto Shutdown", "Manual Shutdown", "Auto Restart"]},
            "severity": "High"
        }).sort("timestamp", -1))

        for log in logs:
            log["_id"] = str(log["_id"])  # ✅ Convert ObjectId
            if isinstance(log.get("timestamp"), datetime):
                log["timestamp"] = log["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        return jsonify(logs)
    except Exception as e:
        logging.exception("🔥 Error in /api/event-log")
        return jsonify({"status": "error", "message": str(e)}), 500



@app.route("/api/sensor-data", methods=["POST"])
def receive_data():
    try:
        data = request.get_json()

        if "timestamp" not in data:
            data["timestamp"] = datetime.now()
        elif isinstance(data["timestamp"], str):
            try:
                data["timestamp"] = datetime.strptime(data["timestamp"], "%Y-%m-%d %H:%M:%S")
            except:
                data["timestamp"] = datetime.now()

        machine_id = data.get("machine_id", "Unknown")

        if machine_id not in machine_state:
            machine_state[machine_id] = {"is_shutdown": False}

        prediction, severity = predict_failure(data)
        data["predicted_failure"] = prediction
        data["severity"] = severity

        collection.insert_one(data)

        # Auto Restart logic
        if machine_state[machine_id]["is_shutdown"] and data.get("temperature", 100) < 40:
            machine_state[machine_id]["is_shutdown"] = False
            send_restart_alert()
            event_log.insert_one({
                "machine_id": machine_id,
                "event": "Auto Restart",
                "severity": "High",
                "timestamp": data["timestamp"]
            })

        # Auto Shutdown logic
        if prediction and severity == "High" and not machine_state[machine_id]["is_shutdown"]:
            machine_state[machine_id]["is_shutdown"] = True
            reason = f"Auto Shutdown - Machine {machine_id}"
            send_shutdown_alert(reason=reason)
            event_log.insert_one({
                "machine_id": machine_id,
                "event": "Auto Shutdown",
                "severity": "High",
                "timestamp": data["timestamp"]
            })

        return jsonify({
            "status": "received",
            "prediction": prediction,
            "severity": severity
        })

    except Exception as e:
        logging.exception("Exception in /api/sensor-data")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/manual-shutdown", methods=["POST"])
def manual_shutdown():
    data = request.get_json()
    machine_id = data.get("machine_id", "").strip()

    # Check for missing password or machine_id
    if not data.get("password") == ADMIN_PASS:
        return jsonify({"status": "failed", "reason": "Invalid password"})
    
    if not machine_id:
        return jsonify({"status": "failed", "reason": "Machine ID is required"})

    # Initialize state if not present
    if machine_id not in machine_state:
        machine_state[machine_id] = {"is_shutdown": False}

    if machine_state[machine_id]["is_shutdown"]:
        return jsonify({"status": "already_shutdown", "reason": f"Machine {machine_id} is already shut down"})

    # Perform manual shutdown
    machine_state[machine_id]["is_shutdown"] = True
    timestamp = datetime.now()
    
    send_shutdown_alert(reason=f"Manual Shutdown - Machine {machine_id}")
    event_log.insert_one({
        "machine_id": machine_id,
        "event": "Manual Shutdown",
        "severity": "High",
        "timestamp": timestamp
    })

    return jsonify({"status": "success", "message": f"Machine {machine_id} has been manually shut down."})

if __name__ == "__main__":
    from waitress import serve
    print("✅ Starting server at http://127.0.0.1:5000")
    serve(app, host="127.0.0.1", port=5000)
