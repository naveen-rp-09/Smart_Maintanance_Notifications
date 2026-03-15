# utils/ml_predictor.py
import joblib
import numpy as np
import os

# Load model
model_path = os.path.join(os.path.dirname(__file__), "..", "model.pkl")
model = joblib.load(model_path)

def predict_failure(data):
    vibration = data.get("vibration", 0)
    temperature = data.get("temperature", 0)
    rpm = data.get("rpm", 0)

    try:
        X = np.array([[vibration, temperature, rpm]])
        prediction = model.predict(X)[0]  # 0 or 1
        proba = model.predict_proba(X)[0][1]  # Probability of failure

        if proba > 0.8:
            severity = "High"
        elif proba > 0.5:
            severity = "Medium"
        else:
            severity = "Low"

        return bool(prediction), severity
    except Exception as e:
        print("❌ ML Prediction Error:", e)
        return False, "Low"
