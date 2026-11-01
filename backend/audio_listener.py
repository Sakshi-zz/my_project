import sounddevice as sd
import numpy as np
import tensorflow as tf
import tensorflow_hub as hub
import requests
import time

# ── Config ───────────────────────────────────────────────────────────
BACKEND_URL = "http://localhost:8000/api/alert"
USER_LAT = 19.0760   # Replace with your real GPS or demo location (Mumbai)
USER_LON = 72.8777
DURATION = 2.0       # 2-second audio chunks
SAMPLE_RATE = 16000  # YAMNet expects 16kHz

# ── Load YAMNet ──────────────────────────────────────────────────────
print("Loading YAMNet...")
yamnet = hub.load('https://tfhub.dev/google/yamnet/1')

# ── Capture Audio & Detect ──────────────────────────────────────────
def listen_and_detect():
    print("🎤 Listening for distress sounds... (Ctrl+C to stop)")
    while True:
        try:
            # Record 2 seconds of audio
            audio = sd.rec(int(DURATION * SAMPLE_RATE), 
                           samplerate=SAMPLE_RATE, 
                           channels=1, 
                           dtype='float32')
            sd.wait()
            audio_flat = audio.flatten()

            # Run YAMNet
            scores, embeddings, spectrogram = yamnet(audio_flat)
            scores_np = scores.numpy().mean(axis=0)
            
            # YAMNet class index 11 = Screaming
            scream_confidence = float(scores_np[11])
            
            # Also check "Shout" (index 10) and "Yell" 
            shout_confidence = float(scores_np[10])
            
            max_confidence = max(scream_confidence, shout_confidence)

            if max_confidence > 0.5:  # 50% threshold
                print(f"🚨 DETECTED: Scream ({max_confidence:.2f}) - Sending to server...")
                
                payload = {
                    "latitude": USER_LAT,
                    "longitude": USER_LON,
                    "audio_confidence": round(max_confidence, 2),
                    "event_type": "scream"
                }
                
                response = requests.post(BACKEND_URL, json=payload, timeout=5)
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Alert sent! Live Risk: {result['alert']['live_risk']}")
                else:
                    print(f"❌ Server Error: {response.text}")
            else:
                print(f"🔇 Quiet ({max_confidence:.2f})", end='\r')
                
        except KeyboardInterrupt:
            print("\n🛑 Stopped.")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    listen_and_detect()