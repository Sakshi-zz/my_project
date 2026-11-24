import re
import pandas as pd
from pathlib import Path

CRIME = Path('/workspaces/my_project/data/cleaned_data/cleaned_district_data.csv')
COORD = Path('/workspaces/my_project/data/raw_data/Indian Cities Geo Data.csv')
OUT   = Path('/workspaces/my_project/data/cleaned_data/cleaned_district_data_geo.csv')

crime  = pd.read_csv(CRIME)
coords = pd.read_csv(COORD)
print(f"Crime rows:      {len(crime):,}")
print(f"Coordinate rows: {len(coords):,}")

# ── 1. Strip the " Latitude and Longitude" suffix ──────────────────────
coords['place'] = (
    coords['Location']
      .astype(str)
      .str.replace(r'\s*Latitude\s*and\s*Longitude\s*$', '', regex=True, case=False)
      .str.strip()
)

# ── 2. Normalisation ───────────────────────────────────────────────────
def clean(s):
    if not isinstance(s, str):
        return ''
    s = s.lower().strip()
    s = re.sub(r'\s+district$', '', s)
    s = (s.replace('&', 'and')
           .replace('.', '')
           .replace("'", '')
           .replace('-', ' ')
           .replace('(', ' ')
           .replace(')', ' '))
    return ' '.join(s.split())

crime ['_key'] = crime['district_name'].apply(clean)
coords['_key'] = coords['place'].apply(clean)

# ── 2b. Rename map ─────────────────────────────────────────────────────
RENAME_MAP = {
    'ananthapuramu'              : 'anantapur',
    'y s r kadapa'               : 'cuddapah',
    'kadapa'                     : 'cuddapah',
    'spsr nellore'               : 'nellore',
    'sri potti sriramulu nellore': 'nellore',
    'ntr'                        : 'vijayawada',
    'bapatla'                    : 'guntur',
    'palnadu'                    : 'guntur',
    'anakapalli'                 : 'visakhapatnam',
    'alluri sitharama raju'      : 'visakhapatnam',
    'parvathipuram manyam'       : 'vizianagaram',
    'sri sathya sai'             : 'anantapur',
    'annamayya'                  : 'chittoor',
    'nandyal'                    : 'kurnool',
    'konaseema'                  : 'east godavari',
    'dr br ambedkar konaseema'   : 'east godavari',
    'kakinada'                   : 'east godavari',
    'eluru'                      : 'west godavari',
    'khordha'                    : 'khurda',
    'prayagraj'                  : 'allahabad',
    'ayodhya'                    : 'faizabad',
    'bengaluru'                  : 'bangalore',
    'bengaluru urban'            : 'bangalore',
    'bengaluru rural'            : 'bangalore rural',
    'mysuru'                     : 'mysore',
    'belagavi'                   : 'belgaum',
    'hubballi dharwad city'      : 'hubli',
    'mangaluru city'             : 'mangalore',
    'shivamogga'                 : 'shimoga',
    'kalaburagi'                 : 'gulbarga',
    'vijayapura'                 : 'bijapur',
    'davanagere'                 : 'davangere',
    'ballari'                    : 'bellary',
    'thoothukudi'                : 'tuticorin',
    'tiruchirappalli'            : 'trichy',
    'kancheepuram'               : 'kanchipuram',
    'kanniyakumari'              : 'kanyakumari',
    'the nilgiris'               : 'nilgiris',
    'viluppuram'                 : 'villupuram',
    'chhatrapati sambhajinagar'  : 'aurangabad',
    'dharashiv'                  : 'osmanabad',
    'ahilyanagar'                : 'ahmednagar',
    'mumbai suburban'            : 'mumbai',
    'mumbai commissionerate'     : 'mumbai',
    'navi mumbai'                : 'thane',
    'pimpri chinchwad city'      : 'pune',
    'kabeerdham'                 : 'kawardha',
    'korea'                      : 'koriya',
    'sarguja'                    : 'surguja',
    'narmadapuram'               : 'hoshangabad',
    'narsimhapur'                : 'narsinghpur',
    
}
crime['_key'] = crime['_key'].replace(RENAME_MAP)

# ── 3. Deduplicate coords ──────────────────────────────────────────────
coords_u = (
    coords.dropna(subset=['Latitude', 'Longitude'])
          .drop_duplicates('_key')
          [['_key', 'Latitude', 'Longitude']]
)

