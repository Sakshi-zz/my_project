import json
import logging
import math
import os
import re
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Iterator
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DISTRICTS_PATH = ROOT / "models" / "district_map_data.json"
DATA_DISTRICTS_PATH = ROOT / "data" / "district_map_data.json"
DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent / "guardians.db"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TEXTBEE_URL = "https://api.textbee.dev/api/v1/gateway/devices"
PHONE_PATTERN = re.compile(r"^\+[1-9][0-9]{7,14}$")
DISTRESS_THRESHOLD = 0.60
LOGGER = logging.getLogger("raksha.backend")

load_dotenv(Path(__file__).resolve().parent / ".env")


class AlertRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    audio_confidence: float = Field(ge=0, le=1)
    event_type: str = Field(min_length=1, max_length=80)
    demo_mode: bool = False
    demo_sms: bool = False

    @field_validator("event_type")
    @classmethod
    def normalize_event_type(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Event type cannot be blank.")
        return value


class GuardianRequest(BaseModel):
    phone: str = Field(pattern=r"^\+[1-9][0-9]{7,14}$")


def database_path() -> Path:
    return Path(os.getenv("GUARDIANS_DB_PATH", str(DEFAULT_DATABASE_PATH)))


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with database() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS guardians (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


@lru_cache(maxsize=4)
def load_district_collection(path: str) -> dict:
    with Path(path).open("r", encoding="utf-8") as file:
        collection = json.load(file)
    if collection.get("type") != "FeatureCollection" or not isinstance(collection.get("features"), list):
        raise ValueError("District data must be a GeoJSON FeatureCollection.")
    return collection


def resolve_district_path(configured_path: str | None = None) -> Path:
    configured_path = configured_path or os.getenv("DISTRICT_DATA_PATH")
    if configured_path:
        return Path(configured_path)
    if DATA_DISTRICTS_PATH.is_file():
        return DATA_DISTRICTS_PATH
    return DEFAULT_DISTRICTS_PATH


def district_collection() -> dict:
    return load_district_collection(str(resolve_district_path()))


def haversine_km(latitude: float, longitude: float, other_latitude: float, other_longitude: float) -> float:
    earth_radius_km = 6371.0088
    latitude_delta = math.radians(other_latitude - latitude)
    longitude_delta = math.radians(other_longitude - longitude)
    value = (
        math.sin(latitude_delta / 2) ** 2
        + math.cos(math.radians(latitude))
        * math.cos(math.radians(other_latitude))
        * math.sin(longitude_delta / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(min(1.0, value)))


def find_nearest_district(latitude: float, longitude: float, features: list[dict]) -> tuple[dict, float]:
    nearest = None
    nearest_distance = math.inf
    for feature in features:
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates")
        if geometry.get("type") != "Point" or not isinstance(coordinates, list) or len(coordinates) < 2:
            continue
        try:
            district_longitude, district_latitude = float(coordinates[0]), float(coordinates[1])
        except (TypeError, ValueError):
            continue
        if not math.isfinite(district_latitude) or not math.isfinite(district_longitude):
            continue
        distance = haversine_km(latitude, longitude, district_latitude, district_longitude)
        if distance < nearest_distance:
            nearest, nearest_distance = feature, distance
    if nearest is None:
        raise ValueError("District data contains no valid point coordinates.")
    return nearest, nearest_distance


def bounded_score(value: object, default: float = 0.0) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(score):
        return default
    return min(100.0, max(0.0, score))


def severity_score(properties: dict) -> float:
    severity = properties.get("historical_severity")
    try:
        value = float(severity)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(value):
        return 0.0
    return bounded_score(value * 100 if 0 <= value <= 1 else value)


def risk_level(score: float) -> str:
    if score >= 80:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 35:
        return "MEDIUM"
    return "LOW"


def base_risk(properties: dict) -> float:
    risk_value = properties.get("base_risk", properties.get("predicted_risk_2022"))
    if risk_value is None:
        return severity_score(properties)
    return bounded_score(risk_value)


def calculate_live_risk(base_score: float, audio_confidence: float) -> float:
    return round(min(100.0, base_score + audio_confidence * 30), 2)


def fallback_message(alert: dict) -> str:
    district = alert.get("district") or "the reported area"
    return (
        f"SOS: {alert['event_type']} detected near {district} "
        f"(risk {alert['live_risk']}/100). Please check on the person and contact local emergency services if needed."
    )


def generate_message(alert: dict) -> tuple[str, str, str | None]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return fallback_message(alert), "not_configured", "GROQ_API_KEY is not configured."

    prompt = (
        "Write exactly one concise factual SOS sentence for a guardian. "
        "Do not invent details or claim anyone is injured. Include the event, district, and risk score. "
        f"Event: {alert['event_type']}. District: {alert.get('district') or 'unknown'}. "
        f"Risk: {alert['live_risk']}/100 ({alert['level']}). "
        f"Area severity: {alert['area_severity']}."
    )
    try:
        response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": os.getenv("GROQ_MODEL", "llama3-8b-8192"),
                "messages": [
                    {"role": "system", "content": "You write brief, accurate emergency notifications."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 100,
            },
            timeout=(5, 20),
        )
        if not response.ok:
            raise RuntimeError(f"Groq returned HTTP {response.status_code}.")
        message = response.json()["choices"][0]["message"]["content"].strip()
        if not message:
            raise RuntimeError("Groq returned an empty message.")
        return message, "generated", None
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, RuntimeError) as error:
        LOGGER.warning("Groq message generation failed: %s", error)
        return fallback_message(alert), "failed", str(error)


def send_textbee(message: str, recipients: list[str]) -> tuple[str, bool, str | None]:
    if not recipients:
        return "not_sent", False, "No guardian contacts are configured."
    api_key = os.getenv("TEXTBEE_API_KEY")
    device_id = os.getenv("TEXTBEE_DEVICE_ID")
    if not api_key or not device_id:
        return "not_configured", False, "TEXTBEE_API_KEY or TEXTBEE_DEVICE_ID is not configured."

    url = f"{TEXTBEE_URL}/{quote(device_id, safe='')}/send-sms"
    try:
        response = requests.post(
            url,
            headers={"x-api-key": api_key, "Content-Type": "application/json"},
            json={"recipients": recipients, "message": message},
            timeout=(5, 20),
        )
        if not response.ok:
            raise RuntimeError(f"TextBee returned HTTP {response.status_code}.")
        return "accepted", True, None
    except (requests.RequestException, RuntimeError) as error:
        LOGGER.warning("TextBee request failed: %s", error)
        return "failed", False, str(error)


def dispatch_alert(alert: dict, demo_mode: bool, demo_sms: bool = False) -> dict:
    if demo_mode:
        message = (
            f"RAKSHA-AI TEST: Simulated {alert['event_type']} alert for {alert['district']}. "
            "This is a test; no emergency was detected."
        )
        test_number = os.getenv("DEMO_SMS_TEST_NUMBER")
        if demo_sms and test_number and PHONE_PATTERN.fullmatch(test_number):
            sms_status, sms_sent, sms_error = send_textbee(message, [test_number])
        elif demo_sms:
            sms_status, sms_sent = "not_configured", False
            sms_error = "Set DEMO_SMS_TEST_NUMBER to a valid E.164 test number."
        else:
            sms_status, sms_sent = "skipped_demo", False
            sms_error = "Demo SMS was not selected."
        return {
            "message": message,
            "llm_status": "skipped_demo",
            "llm_error": None,
            "sms_status": sms_status,
            "sms_sent": sms_sent,
            "sms_error": sms_error,
            "recipient_count": int(sms_sent),
            "demo_sms": demo_sms,
        }

    message, llm_status, llm_error = generate_message(alert)
    with database() as connection:
        guardians = connection.execute("SELECT phone FROM guardians ORDER BY id").fetchall()
    recipients = [row["phone"] for row in guardians]
    sms_status, sms_sent, sms_error = send_textbee(message, recipients)
    return {
        "message": message,
        "llm_status": llm_status,
        "llm_error": llm_error,
        "sms_status": sms_status,
        "sms_sent": sms_sent,
        "sms_error": sms_error,
        "recipient_count": len(recipients),
    }


def insert_alert(alert: dict) -> int:
    created_at = alert["timestamp"]
    with database() as connection:
        cursor = connection.execute(
            "INSERT INTO alerts (payload, created_at) VALUES (?, ?)",
            (json.dumps(alert, ensure_ascii=False), created_at),
        )
        return int(cursor.lastrowid)


def update_alert(alert_id: int, alert: dict) -> None:
    with database() as connection:
        connection.execute(
            "UPDATE alerts SET payload = ? WHERE id = ?",
            (json.dumps(alert, ensure_ascii=False), alert_id),
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    district_collection()
    yield


app = FastAPI(title="RAKSHA-AI Safety Backend", version="1.0.0", lifespan=lifespan)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8501,http://127.0.0.1:8501,null",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["http://localhost:8501", "http://127.0.0.1:8501", "null"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/districts")
def get_districts() -> dict:
    try:
        return district_collection()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        LOGGER.exception("District data could not be loaded.")
        raise HTTPException(status_code=500, detail="District data is unavailable.") from error


@app.get("/api/guardians")
def get_guardians() -> list[dict]:
    with database() as connection:
        rows = connection.execute(
            "SELECT id, phone, created_at FROM guardians ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/guardians", status_code=status.HTTP_201_CREATED)
def add_guardian(guardian: GuardianRequest) -> dict:
    if not PHONE_PATTERN.fullmatch(guardian.phone):
        raise HTTPException(status_code=422, detail="Phone must be in international E.164 format.")
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with database() as connection:
            cursor = connection.execute(
                "INSERT INTO guardians (phone, created_at) VALUES (?, ?)",
                (guardian.phone, created_at),
            )
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=409, detail="This guardian number already exists.") from error
    return {"id": cursor.lastrowid, "phone": guardian.phone, "created_at": created_at}


@app.delete("/api/guardians/{guardian_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_guardian(guardian_id: int) -> None:
    with database() as connection:
        cursor = connection.execute("DELETE FROM guardians WHERE id = ?", (guardian_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Guardian not found.")


@app.post("/api/alert", status_code=status.HTTP_201_CREATED)
def create_alert(request: AlertRequest) -> dict:
    if request.demo_sms and not request.demo_mode:
        raise HTTPException(status_code=422, detail="Demo SMS is only available in demo mode.")
    if not request.demo_mode and request.audio_confidence < DISTRESS_THRESHOLD:
        raise HTTPException(
            status_code=422,
            detail=f"Live alerts require audio_confidence >= {DISTRESS_THRESHOLD:.2f}.",
        )
    try:
        feature, distance = find_nearest_district(
            request.latitude,
            request.longitude,
            district_collection()["features"],
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        LOGGER.exception("Could not match alert location to district data.")
        raise HTTPException(status_code=500, detail="District data is unavailable.") from error

    properties = feature.get("properties") or {}
    score = base_risk(properties)
    live_risk = calculate_live_risk(score, request.audio_confidence)
    area_severity = severity_score(properties)
    alert = {
        "latitude": request.latitude,
        "longitude": request.longitude,
        "audio_confidence": request.audio_confidence,
        "event_type": request.event_type.strip(),
        "district": properties.get("district") or properties.get("district_name") or "Unknown",
        "state": properties.get("state") or properties.get("state_name"),
        "distance_km": round(distance, 2),
        "base_risk": round(score, 2),
        "historical_severity": properties.get("historical_severity"),
        "area_severity": round(area_severity, 2),
        "live_risk": live_risk,
        "level": risk_level(live_risk),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "demo_mode": request.demo_mode,
        "demo_sms": request.demo_sms,
    }

    alert_id = insert_alert(alert)
    alert["id"] = alert_id
    alert.update(dispatch_alert(alert, request.demo_mode, request.demo_sms))
    update_alert(alert_id, alert)
    return alert


@app.get("/api/live_alerts")
def get_live_alerts(limit: int = Query(default=100, ge=1, le=500)) -> list[dict]:
    with database() as connection:
        rows = connection.execute(
            "SELECT payload FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [json.loads(row["payload"]) for row in reversed(rows)]
