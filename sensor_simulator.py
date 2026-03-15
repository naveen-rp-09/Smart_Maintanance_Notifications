# sensor_simulator.py
import requests
import time
import random

URL = "http://127.0.0.1:5000/api/sensor-data"

def generate_sensor_data():
    return {
        "temperature": round(random.uniform(30, 100), 2),
        "vibration": round(random.uniform(0.1, 3.0), 2),
        "humidity": round(random.uniform(30, 70), 2),
        "rpm": random.randint(900, 1900),
        "machine_id": "MCH-001"
    }

while True:
    data = generate_sensor_data()
    try:
        response = requests.post(URL, json=data)
        if response.status_code == 200:
            print(f"✅ Sent: {data} → {response.json()}")
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
    except Exception as e:
        print("❌ Error sending data:", e)

    time.sleep(5)  # Send new data every 5 seconds