# ── 4. Merge with indicator ────────────────────────────────────────────
merged = crime.merge(
    coords_u, on='_key', how='left', indicator=True
).rename(columns={'Latitude': 'latitude', 'Longitude': 'longitude'})

# ── 5. Report matched coverage ─────────────────────────────────────────
n_total   = len(merged)
n_matched = (merged['_merge'] == 'both').sum()
print(f"\nMatched: {n_matched:,} / {n_total:,} ({n_matched/n_total:.1%})")

unmatched = (
    merged[merged['_merge'] == 'left_only']
      [['state_name', 'district_name']]
      .drop_duplicates()
      .sort_values(['state_name', 'district_name'])
)
print(f"Unmatched districts: {len(unmatched)}")
print(unmatched.head(30).to_string(index=False))

unmatched.to_csv(
    '/workspaces/my_project/data/cleaned_data/unmatched_for_manual_map.csv',
    index=False
)

# Clean up indicator column before fill
merged = merged.drop(columns=['_merge'])


# ══════════════════════════════════════════════════════════════════════
# 6. FILL MISSING COORDINATES
# ══════════════════════════════════════════════════════════════════════
print(f"\nBefore filling: {merged['latitude'].notna().sum():,} / "
      f"{len(merged):,} ({merged['latitude'].notna().mean():.1%})")

# Lookup of (state, district) → (lat, lon) from rows that DO have coords
known = (
    merged.dropna(subset=['latitude', 'longitude'])
          .drop_duplicates(['state_name', 'district_name'])
          .set_index(['state_name', 'district_name'])[['latitude', 'longitude']]
)

# ── 6a. Parent map ────────────────────────────────────────────────────
PARENT_MAP = {
    # Andhra Pradesh 2022 splits
    'Bapatla': 'Guntur', 'Palnadu': 'Guntur', 'Ntr': 'Krishna',
    'Anakapalli': 'Visakhapatnam', 'Alluri Sitharama Raju': 'Visakhapatnam',
    'Parvathipuram Manyam': 'Vizianagaram', 'Sri Sathya Sai': 'Anantapur',
    'Annamayya': 'Chittoor', 'Nandyal': 'Kurnool',
    'Konaseema': 'East Godavari',
    'Dr. B.R. Ambedkar Konaseema': 'East Godavari',
    'Dr Br Ambedkar Konaseema': 'East Godavari',
    'Kakinada': 'East Godavari', 'Eluru': 'West Godavari',
    'Y.S.R. Kadapa': 'Cuddapah', 'Y.S.R.': 'Cuddapah',
    'Ananthapuramu': 'Anantapur',
    'Spsr Nellore': 'Nellore',
    'Sri Potti Sriramulu Nellore': 'Nellore',
    # Chhattisgarh 2022
    'Khairagarh-Chhuikhadan-Gandai': 'Kawardha',
    'Khairagarh Chhuikhadan Gandai': 'Kawardha',
    'Manendragarh-Chirmiri-Bharatpur(M C B)': 'Koriya',
    'Mohla-Manpur-Ambagarh Chouki': 'Rajnandgaon',
    'Sakti': 'Janjgir', 'Sarangarh-Bilaigarh': 'Raigarh',
    'Gaurela-Pendra-Marwahi': 'Bilaspur',
    'Gaurela Pendra Marwahi': 'Bilaspur',
    # Rajasthan 2023
    'Anupgarh': 'Ganganagar', 'Balotra': 'Barmer', 'Beawar': 'Ajmer',
    'Deeg': 'Bharatpur', 'Didwana-Kuchaman': 'Nagaur', 'Dudu': 'Jaipur',
    'Gangapur City': 'Sawai Madhopur', 'Jaipur Gramin': 'Jaipur',
    'Kekri': 'Ajmer', 'Kotputli-Behror': 'Jaipur',
    'Neem Ka Thana': 'Sikar', 'Phalodi': 'Jodhpur',
    'Salumbar': 'Udaipur', 'Sanchore': 'Jalore',
    'Shahpura': 'Bhilwara', 'Khairthal-Tijara': 'Alwar',
    # Assam 2022
    'Bajali': 'Barpeta', 'Tamulpur': 'Baksa',
    # Ladakh 2019
    'Zanskar': 'Kargil', 'Nubra': 'Leh', 'Sham': 'Leh',
    'Drass': 'Kargil', 'Changthang': 'Leh',
    # UP
    'Prayagraj': 'Allahabad', 'Ayodhya': 'Faizabad',
    'Sambhal': 'Moradabad', 'Hapur': 'Ghaziabad',
    'Kasganj': 'Etah', 'Amethi': 'Sultanpur',
    'Amroha': 'Moradabad', 'Bhadohi': 'Varanasi',
    'Chandauli': 'Varanasi', 'Kaushambi': 'Allahabad',
    # Karnataka
    'Bengaluru Urban': 'Bangalore', 'Bengaluru Rural': 'Bangalore Rural',
    'Bengaluru': 'Bangalore', 'Mysuru': 'Mysore',
    'Belagavi': 'Belgaum', 'Shivamogga': 'Shimoga',
    'Kalaburagi': 'Gulbarga', 'Vijayapura': 'Bijapur',
    'Ballari': 'Bellary', 'Vijayanagara': 'Bellary',
    'Chamarajanagara': 'Chamrajnagar', 'Davanagere': 'Davangere',
    'Hubballi Dharwad City': 'Hubli', 'Mangaluru City': 'Mangalore',
    'Bagalkote': 'Bagalkot', 'Chikkaballapura': 'Chik Ballapur',
    'K.G.F.': 'Kolar',
    # Maharashtra
    'Chhatrapati Sambhajinagar': 'Aurangabad',
    'Dharashiv': 'Osmanabad', 'Ahilyanagar': 'Ahmednagar',
    'Mumbai Suburban': 'Mumbai', 'Mumbai Commissionerate': 'Mumbai',
    'Pimpri Chinchwad City': 'Pune', 'Pune Commissionerate': 'Pune',
    'Navi Mumbai': 'Thane',
    'Mira Bhayandar Vasai Virar Commissionerate': 'Thane',
    # Odisha / MP / TN
    'Khordha': 'Khurda', 'Narmadapuram': 'Hoshangabad',
    'Narsimhapur': 'Narsinghpur',
    'Kancheepuram': 'Kanchipuram', 'Kanniyakumari': 'Kanyakumari',
    'The Nilgiris': 'Nilgiris', 'Viluppuram': 'Villupuram',
    'Thoothukkudi': 'Tuticorin', 'Tiruchirappalli': 'Trichy',
    # Punjab / Uttarakhand
    'Udam Singh Nagar': 'Udham Singh Nagar',
    'S.A.S Nagar': 'Mohali',
    'Sahibzada Ajit Singh Nagar': 'Mohali',
    'Shahid Bhagat Singh Nagar': 'Nawanshahr',
    
}


