# RAKSHA-AI

## Run the application

Install the FastAPI dependencies and start the backend from the repository root:

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app:app --reload --reload-dir backend
```

In another terminal, install Streamlit if needed and start the dashboard:

```powershell
python -m pip install streamlit
$env:BACKEND_URL = "http://localhost:8000"
streamlit run frontend/app.py
```

The backend loads `backend/.env` automatically. Create that file to configure
provider credentials without placing them in source code:

```text
GROQ_API_KEY=your-groq-api-key
TEXTBEE_API_KEY=your-textbee-api-key
TEXTBEE_DEVICE_ID=your-textbee-device-id
DEMO_SMS_TEST_NUMBER=+919876543210
```

Copy [backend/.env.example](backend/.env.example) to `backend/.env` and replace
the placeholders. Demo SMS goes only to `DEMO_SMS_TEST_NUMBER`, only when the
demo SMS checkbox is selected, and never to saved guardian contacts. Normal
live detections send to saved guardians. `.env` files are ignored by Git. The backend uses
`data/district_map_data.json` when present, otherwise the checked-in
`models/district_map_data.json`; set `DISTRICT_DATA_PATH` to override it.
Guardian contacts and alerts are stored in `backend/guardians.db`. Set
`GUARDIANS_DB_PATH` to change the database location.

To enable external dispatch, configure these variables in the backend process:

```text
GROQ_API_KEY
GROQ_MODEL                 # Optional; defaults to llama3-8b-8192
TEXTBEE_API_KEY
TEXTBEE_DEVICE_ID
CORS_ORIGINS               # Optional; comma-separated, defaults to localhost:8501 and sandboxed iframe origin
```

Do not put provider credentials in source code, the Streamlit frontend, or
version control. `CORS_ORIGINS` can include `*` for an iframe origin that
cannot be listed; credentials are disabled. The backend binds to localhost by
default when started with the command above;
before exposing it to a network, add authentication and configure appropriate
origins. CORS is not authentication.

The dashboard expects these backend routes:

| Method | Route | Expected data |
| --- | --- | --- |
| `GET` | `/api/districts` | GeoJSON FeatureCollection; district risk can be in `predicted_risk_2022` or `base_risk` |
| `POST` | `/api/alert` | Accepts location/audio fields; optional `demo_mode: true` records a test alert without LLM/SMS dispatch |
| `GET` | `/api/live_alerts` | An alert list, or an object containing an `alerts` list |
| `GET` | `/api/guardians` | A guardian list, or an object containing a `guardians` list; each guardian needs `id` and `phone` |
| `POST` | `/api/guardians` | Accepts `{ "phone": "+919876543210" }` |
| `DELETE` | `/api/guardians/{id}` | Deletes the identified guardian |

`/api/alert` matches the location to the nearest district and calculates
`min(100, base_risk + audio_confidence * 30)`. The district's
`predicted_risk_2022` is used as its base risk, with normalized
`historical_severity` as a fallback. Alerts are stored in SQLite. The backend
uses Groq to generate the guardian message and TextBee to send it to the saved
numbers. If Groq is unavailable, it uses an explicitly reported template
message and still attempts SMS; provider failures are returned in `llm_status`,
`llm_error`, `sms_status`, and `sms_error`. A successful TextBee API response
means the request was accepted, not that handset delivery was confirmed.

The dashboard uses public OpenStreetMap tiles, which do not require a map API
key, and loads Leaflet plus the TensorFlow.js YAMNet model/class labels from
public CDNs, so the browser needs internet access. District records are map
points (not district boundary polygons): select one by clicking its marker or
using the district list, which selects that district's mapped center. Choose
**Select on map** and click elsewhere to choose an exact coordinate. GPS and
microphone access require user permission and a secure browser context (HTTPS
or localhost).

The **Simulate scream alert (dry run)** button records a simulated alert at the
current location to test risk calculation and map updates. It does not play
audio, run YAMNet, call Groq, or send SMS. Use **Start monitoring** to test
real microphone classification.

Audio monitoring starts only after the user presses **Start monitoring** and
grants microphone permission. YAMNet runs in the browser; audio is not
uploaded. Distress classes over 60% confidence are sent to `/api/alert` with
the current location. Add or remove guardians in the dashboard; numbers must
use international E.164 format (for example `+919876543210`). The dashboard
reports service errors and does not simulate detections.