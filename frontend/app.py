import streamlit as st
import requests
import time
from datetime import datetime

# Set page config
st.set_page_config(page_title="RAKSHA-AI", layout="wide", initial_sidebar_state="collapsed")

# ── CUSTOM CSS TO MATCH THE REACT DARK THEME ──
st.markdown("""
<style>
    /* Main background */
    .stApp { background-color: #0a0f18; color: #FFFFFF; }
    
    /* Header styling */
    .header-title { color: white; font-size: 24px; font-weight: bold; margin: 0; }
    .header-subtitle { color: #9CA3AF; font-size: 14px; }
    .status-online { color: #22c55e; font-weight: bold; display: flex; align-items: center; gap: 8px; }
    
    /* Cards */
    .card { background-color: #111827; border: 1px solid #1F2937; border-radius: 10px; padding: 20px; margin-bottom: 20px; }
    .card-title { color: white; font-size: 16px; font-weight: 600; margin-bottom: 15px; display: flex; align-items: center; gap: 8px; }
    
    /* Alert Boxes */
    .alert-critical { background-color: rgba(239, 68, 68, 0.1); border: 1px solid #991b1b; border-radius: 8px; padding: 15px; }
    .risk-score { color: #ef4444; font-size: 32px; font-weight: bold; }
    .risk-label { background-color: #dc2626; color: white; padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    
    /* LLM Message */
    .llm-message { background-color: #0d121d; border: 1px solid #1F2937; border-radius: 8px; padding: 15px; color: #d1d5db; font-style: italic; border-left: 3px solid #3b82f6; }
    
    /* Event Log */
    .log-entry { font-family: monospace; font-size: 12px; color: #9CA3AF; display: flex; gap: 15px; margin-bottom: 5px; }
    .log-time { color: #22c55e; }
    
    /* Hide Streamlit Header/Footer */
    header {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

BACKEND_URL = "http://127.0.0.1:8000"

# ── HEADER ──
st.markdown(f"""
<div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1F2937; padding-bottom: 15px; margin-bottom: 20px;">
    <div>
        <span class="header-title">🛡️ RAKSHA-AI</span>
        <span class="header-subtitle" style="margin-left: 15px;">Live Threat & Safety Command Center</span>
    </div>
    <div style="display: flex; gap: 20px; align-items: center;">
        <span class="status-online"><span style="height: 10px; width: 10px; background-color: #22c55e; border-radius: 50%;"></span> System: ONLINE</span>
        <span style="color: #9CA3AF;">{datetime.now().strftime("%d %b %Y")}</span>
        <span style="color: #d1d5db; font-family: monospace;">{datetime.now().strftime("%H:%M:%S")}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ── MAIN LAYOUT ──
col_left, col_mid, col_right = st.columns([1, 2, 1])

# ── LEFT COLUMN: AUDIO & RISK ──
with col_left:
    # Simulate button
    if st.button("🔴 Trigger Simulate Scream", use_container_width=True):
        with st.spinner("Sending to backend..."):
            payload = {"latitude": 28.6139, "longitude": 77.2090, "audio_confidence": 0.92}
            res = requests.post(f"{BACKEND_URL}/api/alert", json=payload)
            if res.status_code == 200:
                st.rerun() # Refresh to show new data
                
    st.markdown("---")
    
    st.markdown("""
    <div class="card">
        <div class="card-title">🎙️ LIVE AUDIO</div>
        <div style="color: #9CA3AF; font-size: 14px;">Status: Monitoring</div>
        <div style="color: #ef4444; font-weight: bold; margin-top: 10px;">Current Detection: Scream (92%)</div>
    </div>
    """, unsafe_allow_html=True)

# ── RIGHT COLUMN: ALERTS & LLM ──
with col_right:
    res = requests.get(f"{BACKEND_URL}/api/alerts")
    alerts = res.json().get("alerts", [])
    
    if alerts:
        latest = alerts[-1]
        
        # Risk Factor Card
        st.markdown(f"""
        <div class="card">
            <div class="card-title">📊 RISK FACTORS</div>
            <div style="display: flex; justify-content: space-between; color: #9CA3AF; margin-bottom: 5px;">
                <span>Base NCRB Risk:</span> <span style="color: #eab308;">{latest['base_risk']} / 100</span>
            </div>
            <div style="display: flex; justify-content: space-between; color: #9CA3AF; margin-bottom: 15px;">
                <span>Audio Contribution:</span> <span style="color: #ef4444;">+{latest['audio_confidence'] * 30:.0f}</span>
            </div>
            <div style="border-top: 1px solid #1F2937; padding-top: 10px; display: flex; justify-content: space-between; align-items: center;">
                <span style="color: #9CA3AF;">Live Risk:</span>
                <div>
                    <span class="risk-score">{latest['live_risk']}</span>
                    <span class="risk-label">{latest['level']}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Active Alerts & LLM
        st.markdown(f"""
        <div class="card" style="margin-top: 20px;">
            <div class="card-title">🚨 ACTIVE ALERTS</div>
            <div class="alert-critical">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                    <span style="color: #ef4444; font-weight: bold;">District: {latest['district']}</span>
                    <span style="color: #9CA3AF; font-size: 12px;">{latest['timestamp'][11:19]}</span>
                </div>
                <div style="color: #9CA3AF; font-size: 12px; margin-bottom: 5px;">Type: Audio Scream</div>
                <div style="color: #9CA3AF; font-size: 12px;">Confidence: {latest['audio_confidence'] * 100:.0f}%</div>
            </div>
            
            <div class="card-title" style="margin-top: 20px;">🤖 LLM DISPATCH</div>
            <div class="llm-message">
                "{latest['message']}"
            </div>
            <div style="margin-top: 10px; font-size: 12px; color: {'#22c55e' if latest['sms_sent'] else '#ef4444'};">
                SMS Status: {'✅ Sent' if latest['sms_sent'] else '❌ Failed'}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    else:
        st.info("Waiting for alerts...")

# ── MIDDLE COLUMN: MAP ──
with col_mid:
    st.markdown('<div class="card" style="height: 100%; padding: 0; overflow: hidden;">', unsafe_allow_html=True)
    
    # We use an HTML iframe for the Leaflet Map (matching the React design)
    map_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
      <style>
        body {{ margin: 0; background: #111827; }}
        #map {{ height: 600px; width: 100%; border-radius: 8px; }}
        .pulse {{
          width: 20px; height: 20px; border-radius: 50%;
          background: #ef4444; box-shadow: 0 0 0 rgba(239,68,68,0.7);
          animation: pulse 1.5s infinite;
        }}
        @keyframes pulse {{
          0%   {{ box-shadow: 0 0 0 0 rgba(239,68,68,0.7); }}
          70%  {{ box-shadow: 0 0 0 25px rgba(239,68,68,0); }}
          100% {{ box-shadow: 0 0 0 0 rgba(239,68,68,0); }}
        }}
      </style>
    </head>
    <body>
    <div id="map"></div>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
      const map = L.map('map', {{zoomControl: false}}).setView([28.6139, 77.2090], 11);
      
      L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{
        attribution: '&copy; OpenStreetMap &copy; CARTO'
      }}).addTo(map);
      
      let markers = [];
      
      async function fetchAlerts() {{
        try {{
          const res = await fetch('{BACKEND_URL}/api/alerts');
          const data = await res.json();
          
          markers.forEach(m => map.removeLayer(m));
          markers = [];
          
          data.alerts.forEach(alert => {{
            const icon = L.divIcon({{ className: '', html: '<div class="pulse"></div>', iconSize: [20,20] }});
            const marker = L.marker([alert.latitude, alert.longitude], {{ icon }})
              .addTo(map)
              .bindPopup(`<div style="background: #1f2937; color: white; padding: 10px; border-radius: 5px;">
                <b style="color: #ef4444;">🚨 ${{alert.level}} ALERT</b><br>
                ${{alert.district}}<br>
                Risk: ${{alert.live_risk}}/100
              </div>`);
              
            markers.push(marker);
            map.flyTo([alert.latitude, alert.longitude], 12, {{ duration: 1.5 }});
          }});
        }} catch (e) {{}}
        setTimeout(fetchAlerts, 3000);
      }}
      
      fetchAlerts();
    </script>
    </body>
    </html>
    """
    
    st.components.v1.html(map_html, height=600)
    st.markdown('</div>', unsafe_allow_html=True)

# ── BOTTOM ROW: EVENT LOG ──
st.markdown("---")
st.markdown('<div class="card-title">📋 LIVE EVENT LOG</div>', unsafe_allow_html=True)

if alerts:
    latest = alerts[-1]
    timestamp = latest['timestamp'][11:19]
    st.markdown(f"""
    <div class="card">
        <div class="log-entry"><span class="log-time">{timestamp}</span> <span>YAMNet detected 'Scream' (Confidence: {latest['audio_confidence']*100:.0f}%)</span></div>
        <div class="log-entry"><span class="log-time">{timestamp}</span> <span>GeoJSON matched coordinate to {latest['district']} District</span></div>
        <div class="log-entry"><span class="log-time">{timestamp}</span> <span style="color: #eab308;">XGBoost calculated Live Risk: {latest['live_risk']} ({latest['level']})</span></div>
        <div class="log-entry"><span class="log-time">{timestamp}</span> <span style="color: #22c55e;">TextBee API: SOS SMS {'successfully sent' if latest['sms_sent'] else 'failed'}</span></div>
        <div class="log-entry"><span class="log-time">{timestamp}</span> <span>Map updated with new alert marker</span></div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.info("Waiting for events...")

# Auto-refresh the page every 3 seconds to act like a real-time dashboard
time.sleep(3)
st.rerun()