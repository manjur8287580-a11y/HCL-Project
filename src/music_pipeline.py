"""End-to-end Music Streaming Trends cleaning, Star Schema, SQLite parity, and KPI pipeline.

Processes `data/raw/spotify_tracks_raw.csv`, enforces data-quality rules for:
  - Outlier popularity & corrupted numeric/audio fields (quarantined)
  - Exact and logical duplicate tracks (deduplicated & audited)
  - Missing, partial (YYYY / YYYY-MM), and malformed release dates (normalized/flagged)

Builds Kimball star-schema CSVs, a SQLite analytical database, reconciles Python vs SQLite
100%, and exports `data/processed/dashboard_payload.json` + audit reports.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT_DIR / "data" / "raw" / "spotify_tracks_raw.csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DB_PATH = PROCESSED_DIR / "music_analytics.db"

BOUNDED_UNIT_FEATURES = [
    "danceability",
    "energy",
    "valence",
    "acousticness",
    "instrumentalness",
    "liveness",
    "speechiness",
]

AUDIO_CORR_FEATURES = [
    "danceability",
    "energy",
    "valence",
    "tempo",
    "acousticness",
    "instrumentalness",
    "liveness",
    "speechiness",
    "loudness",
    "duration_sec",
]

DATE_EXACT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
DATE_YEAR_RE = re.compile(r"^\d{4}$")


def parse_release_date(raw_val: Any) -> Tuple[Optional[str], Optional[int], Optional[int], str]:
    """Parse raw release_date into (iso_date, release_year, release_month, quality_flag)."""
    if raw_val is None or (isinstance(raw_val, float) and np.isnan(raw_val)):
        return None, None, None, "Missing_Date"
    text = str(raw_val).strip()
    if text == "" or text.lower() in {"nan", "none", "null", "na", "n/a", "tbd", "unknown"}:
        return None, None, None, "Missing_Date" if text == "" or text.lower() in {"nan", "none", "null"} else "Invalid_Date"

    if DATE_EXACT_RE.match(text):
        ts = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
        if pd.isna(ts) or ts.year < 1900 or ts.year > 2026:
            return None, None, None, "Invalid_Date"
        return ts.strftime("%Y-%m-%d"), int(ts.year), int(ts.month), "Exact"

    if DATE_MONTH_RE.match(text):
        ts = pd.to_datetime(f"{text}-01", format="%Y-%m-%d", errors="coerce")
        if pd.isna(ts) or ts.year < 1900 or ts.year > 2026:
            return None, None, None, "Invalid_Date"
        return ts.strftime("%Y-%m-%d"), int(ts.year), int(ts.month), "Month_Only"

    if DATE_YEAR_RE.match(text):
        yr = int(text)
        if yr < 1900 or yr > 2026:
            return None, None, None, "Invalid_Date"
        return f"{yr:04d}-01-01", yr, 1, "Year_Only"

    return None, None, None, "Invalid_Date"


def classify_popularity_tier(popularity: int) -> str:
    """Bucket 0-100 Spotify popularity into business tiers."""
    if popularity >= 80:
        return "Viral Hit (80-100)"
    if popularity >= 60:
        return "Mainstream (60-79)"
    if popularity >= 40:
        return "Rising (40-59)"
    return "Niche (<40)"


def validate_and_quarantine(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate numeric and audio-feature bounds; quarantine invalid/outlier rows."""
    df = raw_df.copy()
    reasons: List[List[str]] = [[] for _ in range(len(df))]

    # Strip key strings
    for col in ["track_id", "track_name", "artist_id", "artist_name", "artist_country", "album_id", "album_name", "genre"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    pop_num = pd.to_numeric(df["popularity"], errors="coerce")
    streams_num = pd.to_numeric(df["streams"], errors="coerce")
    tempo_num = pd.to_numeric(df["tempo"], errors="coerce")
    loudness_num = pd.to_numeric(df["loudness"], errors="coerce")
    dur_num = pd.to_numeric(df["duration_ms"], errors="coerce")
    adds_num = pd.to_numeric(df["playlist_adds"], errors="coerce")

    unit_cols = {c: pd.to_numeric(df[c], errors="coerce") for c in BOUNDED_UNIT_FEATURES}

    for i in range(len(df)):
        row_reasons = reasons[i]
        if df.at[i, "track_id"] == "" or df.at[i, "track_name"] == "" or df.at[i, "artist_name"] == "":
            row_reasons.append("Missing required identifier (track_id/track_name/artist_name)")

        p = pop_num.iloc[i]
        if pd.isna(p) or p < 0 or p > 100:
            row_reasons.append("Outlier popularity outside [0, 100]")

        s = streams_num.iloc[i]
        if pd.isna(s) or s <= 0:
            row_reasons.append("Invalid non-positive streams")

        t = tempo_num.iloc[i]
        if pd.isna(t) or t <= 0 or t > 300:
            row_reasons.append("Out-of-range tempo BPM (must be in (0, 300])")

        ld = loudness_num.iloc[i]
        if pd.isna(ld) or ld < -60 or ld > 5:
            row_reasons.append("Out-of-range loudness dB (must be in [-60, 5])")

        dm = dur_num.iloc[i]
        if pd.isna(dm) or dm <= 0:
            row_reasons.append("Invalid non-positive duration_ms")

        for feat, series in unit_cols.items():
            val = series.iloc[i]
            if pd.isna(val) or val < 0.0 or val > 1.0:
                row_reasons.append(f"Audio feature '{feat}' outside [0, 1]")
                break

    reason_strs = ["; ".join(r) for r in reasons]
    quarantine_mask = pd.Series([len(r) > 0 for r in reasons], index=df.index)

    quarantined_df = raw_df.loc[quarantine_mask].copy()
    quarantined_df["quarantine_reason"] = [reason_strs[i] for i in df.index[quarantine_mask]]

    valid_df = df.loc[~quarantine_mask].copy().reset_index(drop=True)
    valid_df["popularity"] = pd.to_numeric(valid_df["popularity"]).astype(int)
    valid_df["streams"] = pd.to_numeric(valid_df["streams"]).astype("int64")
    valid_df["duration_ms"] = pd.to_numeric(valid_df["duration_ms"]).astype("int64")
    valid_df["playlist_adds"] = pd.to_numeric(valid_df["playlist_adds"]).fillna(0).astype("int64")
    valid_df["tempo"] = pd.to_numeric(valid_df["tempo"]).astype(float)
    valid_df["loudness"] = pd.to_numeric(valid_df["loudness"]).astype(float)
    for feat in BOUNDED_UNIT_FEATURES:
        valid_df[feat] = pd.to_numeric(valid_df[feat]).astype(float)
    valid_df["explicit"] = valid_df["explicit"].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int)

    return valid_df, quarantined_df


