"""
Generate district_map_data.json for the frontend map.
"""
import json
from pathlib import Path
import pandas as pd
import joblib

ROOT = Path(__file__).resolve().parent.parent

CRIME_PATH = ROOT / 'data' / 'cleaned_data' / 'cleaned_district_data_geo.csv'
MODEL_PATH = ROOT / 'models' / 'xgboost_risk_model.joblib'
OUT_PATH   = ROOT / 'data' / 'district_map_data.json'

if not CRIME_PATH.exists():
    raise FileNotFoundError(f"Missing crime file: {CRIME_PATH}\n  → run: python coordinates.py")
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Missing model: {MODEL_PATH}\n  → re-run training")

df     = pd.read_csv(CRIME_PATH)
bundle = joblib.load(MODEL_PATH)
model  = bundle['model'] if isinstance(bundle, dict) else bundle

# ── EXACT feature list the model was trained on (from the error msg) ─
feats = [
    'year', 'total_crimes',
    'murder_with_rape_gang_rape_n', 'rape_women_above_18_n', 'rape_girls_below_18_n',
    'attempt_to_commit_rape_above_18_n', 'attempt_to_commit_rape_girls_below_18_n',
    'assault_on_womenabove_18_n', 'assault_on_women_below_18_n',
    'acid_attack_n', 'attempt_to_acid_attack_n',
    'dowry_deaths_n', 'abetment_to_suicide_of_women_n',
    'cruelty_by_husband_or_his_relatives_n',
    'insult_to_the_modesty_of_women_above_18_n',
    'insult_to_the_modesty_of_women_below_18_n',
    'human_trafficking_n',
    'child_rape_n', 'sexual_assault_of_children_n', 'child_sexual_harassment_n',
    'use_of_child_for_pornography_n', 'pocso_act_unnatural_offences_n',
    'kidnapping_and_abduction_n',
]

# Verify every column exists in df
missing = [c for c in feats if c not in df.columns]
if missing:
    raise KeyError(f"CSV is missing expected columns: {missing}")

print(f"Loaded : {len(df):,} rows, {len(feats)} features")

year = int(df['year'].max())
df_latest = df[df['year'] == year].dropna(subset=['latitude', 'longitude']).copy()
print(f"Year   : {year} — {len(df_latest):,} districts with coords")

X_latest = df_latest[feats]
preds    = model.predict(X_latest)
span     = (preds.max() - preds.min()) or 1
df_latest['risk'] = ((preds - preds.min()) / span * 100).round(1)

features = [
    {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [float(row['longitude']), float(row['latitude'])],
        },
        "properties": {
            "district":            row['district_name'],
            "state":               row['state_name'],
            "predicted_risk_2022": float(row['risk']),
            "total_crimes":        int(row['total_crimes']),
            "historical_severity": round(float(row['severity_score']), 2),
        },
    }
    for _, row in df_latest.iterrows()
]

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(OUT_PATH, 'w') as f:
    json.dump({"type": "FeatureCollection", "features": features}, f, indent=2)

print(f"\n✅ Wrote {len(features)} features → {OUT_PATH}")