def fill_from_parent(row):
    if pd.notna(row['latitude']):
        return row['latitude'], row['longitude']
    parent = PARENT_MAP.get(row['district_name'])
    if parent and (row['state_name'], parent) in known.index:
        return (known.at[(row['state_name'], parent), 'latitude'],
                known.at[(row['state_name'], parent), 'longitude'])
    return row['latitude'], row['longitude']


filled = merged.apply(fill_from_parent, axis=1, result_type='expand')
merged['latitude'], merged['longitude'] = filled[0], filled[1]

print(f"After parent map: {merged['latitude'].notna().sum():,} / "
      f"{len(merged):,} ({merged['latitude'].notna().mean():.1%})")

# ── 6b. State centroid fallback ───────────────────────────────────────
state_centroids = (
    merged.dropna(subset=['latitude'])
          .groupby('state_name')[['latitude', 'longitude']]
          .mean()
          .to_dict('index')
)


def fill_from_state(row):
    if pd.notna(row['latitude']):
        return row['latitude'], row['longitude']
    sc = state_centroids.get(row['state_name'])
    if sc:
        return sc['latitude'], sc['longitude']
    return row['latitude'], row['longitude']


filled = merged.apply(fill_from_state, axis=1, result_type='expand')
merged['latitude'], merged['longitude'] = filled[0], filled[1]

print(f"After state fallback: {merged['latitude'].notna().sum():,} / "
      f"{len(merged):,} ({merged['latitude'].notna().mean():.1%})")

# ── 6c. Report anything still missing ────────────────────────────────
still = (
    merged[merged['latitude'].isna()]
      [['state_name', 'district_name']]
      .drop_duplicates()
      .sort_values(['state_name', 'district_name'])
)
if len(still):
    print(f"\nStill missing ({len(still)}):")
    print(still.to_string(index=False))

# ── 6d. Final save ────────────────────────────────────────────────────
merged = merged.drop(columns=['_key'])
merged.to_csv(OUT, index=False)
print(f"\n✅ Saved (with fills) → {OUT}")