def deduplicate_tracks(valid_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Remove exact row duplicates, track_id collisions, and (track_name, artist_name) duplicates."""
    df = valid_df.copy()
    audit_frames: List[pd.DataFrame] = []

    # 1. Exact duplicate rows
    exact_mask = df.duplicated(keep="first")
    if exact_mask.any():
        dropped = df.loc[exact_mask].copy()
        dropped["dedup_reason"] = "Exact duplicate row"
        audit_frames.append(dropped)
        df = df.loc[~exact_mask].copy()

    # Helper sort columns: prefer highest streams, then non-missing release date, then track_id
    df["_has_date"] = df["release_date"].fillna("").astype(str).str.strip().ne("").astype(int)
    df["_norm_track"] = df["track_name"].str.strip().str.lower()
    df["_norm_artist"] = df["artist_name"].str.strip().str.lower()
    df = df.sort_values(
        by=["streams", "_has_date", "track_id"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    # 2. Duplicate track_id
    id_dup_mask = df.duplicated(subset=["track_id"], keep="first")
    if id_dup_mask.any():
        dropped = df.loc[id_dup_mask].drop(columns=["_has_date", "_norm_track", "_norm_artist"]).copy()
        dropped["dedup_reason"] = "Duplicate track_id (retained highest-stream record)"
        audit_frames.append(dropped)
        df = df.loc[~id_dup_mask].copy()

    # 3. Logical duplicate (normalized track_name + artist_name)
    logical_dup_mask = df.duplicated(subset=["_norm_track", "_norm_artist"], keep="first")
    if logical_dup_mask.any():
        dropped = df.loc[logical_dup_mask].drop(columns=["_has_date", "_norm_track", "_norm_artist"]).copy()
        dropped["dedup_reason"] = "Logical duplicate track_name + artist_name (retained highest-stream record)"
        audit_frames.append(dropped)
        df = df.loc[~logical_dup_mask].copy()

    df = df.drop(columns=["_has_date", "_norm_track", "_norm_artist"]).reset_index(drop=True)
    dedup_audit_df = pd.concat(audit_frames, ignore_index=True) if audit_frames else pd.DataFrame(columns=list(valid_df.columns) + ["dedup_reason"])
    return df, dedup_audit_df


def normalize_dates_and_enrich(clean_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Normalize release dates, assign date_key & quality flags, and compute derived features."""
    df = clean_df.copy()
    parsed = [parse_release_date(v) for v in df["release_date"]]
    df["raw_release_date"] = df["release_date"]
    df["clean_release_date"] = [p[0] for p in parsed]
    df["release_year"] = pd.Series([p[1] for p in parsed], dtype="Int64")
    df["release_month"] = pd.Series([p[2] for p in parsed], dtype="Int64")
    df["date_quality_flag"] = [p[3] for p in parsed]

    date_keys = []
    for iso in df["clean_release_date"]:
        if pd.isna(iso) or iso is None:
            date_keys.append(-1)
        else:
            date_keys.append(int(str(iso).replace("-", "")))
    df["date_key"] = date_keys

    df["duration_sec"] = (df["duration_ms"] / 1000.0).round(2)
    df["duration_min"] = (df["duration_ms"] / 60000.0).round(3)
    df["popularity_tier"] = [classify_popularity_tier(int(p)) for p in df["popularity"]]

    non_exact_mask = df["date_quality_flag"] != "Exact"
    date_audit_df = df.loc[
        non_exact_mask,
        ["track_id", "track_name", "artist_name", "raw_release_date", "clean_release_date", "date_quality_flag", "streams"],
    ].copy()

    return df, date_audit_df


def build_star_schema(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Build Kimball star-schema dimensions (artist, genre, date) and fact_tracks table."""
    # dim_artist: primary genre per artist = mode (tie-break alphabetically)
    artist_genre_counts = (
        df.groupby(["artist_id", "artist_name", "artist_country", "genre"], as_index=False)["track_id"]
        .count()
        .sort_values(by=["artist_id", "track_id", "genre"], ascending=[True, False, True])
    )
    dim_artist = (
        artist_genre_counts.drop_duplicates(subset=["artist_id"], keep="first")
        .rename(columns={"genre": "primary_genre"})
        .drop(columns=["track_id"])
        .sort_values("artist_name")
        .reset_index(drop=True)
    )
    dim_artist.insert(0, "artist_key", range(1, len(dim_artist) + 1))

    # dim_genre
    genres = sorted(df["genre"].unique().tolist())
    dim_genre = pd.DataFrame({
        "genre_key": range(1, len(genres) + 1),
        "genre_name": genres,
    })

    # dim_date (include -1 sentinel for Missing/Invalid dates)
    valid_dates = (
        df.loc[df["date_key"] != -1, ["date_key", "clean_release_date", "release_year", "release_month"]]
        .drop_duplicates(subset=["date_key"])
        .sort_values("date_key")
        .copy()
    )
    month_names = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
                   7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}
    valid_dates["release_quarter"] = ["Q" + str((int(m) - 1) // 3 + 1) for m in valid_dates["release_month"]]
    valid_dates["month_name"] = [month_names[int(m)] for m in valid_dates["release_month"]]
    valid_dates["release_decade"] = [f"{(int(y) // 10) * 10}s" for y in valid_dates["release_year"]]
    valid_dates = valid_dates.rename(columns={"clean_release_date": "release_date"})

    unknown_date_row = pd.DataFrame([{
        "date_key": -1,
        "release_date": None,
        "release_year": pd.NA,
        "release_month": pd.NA,
        "release_quarter": "Unknown",
        "month_name": "Unknown",
        "release_decade": "Unknown",
    }])
    dim_date = pd.concat([unknown_date_row, valid_dates], ignore_index=True)

    # Map surrogate keys into fact_tracks
    artist_map = dict(zip(dim_artist["artist_id"], dim_artist["artist_key"]))
    genre_map = dict(zip(dim_genre["genre_name"], dim_genre["genre_key"]))

    fact = df.copy()
    fact["artist_key"] = fact["artist_id"].map(artist_map)
    fact["genre_key"] = fact["genre"].map(genre_map)
    fact = fact.sort_values(by=["streams", "track_id"], ascending=[False, True]).reset_index(drop=True)
    fact.insert(0, "track_key", range(1, len(fact) + 1))

    fact_cols = [
        "track_key", "track_id", "track_name", "album_id", "album_name",
        "artist_key", "genre_key", "date_key", "date_quality_flag",
        "release_year", "streams", "popularity", "popularity_tier",
        "danceability", "energy", "valence", "tempo", "acousticness",
        "instrumentalness", "liveness", "speechiness", "loudness",
        "duration_ms", "duration_sec", "duration_min", "explicit", "playlist_adds",
    ]
    fact_tracks = fact[fact_cols].copy()

    return {
        "dim_artist": dim_artist,
        "dim_genre": dim_genre,
        "dim_date": dim_date,
        "fact_tracks": fact_tracks,
        "enriched_flat": fact,
    }


def compute_analytical_summaries(enriched_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Compute top-artist rankings, genre summaries, yearly trends, and feature-popularity correlations."""
    total_streams_all = int(enriched_df["streams"].sum())

    # 1. Artist summary (ranked by total streams)
    # Identify each artist's top track first
    top_track_per_artist = (
        enriched_df.sort_values(by=["streams", "track_id"], ascending=[False, True])
        .drop_duplicates(subset=["artist_key"], keep="first")[
            ["artist_key", "track_name", "streams"]
        ]
        .rename(columns={"track_name": "top_track_name", "streams": "top_track_streams"})
    )

    artist_agg = (
        enriched_df.groupby(["artist_key", "artist_id", "artist_name", "artist_country"], as_index=False)
        .agg(
            track_count=("track_id", "count"),
            total_streams=("streams", "sum"),
            avg_streams_per_track=("streams", "mean"),
            avg_popularity=("popularity", "mean"),
            max_popularity=("popularity", "max"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_valence=("valence", "mean"),
            total_playlist_adds=("playlist_adds", "sum"),
        )
        .merge(top_track_per_artist, on="artist_key", how="left")
        .sort_values(by=["total_streams", "artist_name"], ascending=[False, True])
        .reset_index(drop=True)
    )
    artist_agg.insert(0, "stream_rank", range(1, len(artist_agg) + 1))
    artist_agg["stream_share_pct"] = (artist_agg["total_streams"] / total_streams_all * 100.0).round(2)
    for col in ["avg_streams_per_track", "avg_popularity", "avg_danceability", "avg_energy", "avg_valence"]:
        decimals = 2 if col in {"avg_streams_per_track", "avg_popularity"} else 4
        artist_agg[col] = artist_agg[col].round(decimals)

    # 2. Genre summary
    genre_agg = (
        enriched_df.groupby(["genre_key", "genre"], as_index=False)
        .agg(
            track_count=("track_id", "count"),
            total_streams=("streams", "sum"),
            avg_streams=("streams", "mean"),
            avg_popularity=("popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_speechiness=("speechiness", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_duration_sec=("duration_sec", "mean"),
            explicit_share_pct=("explicit", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values(by=["total_streams", "genre"], ascending=[False, True])
        .reset_index(drop=True)
    )
    genre_agg.insert(0, "genre_rank", range(1, len(genre_agg) + 1))
    genre_agg["stream_share_pct"] = (genre_agg["total_streams"] / total_streams_all * 100.0).round(2)
    for col in genre_agg.columns:
        if col.startswith("avg_") or col == "explicit_share_pct":
            decimals = 2 if col in {"avg_streams", "avg_popularity", "avg_tempo", "avg_loudness", "avg_duration_sec", "explicit_share_pct"} else 4
            genre_agg[col] = genre_agg[col].round(decimals)

    # 3. Yearly feature trends (exclude Unknown / Missing dates where release_year is NA)
    dated_df = enriched_df.dropna(subset=["release_year"]).copy()
    dated_df["release_year"] = dated_df["release_year"].astype(int)
    yearly_agg = (
        dated_df.groupby("release_year", as_index=False)
        .agg(
            track_count=("track_id", "count"),
            total_streams=("streams", "sum"),
            avg_popularity=("popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_instrumentalness=("instrumentalness", "mean"),
            avg_speechiness=("speechiness", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_duration_sec=("duration_sec", "mean"),
        )
        .sort_values("release_year")
        .reset_index(drop=True)
    )
    for col in yearly_agg.columns:
        if col.startswith("avg_"):
            decimals = 2 if col in {"avg_popularity", "avg_tempo", "avg_loudness", "avg_duration_sec"} else 4
            yearly_agg[col] = yearly_agg[col].round(decimals)

    # 4. Feature-popularity correlations (Pearson + Spearman)
    corr_rows = []
    pop_vals = enriched_df["popularity"].to_numpy(dtype=float)
    for feat in AUDIO_CORR_FEATURES:
        feat_vals = enriched_df[feat].to_numpy(dtype=float)
        pearson_r, pearson_p = stats.pearsonr(feat_vals, pop_vals)
        spearman_rho, spearman_p = stats.spearmanr(feat_vals, pop_vals)
        abs_r = abs(pearson_r)
        if abs_r >= 0.30:
            strength = "Moderate-to-Strong"
        elif abs_r >= 0.15:
            strength = "Moderate"
        elif abs_r >= 0.05:
            strength = "Weak"
        else:
            strength = "Negligible"
        corr_rows.append({
            "feature": feat,
            "pearson_r": round(float(pearson_r), 4),
            "pearson_p_value": float(f"{pearson_p:.4e}"),
            "spearman_rho": round(float(spearman_rho), 4),
            "spearman_p_value": float(f"{spearman_p:.4e}"),
            "direction": "Positive" if pearson_r >= 0 else "Negative",
            "strength": strength,
            "abs_pearson_r": round(abs_r, 4),
        })
    corr_df = (
        pd.DataFrame(corr_rows)
        .sort_values("abs_pearson_r", ascending=False)
        .drop(columns=["abs_pearson_r"])
        .reset_index(drop=True)
    )

    return {
        "top_artists_summary": artist_agg,
        "genre_summary": genre_agg,
        "yearly_feature_trends": yearly_agg,
        "feature_popularity_correlations": corr_df,
    }


def build_sqlite_and_verify(
    star: Dict[str, pd.DataFrame],
    summaries: Dict[str, pd.DataFrame],
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    """Load star schema into SQLite and verify 100% parity on top artists, genres, trends, and correlations."""
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        star["dim_artist"].to_sql("dim_artist", conn, index=False, if_exists="replace")
        star["dim_genre"].to_sql("dim_genre", conn, index=False, if_exists="replace")
        star["dim_date"].to_sql("dim_date", conn, index=False, if_exists="replace")
        star["fact_tracks"].to_sql("fact_tracks", conn, index=False, if_exists="replace")

        conn.executescript("""
            CREATE INDEX idx_fact_artist ON fact_tracks(artist_key);
            CREATE INDEX idx_fact_genre ON fact_tracks(genre_key);
            CREATE INDEX idx_fact_date ON fact_tracks(date_key);
            CREATE INDEX idx_fact_year ON fact_tracks(release_year);

            CREATE VIEW vw_top_artists AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY SUM(f.streams) DESC, a.artist_name ASC) AS stream_rank,
                a.artist_id,
                a.artist_name,
                a.artist_country,
                COUNT(*) AS track_count,
                SUM(f.streams) AS total_streams,
                ROUND(AVG(f.popularity), 2) AS avg_popularity,
                ROUND(SUM(f.streams) * 100.0 / (SELECT SUM(streams) FROM fact_tracks), 2) AS stream_share_pct
            FROM fact_tracks f
            JOIN dim_artist a ON f.artist_key = a.artist_key
            GROUP BY a.artist_key, a.artist_id, a.artist_name, a.artist_country;

            CREATE VIEW vw_genre_performance AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY SUM(f.streams) DESC, g.genre_name ASC) AS genre_rank,
                g.genre_name AS genre,
                COUNT(*) AS track_count,
                SUM(f.streams) AS total_streams,
                ROUND(AVG(f.popularity), 2) AS avg_popularity,
                ROUND(AVG(f.danceability), 4) AS avg_danceability,
                ROUND(AVG(f.energy), 4) AS avg_energy,
                ROUND(AVG(f.valence), 4) AS avg_valence
            FROM fact_tracks f
            JOIN dim_genre g ON f.genre_key = g.genre_key
            GROUP BY g.genre_key, g.genre_name;

            CREATE VIEW vw_yearly_feature_trends AS
            SELECT
                d.release_year,
                COUNT(*) AS track_count,
                SUM(f.streams) AS total_streams,
                ROUND(AVG(f.popularity), 2) AS avg_popularity,
                ROUND(AVG(f.danceability), 4) AS avg_danceability,
                ROUND(AVG(f.energy), 4) AS avg_energy,
                ROUND(AVG(f.valence), 4) AS avg_valence,
                ROUND(AVG(f.tempo), 2) AS avg_tempo,
                ROUND(AVG(f.acousticness), 4) AS avg_acousticness,
                ROUND(AVG(f.loudness), 2) AS avg_loudness,
                ROUND(AVG(f.duration_sec), 2) AS avg_duration_sec
            FROM fact_tracks f
            JOIN dim_date d ON f.date_key = d.date_key
            WHERE d.release_year IS NOT NULL
            GROUP BY d.release_year
            ORDER BY d.release_year;
        """)

        # Parity check 1: Top 10 Artists by Streams
        sql_top10 = pd.read_sql_query("SELECT * FROM vw_top_artists LIMIT 10;", conn)
        py_top10 = summaries["top_artists_summary"].head(10).reset_index(drop=True)
        top10_match = (
            list(sql_top10["artist_name"]) == list(py_top10["artist_name"])
            and list(sql_top10["total_streams"].astype("int64")) == list(py_top10["total_streams"].astype("int64"))
            and list(sql_top10["track_count"].astype("int64")) == list(py_top10["track_count"].astype("int64"))
        )

        # Parity check 2: Genre totals & avg popularity
        sql_genres = pd.read_sql_query("SELECT * FROM vw_genre_performance;", conn)
        py_genres = summaries["genre_summary"].reset_index(drop=True)
        genre_match = (
            list(sql_genres["genre"]) == list(py_genres["genre"])
            and list(sql_genres["total_streams"].astype("int64")) == list(py_genres["total_streams"].astype("int64"))
            and np.allclose(sql_genres["avg_popularity"], py_genres["avg_popularity"], atol=0.02)
        )

        # Parity check 3: Yearly feature trends
        sql_years = pd.read_sql_query("SELECT * FROM vw_yearly_feature_trends;", conn)
        py_years = summaries["yearly_feature_trends"].reset_index(drop=True)
        yearly_match = (
            list(sql_years["release_year"].astype(int)) == list(py_years["release_year"].astype(int))
            and list(sql_years["total_streams"].astype("int64")) == list(py_years["total_streams"].astype("int64"))
            and np.allclose(sql_years["avg_danceability"], py_years["avg_danceability"], atol=0.0002)
        )

        # Parity check 4: SQL Pearson correlation formula vs SciPy Pearson r
        sql_corr_dance = pd.read_sql_query("""
            SELECT
                (COUNT(*) * SUM(danceability * popularity) - SUM(danceability) * SUM(popularity)) /
                SQRT(
                    (COUNT(*) * SUM(danceability * danceability) - SUM(danceability) * SUM(danceability)) *
                    (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))
                ) AS pearson_r
            FROM fact_tracks;
        """, conn).iloc[0]["pearson_r"]
        py_corr_dance = float(
            summaries["feature_popularity_correlations"]
            .loc[summaries["feature_popularity_correlations"]["feature"] == "danceability", "pearson_r"]
            .iloc[0]
        )
        corr_match = abs(float(sql_corr_dance) - py_corr_dance) < 0.0005

        total_streams_sql = int(pd.read_sql_query("SELECT SUM(streams) AS s FROM fact_tracks;", conn).iloc[0]["s"])
        total_tracks_sql = int(pd.read_sql_query("SELECT COUNT(*) AS c FROM fact_tracks;", conn).iloc[0]["c"])
    finally:
        conn.close()

    return {
        "top10_artists_parity": bool(top10_match),
        "genre_parity": bool(genre_match),
        "yearly_trends_parity": bool(yearly_match),
        "correlation_parity": bool(corr_match),
        "sql_total_streams": total_streams_sql,
        "sql_total_tracks": total_tracks_sql,
    }


def build_dashboard_payload(
    raw_count: int,
    quarantined_df: pd.DataFrame,
    dedup_audit_df: pd.DataFrame,
    date_audit_df: pd.DataFrame,
    star: Dict[str, pd.DataFrame],
    summaries: Dict[str, pd.DataFrame],
    parity: Dict[str, Any],
) -> Dict[str, Any]:
    """Create compact JSON payload powering both docs/index.html and streamlit_app.py."""
    fact = star["enriched_flat"]

    tier_order = ["Viral Hit (80-100)", "Mainstream (60-79)", "Rising (40-59)", "Niche (<40)"]
    tier_summary = (
        fact.groupby("popularity_tier", as_index=False)
        .agg(
            track_count=("track_id", "count"),
            total_streams=("streams", "sum"),
            avg_popularity=("popularity", "mean"),
        )
    )
    tier_summary["tier_order"] = tier_summary["popularity_tier"].apply(lambda x: tier_order.index(x) if x in tier_order else 99)
    tier_summary = tier_summary.sort_values("tier_order").drop(columns=["tier_order"]).reset_index(drop=True)
    tier_summary["avg_popularity"] = tier_summary["avg_popularity"].round(2)

    explicit_summary = (
        fact.groupby("explicit", as_index=False)
        .agg(
            track_count=("track_id", "count"),
            total_streams=("streams", "sum"),
            avg_streams=("streams", "mean"),
            avg_popularity=("popularity", "mean"),
        )
    )
    explicit_summary["label"] = explicit_summary["explicit"].map({1: "Explicit", 0: "Clean"})
    explicit_summary["avg_streams"] = explicit_summary["avg_streams"].round(0).astype("int64")
    explicit_summary["avg_popularity"] = explicit_summary["avg_popularity"].round(2)

    # Compact track-level slice for interactive cross-filtering in static HTML dashboard
    # Include all tracks with only lightweight columns needed for client-side slicers & drilldown
    track_records_cols = [
        "track_id", "track_name", "artist_name", "artist_country", "genre",
        "release_year", "date_quality_flag", "streams", "popularity", "popularity_tier",
        "danceability", "energy", "valence", "tempo", "acousticness",
        "instrumentalness", "speechiness", "loudness", "duration_sec", "explicit",
    ]
    tracks_compact = fact[track_records_cols].copy()
    tracks_compact["release_year"] = tracks_compact["release_year"].astype("object").where(tracks_compact["release_year"].notna(), None)

    date_flag_counts = fact["date_quality_flag"].value_counts().to_dict()

    payload = {
        "kpis": {
            "raw_rows": int(raw_count),
            "quarantined_rows": int(len(quarantined_df)),
            "deduplicated_rows": int(len(dedup_audit_df)),
            "clean_tracks": int(len(fact)),
            "unique_artists": int(fact["artist_key"].nunique()),
            "unique_genres": int(fact["genre_key"].nunique()),
            "total_streams": int(fact["streams"].sum()),
            "avg_popularity": round(float(fact["popularity"].mean()), 2),
            "avg_danceability": round(float(fact["danceability"].mean()), 4),
            "avg_energy": round(float(fact["energy"].mean()), 4),
            "avg_duration_sec": round(float(fact["duration_sec"].mean()), 2),
            "explicit_pct": round(float(fact["explicit"].mean() * 100.0), 2),
            "missing_or_invalid_dates": int(date_flag_counts.get("Missing_Date", 0) + date_flag_counts.get("Invalid_Date", 0)),
            "partial_dates_normalized": int(date_flag_counts.get("Year_Only", 0) + date_flag_counts.get("Month_Only", 0)),
        },
        "parity": parity,
        "date_quality_breakdown": {str(k): int(v) for k, v in date_flag_counts.items()},
        "top_artists": summaries["top_artists_summary"].to_dict(orient="records"),
        "genres": summaries["genre_summary"].to_dict(orient="records"),
        "yearly_trends": summaries["yearly_feature_trends"].to_dict(orient="records"),
        "correlations": summaries["feature_popularity_correlations"].to_dict(orient="records"),
        "popularity_tiers": tier_summary.to_dict(orient="records"),
        "explicit_comparison": explicit_summary.to_dict(orient="records"),
        "tracks": tracks_compact.to_dict(orient="records"),
    }
    return payload


def run_pipeline(raw_path: Path = RAW_PATH) -> Dict[str, Any]:
    """Execute full cleaning, modeling, SQLite parity, and export pipeline."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_path, dtype={"release_date": str}, keep_default_na=False)
    valid_df, quarantined_df = validate_and_quarantine(raw_df)
    dedup_df, dedup_audit_df = deduplicate_tracks(valid_df)
    enriched_df, date_audit_df = normalize_dates_and_enrich(dedup_df)

    star = build_star_schema(enriched_df)
    summaries = compute_analytical_summaries(star["enriched_flat"])
    parity = build_sqlite_and_verify(star, summaries, DB_PATH)

    # Assert 100% Python vs SQL parity
    if not all([parity["top10_artists_parity"], parity["genre_parity"], parity["yearly_trends_parity"], parity["correlation_parity"]]):
        raise AssertionError(f"SQLite parity check failed: {parity}")

    # Save Star Schema CSVs
    star["dim_artist"].to_csv(PROCESSED_DIR / "dim_artist.csv", index=False)
    star["dim_genre"].to_csv(PROCESSED_DIR / "dim_genre.csv", index=False)
    star["dim_date"].to_csv(PROCESSED_DIR / "dim_date.csv", index=False)
    star["fact_tracks"].to_csv(PROCESSED_DIR / "fact_tracks.csv", index=False)

    # Save Analytical Summary CSVs
    summaries["top_artists_summary"].to_csv(PROCESSED_DIR / "top_artists_summary.csv", index=False)
    summaries["genre_summary"].to_csv(PROCESSED_DIR / "genre_summary.csv", index=False)
    summaries["yearly_feature_trends"].to_csv(PROCESSED_DIR / "yearly_feature_trends.csv", index=False)
    summaries["feature_popularity_correlations"].to_csv(PROCESSED_DIR / "feature_popularity_correlations.csv", index=False)

    # Save Audit CSVs
    quarantined_df.to_csv(REPORTS_DIR / "quarantined_raw_rows.csv", index=False)
    dedup_audit_df.to_csv(REPORTS_DIR / "deduplication_audit.csv", index=False)
    date_audit_df.to_csv(REPORTS_DIR / "release_date_audit.csv", index=False)

    payload = build_dashboard_payload(
        raw_count=len(raw_df),
        quarantined_df=quarantined_df,
        dedup_audit_df=dedup_audit_df,
        date_audit_df=date_audit_df,
        star=star,
        summaries=summaries,
        parity=parity,
    )
    with open(PROCESSED_DIR / "dashboard_payload.json", "w", encoding="utf-8") as fh:
        json.dump(payload, fh)

    print(
        f"Pipeline complete: {len(raw_df):,} raw -> {len(quarantined_df):,} quarantined, "
        f"{len(dedup_audit_df):,} deduplicated -> {len(star['fact_tracks']):,} clean tracks | "
        f"Total Streams: {payload['kpis']['total_streams']:,} | Parity: {parity}"
    )
    return payload


if __name__ == "__main__":
    run_pipeline()
