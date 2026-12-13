"""Deterministic Spotify tracks dataset generator with realistic audio trends and edge cases.

Generates `data/raw/spotify_tracks_raw.csv` modeled on standard Spotify Tracks / Streaming
Analytics schemas across 2015-2025, including injected data-quality edge cases:
  1. Exact and logical duplicate tracks (track_id and normalized track+artist collisions)
  2. Missing, partial (YYYY, YYYY-MM), and malformed release dates
  3. Outlier popularity (<0 or >100), negative streams, and out-of-range audio features
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT_DIR / "data" / "raw" / "spotify_tracks_raw.csv"

SEED = 20260423


ARTIST_ROSTER: List[Tuple[str, str, str, float]] = [
    # (artist_name, primary_genre, country, tier_multiplier)
    ("Aria Vance", "Pop", "United States", 4.6),
    ("Mateo Cruz", "Latin", "Colombia", 4.3),
    ("Neon Pulse", "EDM / Electronic", "Sweden", 4.0),
    ("Kaelen Brooks", "Hip-Hop", "United States", 3.9),
    ("Sora Takahashi", "Pop", "Japan", 3.6),
    ("Elena Solis", "Latin", "Spain", 3.4),
    ("Zane Mercer", "Hip-Hop", "Canada", 3.2),
    ("The Midnight Echo", "Indie / Alt", "United Kingdom", 3.0),
    ("Nadia Monroe", "R&B / Soul", "United States", 2.9),
    ("Liam O'Connor", "Pop", "Ireland", 2.75),
    ("Aether Drift", "EDM / Electronic", "Netherlands", 2.4),
    ("Vespera", "Pop", "United Kingdom", 2.2),
    ("Dante Rivera", "Latin", "Mexico", 2.1),
    ("Caleb Stone", "Rock", "United States", 1.95),
    ("Maya Lin", "R&B / Soul", "Canada", 1.85),
    ("Solaris DJ", "EDM / Electronic", "Germany", 1.8),
    ("Jaxon Reed", "Hip-Hop", "United States", 1.75),
    ("Clara Bell", "Acoustic / Folk", "Australia", 1.65),
    ("Crimson Tideway", "Rock", "United Kingdom", 1.6),
    ("Yuna Park", "Pop", "South Korea", 1.58),
    ("Diego Montoya", "Latin", "Argentina", 1.52),
    ("Sienna Hayes", "Indie / Alt", "United States", 1.48),
    ("Malik Carter", "Hip-Hop", "United Kingdom", 1.44),
    ("Aurora Boreal", "EDM / Electronic", "Norway", 1.40),
    ("Tessa Vance", "R&B / Soul", "United States", 1.36),
    ("Julian Wells", "Acoustic / Folk", "Canada", 1.32),
    ("Velvet Static", "Indie / Alt", "Australia", 1.28),
    ("Rico Alvarez", "Latin", "Puerto Rico", 1.25),
    ("Kira Sterling", "Pop", "Sweden", 1.22),
    ("Ironwood", "Rock", "Germany", 1.18),
    ("Nova Reign", "Hip-Hop", "United States", 1.15),
    ("Amara Osei", "R&B / Soul", "United Kingdom", 1.12),
    ("Lucas Lindqvist", "EDM / Electronic", "Sweden", 1.08),
    ("Hazel Finch", "Acoustic / Folk", "United States", 1.05),
    ("Glass Harbor", "Indie / Alt", "Canada", 1.02),
    ("Camila Torres", "Latin", "Brazil", 0.98),
    ("Devon Cole", "Hip-Hop", "United States", 0.95),
    ("Freya Holm", "Pop", "Denmark", 0.92),
    ("Ashen Road", "Rock", "United States", 0.89),
    ("Nolan Grey", "Acoustic / Folk", "United Kingdom", 0.86),
    ("Echo Chamber", "EDM / Electronic", "France", 0.84),
    ("Zara Sterling", "R&B / Soul", "United States", 0.81),
    ("Pablo Navarro", "Latin", "Spain", 0.78),
    ("Paper Planes", "Indie / Alt", "United States", 0.75),
    ("Toby Marshall", "Rock", "Australia", 0.72),
    ("Minji Seo", "Pop", "South Korea", 0.70),
    ("Andre Baptiste", "Hip-Hop", "France", 0.68),
    ("Willow Mae", "Acoustic / Folk", "Ireland", 0.65),
    ("Kairo Beats", "EDM / Electronic", "United States", 0.63),
    ("Sasha Laurent", "R&B / Soul", "France", 0.60),
    ("Bruno Silva", "Latin", "Brazil", 0.58),
    ("Silverlake", "Indie / Alt", "United States", 0.55),
    ("Garrett Shaw", "Rock", "Canada", 0.53),
    ("Lina Moreau", "Pop", "France", 0.50),
    ("Tariq Hassan", "Hip-Hop", "United Kingdom", 0.48),
    ("Rowan Birch", "Acoustic / Folk", "Norway", 0.46),
    ("Volturi", "EDM / Electronic", "Italy", 0.44),
    ("Imani Brooks", "R&B / Soul", "United States", 0.42),
    ("Static Bloom", "Indie / Alt", "Germany", 0.40),
    ("The Foundry", "Rock", "United Kingdom", 0.38),
]


GENRE_PROFILES: Dict[str, Dict[str, Tuple[float, float]]] = {
    # feature: (mean, std)
    "Pop": {
        "danceability": (0.71, 0.09),
        "energy": (0.70, 0.11),
        "valence": (0.58, 0.16),
        "tempo": (118.0, 14.0),
        "acousticness": (0.18, 0.12),
        "instrumentalness": (0.02, 0.04),
        "liveness": (0.16, 0.09),
        "speechiness": (0.08, 0.05),
        "loudness": (-5.8, 1.6),
        "duration_ms": (198000, 24000),
        "explicit_prob": (0.18, 0.0),
    },
    "Hip-Hop": {
        "danceability": (0.77, 0.08),
        "energy": (0.65, 0.12),
        "valence": (0.48, 0.17),
        "tempo": (112.0, 20.0),
        "acousticness": (0.15, 0.11),
        "instrumentalness": (0.01, 0.03),
        "liveness": (0.18, 0.10),
        "speechiness": (0.24, 0.09),
        "loudness": (-6.4, 1.8),
        "duration_ms": (192000, 28000),
        "explicit_prob": (0.76, 0.0),
    },
    "EDM / Electronic": {
        "danceability": (0.73, 0.09),
        "energy": (0.83, 0.09),
        "valence": (0.46, 0.18),
        "tempo": (126.0, 8.0),
        "acousticness": (0.07, 0.07),
        "instrumentalness": (0.28, 0.24),
        "liveness": (0.21, 0.12),
        "speechiness": (0.07, 0.04),
        "loudness": (-4.9, 1.5),
        "duration_ms": (205000, 32000),
        "explicit_prob": (0.10, 0.0),
    },
    "Latin": {
        "danceability": (0.79, 0.07),
        "energy": (0.74, 0.10),
        "valence": (0.71, 0.14),
        "tempo": (106.0, 15.0),
        "acousticness": (0.23, 0.14),
        "instrumentalness": (0.01, 0.02),
        "liveness": (0.15, 0.08),
        "speechiness": (0.12, 0.07),
        "loudness": (-5.5, 1.5),
        "duration_ms": (200000, 23000),
        "explicit_prob": (0.34, 0.0),
    },
    "R&B / Soul": {
        "danceability": (0.65, 0.10),
        "energy": (0.55, 0.13),
        "valence": (0.45, 0.16),
        "tempo": (98.0, 16.0),
        "acousticness": (0.30, 0.16),
        "instrumentalness": (0.03, 0.05),
        "liveness": (0.15, 0.08),
        "speechiness": (0.10, 0.06),
        "loudness": (-7.4, 1.9),
        "duration_ms": (212000, 26000),
        "explicit_prob": (0.32, 0.0),
    },
    "Rock": {
        "danceability": (0.49, 0.10),
        "energy": (0.81, 0.11),
        "valence": (0.47, 0.17),
        "tempo": (128.0, 20.0),
        "acousticness": (0.10, 0.10),
        "instrumentalness": (0.09, 0.12),
        "liveness": (0.24, 0.14),
        "speechiness": (0.06, 0.03),
        "loudness": (-5.6, 1.8),
        "duration_ms": (232000, 34000),
        "explicit_prob": (0.16, 0.0),
    },
    "Indie / Alt": {
        "danceability": (0.57, 0.11),
        "energy": (0.60, 0.14),
        "valence": (0.44, 0.17),
        "tempo": (116.0, 18.0),
        "acousticness": (0.34, 0.19),
        "instrumentalness": (0.12, 0.16),
        "liveness": (0.17, 0.10),
        "speechiness": (0.05, 0.03),
        "loudness": (-7.8, 2.1),
        "duration_ms": (222000, 30000),
        "explicit_prob": (0.12, 0.0),
    },
    "Acoustic / Folk": {
        "danceability": (0.51, 0.10),
        "energy": (0.36, 0.12),
        "valence": (0.46, 0.16),
        "tempo": (104.0, 17.0),
        "acousticness": (0.72, 0.14),
        "instrumentalness": (0.14, 0.18),
        "liveness": (0.14, 0.07),
        "speechiness": (0.04, 0.02),
        "loudness": (-11.2, 2.4),
        "duration_ms": (228000, 31000),
        "explicit_prob": (0.04, 0.0),
    },
}


ADJECTIVES = [
    "Midnight", "Golden", "Electric", "Velvet", "Neon", "Broken", "Silver", "Echoing",
    "Silent", "Wild", "Fading", "Crystal", "Endless", "Crimson", "Lunar", "Solar",
    "Distant", "Restless", "Sacred", "Summer", "Winter", "Urban", "Paper", "Glass",
    "Shadow", "Starlight", "Deep", "High", "Parallel", "Burning", "Cold", "Warm",
]
NOUNS = [
    "Dreams", "Mirage", "Horizon", "Pulse", "Heartbeat", "Waves", "Skyline", "Lights",
    "Memories", "Echoes", "Road", "Gravity", "Fire", "Rain", "Shadows", "Paradise",
    "Static", "Rhythm", "Frequency", "Ocean", "Velvet", "Nights", "Ghost", "Fever",
    "Motion", "Signal", "Glow", "Tides", "City", "Siren", "Orbit", "Moment",
]
ALBUM_SUFFIXES = [
    "Sessions", "Vol. I", "Chronicles", "After Hours", "Reverie",
    "Nocturne", "LP", "Reflections", "Spectrum", "Deluxe",
]


def _make_spotify_id(seed_str: str) -> str:
    """Create a deterministic 22-character Spotify-like alphanumeric identifier."""
    digest = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    chars = []
    for i in range(22):
        val = int(digest[i * 2 : i * 2 + 2], 16)
        chars.append(alphabet[val % len(alphabet)])
    return "".join(chars)


def generate_spotify_dataset(n_clean_tracks: int = 10000, seed: int = SEED) -> pd.DataFrame:
    """Generate deterministic raw Spotify tracks DataFrame with injected test cases."""
    rng = np.random.default_rng(seed)

    # Artist selection probabilities proportional to tier^0.85 so top artists have rich catalogs
    weights = np.array([a[3] ** 0.85 for a in ARTIST_ROSTER], dtype=float)
    weights /= weights.sum()

    artist_indices = rng.choice(len(ARTIST_ROSTER), size=n_clean_tracks, p=weights)
    years = rng.integers(2015, 2026, size=n_clean_tracks)
    months = rng.integers(1, 13, size=n_clean_tracks)
    days = rng.integers(1, 29, size=n_clean_tracks)

    records = []
    used_track_keys = set()

    for i in range(n_clean_tracks):
        artist_name, primary_genre, country, tier = ARTIST_ROSTER[int(artist_indices[i])]
        artist_id = _make_spotify_id(f"artist:{artist_name}")

        # 82% primary genre, 18% crossover genre
        if rng.random() < 0.82:
            genre = primary_genre
        else:
            genre = list(GENRE_PROFILES.keys())[int(rng.integers(0, len(GENRE_PROFILES)))]

        year = int(years[i])
        month = int(months[i])
        day = int(days[i])
        year_offset = (year - 2015) / 10.0  # 0.0 in 2015 -> 1.0 in 2025

        prof = GENRE_PROFILES[genre]

        # Realistic temporal shifts across 2015-2025
        danceability = float(np.clip(rng.normal(prof["danceability"][0] + 0.055 * year_offset, prof["danceability"][1]), 0.08, 0.98))
        energy = float(np.clip(rng.normal(prof["energy"][0] + 0.02 * year_offset, prof["energy"][1]), 0.08, 0.99))
        valence = float(np.clip(rng.normal(prof["valence"][0] - 0.03 * year_offset, prof["valence"][1]), 0.04, 0.98))
        tempo = float(np.clip(rng.normal(prof["tempo"][0] + 2.5 * year_offset, prof["tempo"][1]), 58.0, 204.0))
        acousticness = float(np.clip(rng.normal(prof["acousticness"][0] - 0.03 * year_offset, prof["acousticness"][1]), 0.002, 0.98))
        instrumentalness = float(np.clip(abs(rng.normal(prof["instrumentalness"][0], prof["instrumentalness"][1])), 0.0, 0.95))
        liveness = float(np.clip(rng.normal(prof["liveness"][0], prof["liveness"][1]), 0.03, 0.88))
        speechiness = float(np.clip(rng.normal(prof["speechiness"][0] + 0.025 * year_offset, prof["speechiness"][1]), 0.02, 0.65))
        loudness = float(np.clip(rng.normal(prof["loudness"][0] + 1.1 * year_offset, prof["loudness"][1]), -24.0, -1.2))
        duration_ms = int(np.clip(rng.normal(prof["duration_ms"][0] - 34000 * year_offset, prof["duration_ms"][1]), 92000, 395000))
        explicit = bool(rng.random() < prof["explicit_prob"][0])

        # Popularity (0-100) driven by artist tier, audio features, and release recency
        latent_pop = (
            42.0
            + 6.8 * np.log1p(tier)
            + 20.0 * (danceability - 0.62)
            + 12.0 * (energy - 0.65)
            + 1.3 * (loudness + 7.0)
            + 6.0 * (valence - 0.50)
            - 14.0 * (acousticness - 0.25)
            - 22.0 * instrumentalness
            - 3.5 * ((duration_ms - 200000) / 60000.0)
            + 3.0 * year_offset
            + rng.normal(0.0, 8.5)
        )
        popularity = int(np.clip(round(latent_pop), 5, 99))

        # Streams scale exponentially with popularity and artist tier
        base_streams = (
            np.exp(10.8 + 0.088 * popularity)
            * (0.55 + 0.45 * tier)
            * rng.lognormal(mean=0.0, sigma=0.38)
        )
        # Older tracks had more cumulative years to accumulate streams
        catalog_age_boost = 1.0 + 0.055 * (2025 - year)
        streams = int(max(12000, round(base_streams * catalog_age_boost)))
        playlist_adds = int(max(15, round((streams / 18000.0) * rng.uniform(0.65, 1.45))))

        # Unique track title per artist
        adj = ADJECTIVES[int(rng.integers(0, len(ADJECTIVES)))]
        noun = NOUNS[int(rng.integers(0, len(NOUNS)))]
        variant = int(rng.integers(1, 50))
        track_name = f"{adj} {noun}" if variant > 12 else f"{adj} {noun} ({['Remix', 'Live', 'Acoustic', 'Club Mix', 'Pt. II', 'Edit'][variant % 6]})"
        key = (track_name.lower(), artist_name.lower())
        suffix_num = 2
        while key in used_track_keys:
            candidate = f"{adj} {noun} #{suffix_num}"
            key = (candidate.lower(), artist_name.lower())
            track_name = candidate
            suffix_num += 1
        used_track_keys.add(key)

        album_idx = (i // 11) % len(ALBUM_SUFFIXES)
        album_name = f"{artist_name.split()[0]} {ALBUM_SUFFIXES[album_idx]} ({year})"
        album_id = _make_spotify_id(f"album:{artist_name}:{album_name}")
        track_id = _make_spotify_id(f"track:{i}:{artist_name}:{track_name}")

        records.append({
            "track_id": track_id,
            "track_name": track_name,
            "artist_id": artist_id,
            "artist_name": artist_name,
            "artist_country": country,
            "album_id": album_id,
            "album_name": album_name,
            "genre": genre,
            "release_date": f"{year:04d}-{month:02d}-{day:02d}",
            "streams": streams,
            "popularity": popularity,
            "danceability": round(danceability, 4),
            "energy": round(energy, 4),
            "valence": round(valence, 4),
            "tempo": round(tempo, 2),
            "acousticness": round(acousticness, 4),
            "instrumentalness": round(instrumentalness, 4),
            "liveness": round(liveness, 4),
            "speechiness": round(speechiness, 4),
            "loudness": round(loudness, 2),
            "duration_ms": duration_ms,
            "explicit": explicit,
            "playlist_adds": playlist_adds,
        })

    df = pd.DataFrame(records)

    # ------------------------------------------------------------------
    # Inject Key Test Cases for Data Quality & Edge-Case Verification
    # ------------------------------------------------------------------
    # 1. Partial release dates (valid years / months, kept in clean table with Date_Quality_Flag)
    year_only_idx = rng.choice(df.index, size=18, replace=False)
    for idx in year_only_idx:
        df.at[idx, "release_date"] = str(df.at[idx, "release_date"])[:4]

    remaining_idx = df.index.difference(year_only_idx)
    month_only_idx = rng.choice(remaining_idx, size=14, replace=False)
    for idx in month_only_idx:
        df.at[idx, "release_date"] = str(df.at[idx, "release_date"])[:7]

    # 2. Missing and invalid release dates (25 null/empty + 15 malformed)
    remaining_idx = remaining_idx.difference(month_only_idx)
    missing_date_idx = rng.choice(remaining_idx, size=25, replace=False)
    for j, idx in enumerate(missing_date_idx):
        df.at[idx, "release_date"] = "" if j % 2 == 0 else None

    remaining_idx = remaining_idx.difference(missing_date_idx)
    malformed_date_idx = rng.choice(remaining_idx, size=15, replace=False)
    bad_dates = ["TBD", "Unknown", "2025-13-45", "31/02/2021", "N/A", "2024-00-10", "invalid-date"]
    for j, idx in enumerate(malformed_date_idx):
        df.at[idx, "release_date"] = bad_dates[j % len(bad_dates)]

    # 3. Duplicate tracks: 20 exact duplicate rows + 25 logical duplicates (same track+artist or track_id, lower streams)
    exact_dup_rows = df.iloc[rng.choice(len(df), size=20, replace=False)].copy()

    logical_dup_rows = df.iloc[rng.choice(len(df), size=25, replace=False)].copy().reset_index(drop=True)
    for k in range(len(logical_dup_rows)):
        if k < 12:
            # Same track_id with slightly lower stale stream snapshot
            logical_dup_rows.at[k, "streams"] = max(1000, int(logical_dup_rows.at[k, "streams"] * 0.72))
        else:
            # Different track_id (re-release/compilation), same normalized track_name & artist_name, lower streams
            logical_dup_rows.at[k, "track_id"] = _make_spotify_id(f"dup_reupload:{k}:{logical_dup_rows.at[k, 'track_id']}")
            logical_dup_rows.at[k, "track_name"] = f"  {logical_dup_rows.at[k, 'track_name']}  "
            logical_dup_rows.at[k, "streams"] = max(1000, int(logical_dup_rows.at[k, "streams"] * 0.65))

    # 4. Outlier popularity & corrupted numeric rows (50 rows to be quarantined)
    outlier_rows = df.iloc[rng.choice(len(df), size=50, replace=False)].copy().reset_index(drop=True)
    for k in range(len(outlier_rows)):
        outlier_rows.at[k, "track_id"] = _make_spotify_id(f"corrupt:{k}:{outlier_rows.at[k, 'track_id']}")
        outlier_rows.at[k, "track_name"] = f"{outlier_rows.at[k, 'track_name']} [Corrupt-{k}]"
        if k < 12:
            outlier_rows.at[k, "popularity"] = int(105 + k * 15)  # > 100 outlier popularity
        elif k < 22:
            outlier_rows.at[k, "popularity"] = int(-5 - k)  # < 0 outlier popularity
        elif k < 32:
            outlier_rows.at[k, "streams"] = int(-1000 * (k - 20))  # negative streams
        elif k < 41:
            outlier_rows.at[k, "danceability"] = 1.45 if k % 2 == 0 else -0.25  # out of [0,1]
        else:
            outlier_rows.at[k, "tempo"] = 0.0 if k % 2 == 0 else 440.0  # impossible BPM

    raw_df = pd.concat([df, exact_dup_rows, logical_dup_rows, outlier_rows], ignore_index=True)
    # Shuffle deterministically so edge cases are distributed throughout the file
    raw_df = raw_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    RAW_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(RAW_DATA_PATH, index=False)
    print(f"Generated raw dataset: {RAW_DATA_PATH} ({len(raw_df):,} rows)")
    return raw_df


if __name__ == "__main__":
    generate_spotify_dataset()
