from fastapi import FastAPI
from pydantic import BaseModel
import pandas as pd
import joblib
import json
from datetime import datetime
from typing import List
import uvicorn

app = FastAPI(title="Women Safety Live Alert API")

# ── Load trained model & scaler ──────────────────────────────────────
model = joblib.load('./models/xgboost_risk_model.joblib')
scaler = joblib.load('./data/cleaned_data/severity_scaler.joblib')

# Load district data for matching GPS to district
with open('/workspaces/my_project/data/district_map_data.json', 'r') as f:
    geo_data = json.load(f)

# In-memory store for live alerts
live_alerts = []

# ── Request Schemas ──────────────────────────────────────────────────
class AudioAlert(BaseModel):
    latitude: float
    longitude: float
    audio_confidence: float  # 0.0 to 1.0
    event_type: str = "scream"

# ── Helper: Find nearest district ────────────────────────────────────
def find_nearest_district(lat: float, lon: float):
    min_dist = float('inf')
    nearest = None
    for feature in geo_data['features']:
        coords = feature['geometry']['coordinates']
        d = (coords[1] - lat)**2 + (coords[0] - lon)**2
        if d < min_dist:
            min_dist = d
            nearest = feature['properties']
    return nearest

# ── POST Endpoint: Receive Audio Alert ───────────────────────────────
@app.post("/api/alert")
async def receive_alert(alert: AudioAlert):
    district_info = find_nearest_district(alert.latitude, alert.longitude)
    
    if not district_info:
        return {"status": "error", "message": "No district found"}

    # LIVE RISK CALCULATION
    # Base risk (from XGBoost historical prediction) + Audio contribution
    base_risk = district_info['predicted_risk_2022']
    
    # If audio confidence is 0.9, add 90% of a 30-point boost
    audio_boost = alert.audio_confidence * 30
    live_risk = min(100, base_risk + audio_boost)  # Cap at 100

    alert_record = {
        "id": len(live_alerts) + 1,
        "timestamp": datetime.now().isoformat(),
        "district": district_info['district'],
        "state": district_info['state'],
        "lat": alert.latitude,
        "lon": alert.longitude,
        "base_risk": round(base_risk, 1),
        "live_risk": round(live_risk, 1),
        "audio_confidence": round(alert.audio_confidence, 2),
        "event_type": alert.event_type,
        "status": "CRITICAL" if live_risk > 80 else "HIGH"
    }
    
    live_alerts.append(alert_record)
    print(f"🚨 ALERT RECEIVED: {alert.event_type} in {district_info['district']} | Live Risk: {live_risk}")
    
    return {"status": "success", "alert": alert_record}

# ── GET Endpoint: Fetch all live alerts for the map ──────────────────
@app.get("/api/alerts")
async def get_alerts():
    return {"alerts": live_alerts[-20:]}  # Return last 20 alerts

# ── GET Endpoint: Clear alerts (for demo reset) ──────────────────────
@app.get("/api/clear")
async def clear_alerts():
    global live_alerts
    live_alerts = []
    return {"status": "cleared"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)