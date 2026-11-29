import json
import os

import streamlit as st


BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="RAKSHA-AI", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    """
    <style>
      .stApp { background: #07111f; color: #e5e7eb; }
      header, footer { visibility: hidden; }
      .block-container { max-width: 1800px; padding: 1rem 1.25rem; }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div style="display:flex;align-items:center;gap:14px;padding:8px 4px 18px">
      <span style="font-size:30px">🛡️</span>
      <div>
        <div style="font-size:22px;font-weight:700;color:white">RAKSHA-AI</div>
        <div style="color:#94a3b8">Live Threat &amp; Safety Command Center</div>
      </div>
      <div style="margin-left:auto;color:#94a3b8">Backend: configured from BACKEND_URL</div>
    </div>
    """,
    unsafe_allow_html=True,
)

APP_HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <style>
    :root { color-scheme: dark; font-family: Inter, system-ui, sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; background: #07111f; color: #e5e7eb; }
    button, input { font: inherit; }
    button { color: #e5e7eb; background: #172338; border: 1px solid #34445c; border-radius: 7px; padding: 9px 12px; cursor: pointer; }
    button:hover { background: #22334d; }
    button:disabled { opacity: .6; cursor: wait; }
    input { color: #e5e7eb; background: #091525; border: 1px solid #34445c; border-radius: 7px; padding: 10px; min-width: 0; }
    select { color: #e5e7eb; background: #091525; border: 1px solid #34445c; border-radius: 7px; padding: 9px; max-width: 100%; }
    .dashboard-grid { display: grid; grid-template-columns: minmax(220px, .85fr) minmax(0, 2fr) minmax(260px, .95fr); align-items: start; gap: 12px; }
    .column { min-width: 0; }
    .event-panel { grid-column: 1 / -1; }
    .panel { background: #0d192a; border: 1px solid #1d2b40; border-radius: 10px; padding: 16px; margin-bottom: 14px; }
    .panel h2 { font-size: 15px; margin: 0 0 13px; color: #f8fafc; }
    .map-panel { padding: 10px; }
    .map-wrap { position: relative; }
    #map { width: 100%; height: 520px; border-radius: 7px; background: #102033; }
    .map-legend { position: absolute; z-index: 600; left: 12px; bottom: 12px; padding: 9px 11px; border: 1px solid #334155; border-radius: 7px; background: rgba(7,17,31,.94); color: #e2e8f0; font-size: 11px; }
    .legend-row { display: flex; align-items: center; gap: 7px; margin: 3px 0; }
    .legend-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; }
    .legend-critical { background: #ef4444; } .legend-high { background: #f59e0b; } .legend-medium { background: #eab308; } .legend-low { background: #22c55e; }
    .toolbar, .row, .location-controls { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
    .toolbar { justify-content: space-between; padding: 4px 3px 11px; }
    .muted, .hint { color: #93a4ba; font-size: 12px; }
    .status { font-size: 13px; color: #cbd5e1; }
    .status.error { color: #fca5a5; }
    .status.good { color: #86efac; }
    .status.warn { color: #fcd34d; }
    .pill { font-size: 11px; border-radius: 20px; padding: 4px 8px; background: #172338; color: #cbd5e1; }
    .pill.good { color: #86efac; background: #123026; }
    .pill.error { color: #fca5a5; background: #3a1c24; }
    .pill.warn { color: #fcd34d; background: #3b2b16; }
    .primary { background: #14532d; border-color: #166534; }
    .demo-button { margin-top: 8px; border-color: #7c5a22; color: #fde68a; }
    .checkbox { display: flex; align-items: flex-start; gap: 7px; margin-top: 9px; color: #fde68a; font-size: 12px; }
    .checkbox input { min-width: auto; margin: 2px 0 0; }
    .danger { color: #fca5a5; border-color: #71343b; padding: 5px 8px; }
    .location-controls { justify-content: space-between; padding: 10px 3px 2px; }
    .radio { display: inline-flex; gap: 6px; align-items: center; }
    .audio-meter { height: 5px; background: #1e293b; border-radius: 5px; overflow: hidden; margin: 10px 0; }
    .audio-meter > span { display: block; height: 100%; width: 0; background: #a78bfa; transition: width .15s; }
    .contacts { display: flex; flex-direction: column; gap: 8px; }
    .contact { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 8px; background: #101f32; border-radius: 6px; overflow-wrap: anywhere; }
    .add-contact { display: flex; gap: 7px; margin-top: 9px; }
    .add-contact input { flex: 1; }
    .alert { border: 1px solid #5b3039; background: #241a27; border-radius: 8px; padding: 12px; margin: 8px 0; }
    .risk { font-size: 28px; font-weight: 700; color: #fb7185; }
    .risk-line { display:flex; justify-content:space-between; gap:8px; border-bottom:1px solid #1d2b40; padding:8px 0; font-size:12px; }
    .risk-line strong { color:#eab308; }
    .risk-total { display:flex; justify-content:space-between; align-items:center; gap:8px; padding-top:10px; }
    .message { border-left: 3px solid #60a5fa; background: #091525; padding: 11px; border-radius: 4px; color: #dbeafe; overflow-wrap: anywhere; }
    .event { border-top: 1px solid #1d2b40; padding: 8px 1px; color: #cbd5e1; font-size: 12px; }
    #api-error { display: none; padding: 10px 12px; margin-bottom: 12px; border: 1px solid #71343b; border-radius: 7px; color: #fecaca; background: #271a22; font-size: 12px; }
    .leaflet-popup-content-wrapper, .leaflet-popup-tip { background: #0d192a; color: #e5e7eb; }
    .leaflet-tile { filter: brightness(.62) invert(1) hue-rotate(180deg) saturate(.8); }
    .alert-map-icon, .user-map-icon { background: transparent; border: 0; }
    .map-pulse { display: block; width: 18px; height: 18px; border: 3px solid #fecaca; border-radius: 50%; background: #ef4444; animation: map-pulse 1.5s infinite; }
    .user-pulse { display: block; width: 16px; height: 16px; border: 3px solid #dbeafe; border-radius: 50%; background: #3b82f6; box-shadow: 0 0 0 5px rgba(59,130,246,.25); }
    @keyframes map-pulse { 0% { box-shadow: 0 0 0 0 rgba(239,68,68,.65); } 70% { box-shadow: 0 0 0 22px rgba(239,68,68,0); } 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0); } }
    @media (max-width: 1050px) { .dashboard-grid { grid-template-columns: minmax(190px,.8fr) minmax(0,1.8fr); } .right-column { grid-column:1/-1; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; } }
    @media (max-width: 700px) { .dashboard-grid { grid-template-columns:1fr; } .right-column { grid-column:auto; display:block; } #map { height:55vh; min-height:360px; } }
  </style>
</head>
<body>
  <div id="api-error" role="status"></div>
  <div class="dashboard-grid">
    <aside class="column left-column">
      <section class="panel">
        <div class="row" style="justify-content:space-between">
          <h2>🎙️ Live audio monitoring</h2>
          <span id="audio-pill" class="pill">Stopped</span>
        </div>
        <p id="audio-status" class="status">Audio is off. Start monitoring to grant microphone access and run YAMNet in this browser.</p>
        <div class="audio-meter"><span id="audio-meter"></span></div>
        <div id="detection-status" class="muted">No sound detected</div>
        <label for="audio-device-select" class="hint">Microphone input</label>
        <select id="audio-device-select" style="width:100%;margin:5px 0 8px">
          <option value="">Default microphone</option>
        </select>
        <button id="monitor-button" class="primary" type="button">Start monitoring</button>
        <button id="demo-alert-button" class="demo-button" type="button">Simulate scream alert (dry run)</button>
        <label class="checkbox"><input id="demo-sms-opt-in" type="checkbox"> Send a real test SMS to the configured test number</label>
        <p class="hint">Demo does not analyze audio or text saved guardians. Test SMS requires the checkbox and DEMO_SMS_TEST_NUMBER.</p>
        <p class="hint">Live audio is analyzed on-device. A confident detection automatically submits an alert.</p>
      </section>
      <section class="panel">
        <h2>📊 Risk factors</h2>
        <div class="risk-line"><span>District base risk</span><strong id="base-risk">— / 100</strong></div>
        <div class="risk-line"><span>Audio contribution</span><strong id="audio-contribution">—</strong></div>
        <div class="risk-total"><span>Live risk</span><span><strong id="live-risk" class="risk">—</strong> <span id="risk-level" class="pill">WAITING</span></span></div>
        <p id="risk-explanation" class="hint">Risk = district base risk + (audio confidence × 30), capped at 100.</p>
      </section>
      <section class="panel">
        <h2>👥 Guardian contacts</h2>
        <div id="guardian-list" class="contacts"><span class="muted">Loading contacts…</span></div>
        <form id="guardian-form" class="add-contact">
          <input id="guardian-phone" type="tel" autocomplete="tel" placeholder="+919876543210" aria-label="Guardian phone number" required>
          <button type="submit">Add</button>
        </form>
        <p class="hint">Use international format, for example +919876543210.</p>
      </section>
    </aside>

    <main class="column center-column">
      <section class="panel map-panel">
        <div class="toolbar">
          <div class="row">
            <strong>Live Safety Map</strong>
            <span id="map-status" class="pill">Loading districts…</span>
            <span id="backend-status" class="pill">Checking backend…</span>
          </div>
          <div class="location-controls">
            <label class="radio"><input type="radio" name="location-mode" value="gps" checked> GPS</label>
            <label class="radio"><input type="radio" name="location-mode" value="manual"> Select on map</label>
          </div>
        </div>
        <div class="map-wrap">
          <div id="map" aria-label="Live location and safety map"></div>
          <div class="map-legend" aria-label="District historical severity legend">
            <strong>District severity</strong>
            <div class="legend-row"><span class="legend-dot legend-critical"></span>Very high</div>
            <div class="legend-row"><span class="legend-dot legend-high"></span>High</div>
            <div class="legend-row"><span class="legend-dot legend-medium"></span>Medium</div>
            <div class="legend-row"><span class="legend-dot legend-low"></span>Low</div>
          </div>
        </div>
        <div class="location-controls">
          <label for="district-select" class="hint">Choose a district:</label>
          <select id="district-select" disabled>
            <option value="">District list loading…</option>
          </select>
        </div>
        <div class="location-controls">
          <span id="location-status" class="status">Waiting for location permission…</span>
          <span id="basemap-status" class="hint">Map tiles load from OpenStreetMap (no API key required).</span>
        </div>
        <p class="hint" style="margin:8px 3px 2px">Click a district marker to select that district’s mapped center, or choose “Select on map” and click anywhere to choose an exact point.</p>
      </section>
    </main>
    <aside class="column right-column">
      <section class="panel">
        <div class="row" style="justify-content:space-between">
          <h2>🚨 Active alerts</h2>
          <span id="alert-count" class="muted">0 alerts</span>
        </div>
        <div id="latest-alert" class="muted">Waiting for alerts…</div>
      </section>
      <section class="panel">
        <h2>🤖 LLM dispatch</h2>
        <div id="dispatch-message" class="message">No dispatch yet.</div>
        <p id="llm-status" class="status">LLM status: waiting for an alert</p>
        <p id="sms-status" class="status">SMS status: waiting for an alert</p>
      </section>
    </aside>
  </div>
  <section class="panel event-panel">
    <h2>📋 Live event log</h2>
    <div id="event-log" class="muted">Waiting for backend events…</div>
  </section>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    window.BACKEND_URL = __BACKEND_URL__;
    const BACKEND_URL = window.BACKEND_URL;
    const DISTRESS_THRESHOLD = 0.60;
    const ALERT_COOLDOWN_MS = 15000;
    const DISTRESS_LABEL_PATTERN = /\b(scream(ing)?|screech(ing)?|shout(ing)?|yell(ing)?|cry(ing)?|sobbing|whimper(ing)?|wail(ing)?|moan(ing)?)\b/i;
    let locationMode = "gps";
    let gpsPosition = null;
    let selectedPosition = null;
    let selectedDistrictName = "";
    let districtFeatures = [];
    let userMarker = null;
    let alertMarkers = [];
    let districtLayer = null;
    let alerts = [];
    let watchId = null;
    let audioContext = null;
    let audioStream = null;
    let audioSource = null;
    let audioProcessor = null;
    let yamnet = null;
    let distressClasses = [];
    let yamnetClassCount = 0;
    let audioSamples = new Float32Array(0);
    let resamplerCarry = new Float32Array(0);
    let resamplerPhase = 0;
    let inferenceRunning = false;
    let lastAlertAt = 0;
    let audioDeviceRefreshPending = false;
    let map;

    const byId = (id) => document.getElementById(id);
    const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[char]);
    const setStatus = (id, text, kind) => {
      const element = byId(id);
      element.textContent = text;
      element.className = "status" + (kind ? " " + kind : "");
    };
    const apiRequest = async (path, options = {}) => {
      const response = await fetch(BACKEND_URL + path, {
        ...options,
        headers: { "Content-Type": "application/json", ...(options.headers || {}) }
      });
      if (!response.ok) {
        const detail = (await response.text()).slice(0, 240);
        throw new Error(path + " returned " + response.status + (detail ? ": " + detail : ""));
      }
      if (response.status === 204) return null;
      return response.json();
    };
    const showApiError = (message) => {
      const element = byId("api-error");
      element.textContent = message;
      element.style.display = "block";
    };
    const clearApiError = () => { byId("api-error").style.display = "none"; };
    async function refreshBackendStatus() {
      const indicator = byId("backend-status");
      try {
        const health = await apiRequest("/healthz");
        if (health.status !== "ok") throw new Error("Health check returned an unexpected response.");
        indicator.textContent = "Backend online";
        indicator.className = "pill good";
      } catch (error) {
        indicator.textContent = "Backend unavailable";
        indicator.className = "pill error";
        showApiError("Cannot reach " + BACKEND_URL + ": " + error.message +
          ". Start FastAPI and ensure BACKEND_URL and CORS_ORIGINS match this dashboard.");
      }
    }

    map = L.map("map", { zoomControl: true }).setView([22.9, 79.0], 5);
    const baseMapTiles = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap contributors</a>",
      maxZoom: 19
    }).addTo(map);
    baseMapTiles.on("tileerror", () => {
      byId("basemap-status").textContent =
        "OpenStreetMap tiles could not load; district markers are still available below.";
      byId("basemap-status").className = "status warn";
    });
    baseMapTiles.on("load", () => {
      byId("basemap-status").textContent = "OpenStreetMap tiles loaded (no API key required).";
      byId("basemap-status").className = "hint";
    });

    function currentPosition() {
      return locationMode === "gps" ? gpsPosition : selectedPosition;
    }
    function updateUserMarker(position, center = false) {
      if (!position || !map) return;
      const latlng = [position.latitude, position.longitude];
      if (!userMarker) {
        userMarker = L.marker(latlng, {
          icon: L.divIcon({
            className: "user-map-icon",
            html: '<span class="user-pulse"></span>',
            iconSize: [20, 20],
            iconAnchor: [10, 10]
          }),
          title: "Current user location"
        }).addTo(map).bindPopup("Current user location");
      } else {
        userMarker.setLatLng(latlng);
      }
      if (center) map.setView(latlng, Math.max(map.getZoom(), 14));
      setStatus("location-status",
        (locationMode === "gps" ? "GPS" :
          (selectedDistrictName ? "Selected district: " + selectedDistrictName + " · " : "Selected point · ")) +
        position.latitude.toFixed(5) + ", " + position.longitude.toFixed(5), "good");
    }
    function startGps() {
      if (!navigator.geolocation) {
        setStatus("location-status", "Geolocation is not supported by this browser.", "error");
        return;
      }
      if (watchId !== null) navigator.geolocation.clearWatch(watchId);
      setStatus("location-status", "Requesting GPS location permission…", "warn");
      watchId = navigator.geolocation.watchPosition((position) => {
        gpsPosition = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude
        };
        if (locationMode === "gps") updateUserMarker(gpsPosition, !userMarker);
      }, (error) => {
        setStatus("location-status", "GPS unavailable: " + error.message, "error");
      }, { enableHighAccuracy: true, maximumAge: 3000, timeout: 15000 });
    }
    document.querySelectorAll('input[name="location-mode"]').forEach((input) => {
      input.addEventListener("change", (event) => {
        locationMode = event.target.value;
        if (locationMode === "gps") {
          startGps();
          if (gpsPosition) updateUserMarker(gpsPosition, true);
        } else {
          setStatus("location-status", selectedPosition
            ? (selectedDistrictName ? "Selected district: " + selectedDistrictName + " · " : "Selected point · ") +
              selectedPosition.latitude.toFixed(5) + ", " + selectedPosition.longitude.toFixed(5)
            : "Click the map to select a location.", selectedPosition ? "good" : "warn");
        }
      });
    });
    map.on("click", (event) => {
      if (locationMode !== "manual") return;
      selectedDistrictName = "";
      byId("district-select").value = "";
      selectedPosition = { latitude: event.latlng.lat, longitude: event.latlng.lng };
      updateUserMarker(selectedPosition);
    });
    byId("district-select").addEventListener("change", (event) => {
      if (!event.target.value) return;
      const featureIndex = Number(event.target.value);
      if (!Number.isInteger(featureIndex) || !districtFeatures[featureIndex]) return;
      const feature = districtFeatures[featureIndex];
      const coordinates = feature.geometry && feature.geometry.coordinates;
      if (!Array.isArray(coordinates) || coordinates.length < 2) {
        showApiError("The selected district does not have usable coordinates.");
        return;
      }
      const properties = feature.properties || {};
      selectedDistrictName = properties.district || properties.district_name || "District";
      selectedPosition = { latitude: Number(coordinates[1]), longitude: Number(coordinates[0]) };
      locationMode = "manual";
      document.querySelector('input[name="location-mode"][value="manual"]').checked = true;
      updateUserMarker(selectedPosition, true);
    });
    startGps();

    function riskColor(value) {
      const risk = Number(value) || 0;
      return risk >= 80 ? "#ef4444" : risk >= 60 ? "#f59e0b" : risk >= 35 ? "#eab308" : "#22c55e";
    }
    function districtMapRisk(properties) {
      const predicted = Number(properties.predicted_risk_2022 ?? properties.base_risk);
      if (Number.isFinite(predicted)) return Math.max(0, Math.min(100, predicted));
      const severity = Number(properties.historical_severity);
      return Number.isFinite(severity) ? Math.max(0, Math.min(100, severity)) : 0;
    }
    async function refreshDistricts() {
      try {
        const data = await apiRequest("/api/districts");
        if (!data || !Array.isArray(data.features)) throw new Error("/api/districts did not return a GeoJSON FeatureCollection");
        districtFeatures = data.features;
        const districtSelect = byId("district-select");
        districtSelect.replaceChildren(new Option("Choose a district…", ""));
        districtFeatures.forEach((feature, index) => {
          const properties = feature.properties || {};
          const districtName = properties.district || properties.district_name || "District " + (index + 1);
          const stateName = properties.state || properties.state_name;
          districtSelect.add(new Option(stateName ? districtName + ", " + stateName : districtName, String(index)));
        });
        districtSelect.disabled = districtFeatures.length === 0;
        if (districtLayer) map.removeLayer(districtLayer);
        districtLayer = L.geoJSON(data, {
          style: (feature) => {
            const properties = feature.properties || {};
            const risk = districtMapRisk(properties);
            return { color: riskColor(risk), weight: 1, fillOpacity: 0.24, bubblingMouseEvents: false };
          },
          pointToLayer: (feature, latlng) => {
            const properties = feature.properties || {};
            const risk = districtMapRisk(properties);
            return L.circleMarker(latlng, {
              radius: 5 + Math.round(risk / 25), color: riskColor(risk), fillColor: riskColor(risk),
              fillOpacity: 0.8, bubblingMouseEvents: false
            });
          },
          onEachFeature: (feature, layer) => {
            const p = feature.properties || {};
            const districtName = p.district || p.district_name || "District";
            layer.bindTooltip(escapeHtml(districtName), { direction: "top", sticky: true });
            layer.bindPopup("<strong>" + escapeHtml(districtName) +
              "</strong><br>Base risk: " + escapeHtml(p.predicted_risk_2022 ?? p.base_risk ?? "Unavailable") +
              "<br><span>Click this marker to select the district.</span>");
            layer.on("click", (event) => {
              if (event.originalEvent) L.DomEvent.stopPropagation(event.originalEvent);
              const featureIndex = districtFeatures.indexOf(feature);
              if (featureIndex >= 0) byId("district-select").value = String(featureIndex);
              locationMode = "manual";
              document.querySelector('input[name="location-mode"][value="manual"]').checked = true;
              selectedDistrictName = districtName;
              selectedPosition = { latitude: event.latlng.lat, longitude: event.latlng.lng };
              updateUserMarker(selectedPosition, true);
            });
          }
        }).addTo(map);
        byId("map-status").textContent = data.features.length + " districts";
        byId("map-status").className = "pill good";
        const districtBounds = districtLayer.getBounds();
        if (!gpsPosition && !selectedPosition && districtBounds.isValid()) {
          map.fitBounds(districtBounds.pad(0.06));
        }
      } catch (error) {
        byId("map-status").textContent = "District data unavailable";
        byId("map-status").className = "pill error";
        showApiError("District map: " + error.message + ". Check BACKEND_URL and backend CORS settings.");
      }
    }

    function renderGuardians(items) {
      const container = byId("guardian-list");
      if (!Array.isArray(items) || items.length === 0) {
        container.innerHTML = '<span class="muted">No guardians added yet.</span>';
        return;
      }
      container.innerHTML = items.map((guardian) => {
        const id = guardian.id ?? guardian.guardian_id;
        const phone = guardian.phone ?? guardian.number ?? "";
        return '<div class="contact"><span>' + escapeHtml(phone) +
          '</span><button class="danger" type="button" data-delete-guardian="' +
          escapeHtml(id ?? "") + '" aria-label="Delete guardian ' + escapeHtml(phone) + '">Delete</button></div>';
      }).join("");
    }
    async function refreshGuardians() {
      try {
        const data = await apiRequest("/api/guardians");
        renderGuardians(Array.isArray(data) ? data : data.guardians);
      } catch (error) {
        byId("guardian-list").innerHTML = '<span class="status error">Could not load guardians: ' +
          escapeHtml(error.message) + "</span>";
      }
    }
    byId("guardian-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const phone = byId("guardian-phone").value.trim();
      if (!/^\+[1-9]\d{7,14}$/.test(phone)) {
        showApiError("Enter a valid phone number in international format, such as +919876543210.");
        return;
      }
      try {
        await apiRequest("/api/guardians", {
          method: "POST", body: JSON.stringify({ phone })
        });
        byId("guardian-phone").value = "";
        clearApiError();
        await refreshGuardians();
      } catch (error) {
        showApiError("Could not add guardian: " + error.message);
      }
    });
    byId("guardian-list").addEventListener("click", async (event) => {
      const button = event.target.closest("[data-delete-guardian]");
      if (!button) return;
      const id = button.getAttribute("data-delete-guardian");
      if (!id) {
        showApiError("The backend did not return a guardian id; this contact cannot be deleted.");
        return;
      }
      button.disabled = true;
      try {
        await apiRequest("/api/guardians/" + encodeURIComponent(id), { method: "DELETE" });
        clearApiError();
        await refreshGuardians();
      } catch (error) {
        button.disabled = false;
        showApiError("Could not delete guardian: " + error.message);
      }
    });

    function renderAlerts() {
      alertMarkers.forEach((marker) => map.removeLayer(marker));
      alertMarkers = [];
      alerts.forEach((alert) => {
        if (!Number.isFinite(Number(alert.latitude)) || !Number.isFinite(Number(alert.longitude))) return;
        const demoLabel = alert.demo_mode ? "DEMO · " : "";
        const marker = L.marker([Number(alert.latitude), Number(alert.longitude)], {
          icon: L.divIcon({
            className: "alert-map-icon",
            html: '<span class="map-pulse"></span>',
            iconSize: [24, 24],
            iconAnchor: [12, 12]
          }),
          title: demoLabel + (alert.event_type || "Safety alert")
        }).addTo(map);
        marker.bindPopup("<strong>" + demoLabel + escapeHtml(alert.level || "Safety") + " alert</strong><br>" +
          escapeHtml(alert.district || "Location") + "<br>Risk: " +
          escapeHtml(alert.live_risk ?? "Unavailable") + "/100");
        alertMarkers.push(marker);
      });
      byId("alert-count").textContent = alerts.length + " alerts";
      const latest = alerts.length ? alerts[alerts.length - 1] : null;
      if (!latest) return;
      const risk = latest.live_risk ?? latest.risk_score;
      const demoBadge = latest.demo_mode ? "DEMO · " : "";
      const baseRisk = Number(latest.base_risk);
      const audioConfidence = Number(latest.audio_confidence);
      const audioContribution = Number.isFinite(audioConfidence) ? audioConfidence * 30 : null;
      byId("base-risk").textContent = Number.isFinite(baseRisk) ? baseRisk.toFixed(1) + " / 100" : "Unavailable";
      byId("audio-contribution").textContent = audioContribution === null
        ? "Unavailable"
        : "+" + audioContribution.toFixed(1) + " (" + (audioConfidence * 100).toFixed(0) + "% × 30)";
      byId("live-risk").textContent = Number.isFinite(Number(risk)) ? Number(risk).toFixed(1) : "—";
      byId("risk-level").textContent = latest.level || "UNKNOWN";
      byId("risk-level").className = "pill " +
        ((Number(risk) >= 80) ? "error" : (Number(risk) >= 60) ? "warn" : "good");
      byId("latest-alert").innerHTML =
        '<div class="alert"><div><strong>' + demoBadge + escapeHtml(latest.district || "Area unavailable") +
        '</strong><span class="muted" style="float:right">' + escapeHtml(latest.timestamp || "") +
        '</span></div><div style="margin-top:7px">Detection: ' +
        escapeHtml(latest.event_type || latest.type || "Distress sound") +
        " · Confidence: " + (Number(latest.audio_confidence) * 100 || 0).toFixed(0) +
        '%</div><div class="risk">' + escapeHtml(risk ?? "—") + '/100</div><div>' +
        escapeHtml(latest.level || "Risk pending") + "</div></div>";
      byId("dispatch-message").textContent = latest.message || latest.llm_message || "No generated message returned.";
      const llmSucceeded = latest.llm_status === "generated" || latest.llm_status === "skipped_demo";
      setStatus("llm-status", "LLM status: " + (latest.llm_status || "unknown") +
        (latest.llm_error ? " — " + latest.llm_error : ""), llmSucceeded ? "good" : "warn");
      const smsAccepted = latest.sms_sent === true ||
        latest.sms_status === "accepted" || latest.sms_status === "sent";
      const smsSkipped = latest.sms_status === "skipped_demo";
      const smsDescription = smsAccepted
        ? (latest.demo_mode
          ? "TextBee accepted test SMS; handset delivery is not confirmed"
          : "TextBee accepted request; handset delivery is not confirmed")
        : smsSkipped
          ? "No demo SMS sent"
          : (latest.sms_status || "not confirmed") + (latest.sms_error ? " — " + latest.sms_error : "");
      setStatus("sms-status", "SMS status: " + smsDescription, smsAccepted ? "good" : smsSkipped ? "" : "warn");
      byId("event-log").innerHTML = alerts.slice(-8).reverse().map((alert) =>
        '<div class="event">' + escapeHtml(alert.timestamp || "") + " · " +
        escapeHtml(alert.event_type || alert.type || "Distress sound") + " · " +
        escapeHtml(alert.district || "Area unavailable") + " · Risk " +
        escapeHtml(alert.live_risk ?? "pending") + "</div>"
      ).join("");
    }
    async function refreshAlerts() {
      try {
        const data = await apiRequest("/api/live_alerts");
        alerts = Array.isArray(data) ? data : (data.alerts || []);
        renderAlerts();
      } catch (error) {
        showApiError("Live alerts: " + error.message + ". Check BACKEND_URL and backend CORS settings.");
      }
    }

    function loadScript(src) {
      return new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = src;
        script.onload = resolve;
        script.onerror = () => reject(new Error("Could not load audio model library: " + src));
        document.head.appendChild(script);
      });
    }
    async function loadYamnet() {
      if (yamnet) return;
      setStatus("audio-status", "Loading YAMNet model and sound labels…", "warn");
      await loadScript("https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js");
      await tf.ready();
      if (typeof tf.loadGraphModel !== "function") {
        throw new Error("TensorFlow.js graph-model loader is unavailable.");
      }
      yamnet = await tf.loadGraphModel(
        "https://tfhub.dev/google/tfjs-model/yamnet/tfjs/1/default/1",
        { fromTFHub: true }
      );
      const response = await fetch("https://storage.googleapis.com/audioset/yamnet/yamnet_class_map.csv");
      if (!response.ok) throw new Error("Could not load YAMNet sound labels (" + response.status + ").");
      const rows = (await response.text()).trim().split(/\r?\n/).slice(1);
      const classes = rows.map((row, index) => {
        const parts = row.split(",");
        const parsedIndex = Number(parts[0]);
        return {
          index: Number.isInteger(parsedIndex) ? parsedIndex : index,
          label: parts.slice(2).join(",").replace(/^"|"$/g, "").trim()
        };
      });
      yamnetClassCount = classes.length;
      distressClasses = classes.filter((item) => DISTRESS_LABEL_PATTERN.test(item.label));
      if (!distressClasses.length) throw new Error("YAMNet labels did not include the configured distress classes.");
    }
    async function sendAlert(label, confidence, demoMode = false) {
      const position = currentPosition();
      if (!position) {
        setStatus("audio-status", "No GPS or selected location is available. Alert not sent.", "error");
        return;
      }
      const now = Date.now();
      if (!demoMode && now - lastAlertAt < ALERT_COOLDOWN_MS) return;
      if (!demoMode) lastAlertAt = now;
      setStatus("audio-status", demoMode
        ? "Submitting demo alert; guardian dispatch is disabled…"
        : "Distress detected; sending alert to backend…", "warn");
      try {
        const result = await apiRequest("/api/alert", {
          method: "POST",
          body: JSON.stringify({
            latitude: position.latitude,
            longitude: position.longitude,
            audio_confidence: confidence,
            event_type: label,
            demo_mode: demoMode,
            demo_sms: demoMode && byId("demo-sms-opt-in").checked
          })
        });
        clearApiError();
        setStatus("audio-status", demoMode
          ? "Demo alert recorded for " + label + "." +
            (byId("demo-sms-opt-in").checked ? " Test SMS result: " + (result.sms_status || "unknown") + "." : " No SMS sent.")
          : "Alert accepted by backend for " + label + " (" + (confidence * 100).toFixed(0) + "%).",
          "good");
        const alert = result && typeof result === "object" ? (result.alert || result) : null;
        if (alert && typeof alert === "object" && ("latitude" in alert || "live_risk" in alert)) {
          alerts.push(alert);
          renderAlerts();
        }
        await refreshAlerts();
      } catch (error) {
        const detail = error instanceof Error ? error.message : String(error);
        showApiError("Could not submit distress alert to " + BACKEND_URL + ": " + detail);
        setStatus("audio-status", "Distress detected, but backend submission failed: " + detail, "error");
      }
    }
    async function classifyWindow(samples) {
      const input = tf.tensor1d(samples);
      let outputs = [];
      try {
        const prediction = yamnet.predict(input);
        outputs = Array.isArray(prediction) ? prediction : [prediction];
        const scoreTensor = outputs.find((tensor) =>
          tensor.shape.length > 0 && tensor.shape[tensor.shape.length - 1] === yamnetClassCount);
        if (!scoreTensor) {
          throw new Error("YAMNet did not return class scores (expected " + yamnetClassCount + " labels).");
        }
        const scores = await scoreTensor.data();
        const frameCount = Math.floor(scores.length / yamnetClassCount);
        let best = { confidence: 0, label: "" };
        distressClasses.forEach((item) => {
          let confidence = 0;
          for (let frame = 0; frame < frameCount; frame += 1) {
            confidence = Math.max(confidence, scores[frame * yamnetClassCount + item.index] || 0);
          }
          if (confidence > best.confidence) best = { confidence, label: item.label };
        });
        if (best.confidence >= DISTRESS_THRESHOLD) {
          byId("detection-status").textContent = best.label + " detected (" +
            (best.confidence * 100).toFixed(0) + "%)";
          sendAlert(best.label, best.confidence);
        } else {
          byId("detection-status").textContent = "No distress sound above 60% confidence";
        }
      } finally {
        input.dispose();
        outputs.forEach((tensor) => tensor.dispose());
      }
    }
    function resampleTo16k(samples, inputRate) {
      if (inputRate === 16000) return samples.slice();
      const combined = new Float32Array(resamplerCarry.length + samples.length);
      combined.set(resamplerCarry);
      combined.set(samples, resamplerCarry.length);
      const step = inputRate / 16000;
      const output = [];
      let position = resamplerPhase;
      while (position < combined.length - 1) {
        const left = Math.floor(position);
        const fraction = position - left;
        const right = left + 1;
        output.push(combined[left] * (1 - fraction) + combined[right] * fraction);
        position += step;
      }
      const consumedSamples = Math.floor(position);
      resamplerCarry = combined.slice(consumedSamples);
      resamplerPhase = position - consumedSamples;
      return Float32Array.from(output);
    }
    async function refreshAudioInputs() {
      if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
      const selector = byId("audio-device-select");
      const selectedId = selector.value;
      const devices = await navigator.mediaDevices.enumerateDevices();
      const inputs = devices.filter((device) => device.kind === "audioinput");
      selector.replaceChildren(new Option("Default microphone", ""));
      inputs.forEach((device, index) => {
        selector.add(new Option(device.label || "Microphone " + (index + 1), device.deviceId));
      });
      if (inputs.some((device) => device.deviceId === selectedId)) selector.value = selectedId;
    }
    async function startMonitoring() {
      byId("monitor-button").disabled = true;
      try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          throw new Error("Microphone access requires a supported browser on HTTPS or localhost.");
        }
        await loadYamnet();
        const selectedDevice = byId("audio-device-select").value;
        const audioConstraints = {
          channelCount: 1,
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false
        };
        if (selectedDevice) audioConstraints.deviceId = { exact: selectedDevice };
        audioStream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints });
        try {
          audioContext = new AudioContext({ sampleRate: 16000 });
        } catch {
          audioContext = new AudioContext();
        }
        await audioContext.resume();
        await refreshAudioInputs();
        audioSource = audioContext.createMediaStreamSource(audioStream);
        audioProcessor = audioContext.createScriptProcessor(4096, 1, 1);
        const inputSampleRate = audioContext.sampleRate;
        audioSamples = new Float32Array(0);
        resamplerCarry = new Float32Array(0);
        resamplerPhase = 0;
        audioProcessor.onaudioprocess = (event) => {
          const input = event.inputBuffer.getChannelData(0);
          const output = event.outputBuffer.getChannelData(0);
          output.fill(0);
          const resampled = resampleTo16k(input, inputSampleRate);
          const next = new Float32Array(audioSamples.length + resampled.length);
          next.set(audioSamples);
          next.set(resampled, audioSamples.length);
          audioSamples = next;
          if (audioSamples.length > 16000 * 3 && inferenceRunning) {
            audioSamples = audioSamples.slice(-15600);
          }
          if (!inferenceRunning && audioSamples.length >= 15600) {
            const window = audioSamples.slice(0, 15600);
            audioSamples = audioSamples.slice(15600);
            inferenceRunning = true;
            classifyWindow(window).catch((error) => {
              setStatus("audio-status", "Audio classification failed: " + error.message, "error");
            }).finally(() => { inferenceRunning = false; });
          }
          const level = Math.min(100, input.reduce((sum, value) => sum + value * value, 0) /
            input.length * 8000);
          byId("audio-meter").style.width = level + "%";
        };
        audioSource.connect(audioProcessor);
        audioProcessor.connect(audioContext.destination);
        byId("audio-pill").textContent = "Monitoring";
        byId("audio-pill").className = "pill good";
        byId("monitor-button").textContent = "Stop monitoring";
        byId("monitor-button").disabled = false;
        byId("audio-device-select").disabled = true;
        setStatus("audio-status", "Microphone active; distress sounds are classified on this device.", "good");
      } catch (error) {
        stopMonitoring();
        setStatus("audio-status", "Could not start monitoring: " + error.message, "error");
        byId("monitor-button").disabled = false;
      }
    }
    function stopMonitoring() {
      if (audioProcessor) audioProcessor.disconnect();
      if (audioSource) audioSource.disconnect();
      if (audioStream) audioStream.getTracks().forEach((track) => track.stop());
      if (audioContext && audioContext.state !== "closed") audioContext.close();
      audioProcessor = null;
      audioSource = null;
      audioStream = null;
      audioContext = null;
      audioSamples = new Float32Array(0);
      resamplerCarry = new Float32Array(0);
      resamplerPhase = 0;
      byId("audio-pill").textContent = "Stopped";
      byId("audio-pill").className = "pill";
      byId("monitor-button").textContent = "Start monitoring";
      byId("audio-meter").style.width = "0";
      byId("audio-device-select").disabled = false;
      refreshAudioInputs().catch((error) => {
        setStatus("audio-status", "Could not refresh microphone list: " + error.message, "error");
      });
    }
    byId("monitor-button").addEventListener("click", () => {
      if (audioStream) {
        stopMonitoring();
        setStatus("audio-status", "Audio monitoring stopped.", "");
      } else {
        startMonitoring();
      }
    });
    byId("demo-alert-button").addEventListener("click", async (event) => {
      const button = event.currentTarget;
      button.disabled = true;
      byId("detection-status").textContent = "Demo simulation: screaming (92%)";
      try {
        await sendAlert("Screaming", 0.92, true);
      } finally {
        button.disabled = false;
      }
    });
    refreshAudioInputs().catch((error) => {
      setStatus("audio-status", "Could not list microphone inputs: " + error.message, "error");
    });
    if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
      navigator.mediaDevices.addEventListener("devicechange", () => {
        refreshAudioInputs().catch((error) => {
          setStatus("audio-status", "Could not refresh microphone list: " + error.message, "error");
        });
      });
    }

    refreshDistricts();
    refreshGuardians();
    refreshAlerts();
    refreshBackendStatus();
    window.setInterval(refreshAlerts, 5000);
    window.setInterval(refreshGuardians, 15000);
    window.setInterval(refreshBackendStatus, 10000);
  </script>
</body>
</html>
"""

st.components.v1.html(
    APP_HTML.replace("__BACKEND_URL__", json.dumps(BACKEND_URL)),
    height=1120,
    scrolling=True,
)