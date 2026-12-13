"""Automated unit & integration tests for Music Streaming Trends Analysis."""

from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path

import pandas as pd

from src.music_pipeline import (
    classify_popularity_tier,
    deduplicate_tracks,
    parse_release_date,
    run_pipeline,
    validate_and_quarantine,
)
from src.verify_music_analytics import verify_top10_and_correlations

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"


class TestMusicStreamingPipeline(unittest.TestCase):
    """Covers required edge cases, star-schema integrity, SQLite parity, and top-10 verification."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = run_pipeline()
        cls.fact_df = pd.read_csv(PROCESSED_DIR / "fact_tracks.csv")
        cls.dim_artist = pd.read_csv(PROCESSED_DIR / "dim_artist.csv")
        cls.dim_genre = pd.read_csv(PROCESSED_DIR / "dim_genre.csv")
        cls.dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")

    def test_01_release_date_parser_edge_cases(self) -> None:
        """Handles exact, month-only, year-only, missing, and malformed release dates."""
        self.assertEqual(parse_release_date("2023-08-15"), ("2023-08-15", 2023, 8, "Exact"))
        self.assertEqual(parse_release_date("2022-07"), ("2022-07-01", 2022, 7, "Month_Only"))
        self.assertEqual(parse_release_date("2021"), ("2021-01-01", 2021, 1, "Year_Only"))
        self.assertEqual(parse_release_date(""), (None, None, None, "Missing_Date"))
        self.assertEqual(parse_release_date(None), (None, None, None, "Missing_Date"))
        self.assertEqual(parse_release_date("TBD"), (None, None, None, "Invalid_Date"))
        self.assertEqual(parse_release_date("2025-13-45"), (None, None, None, "Invalid_Date"))

    def test_02_outlier_popularity_and_metric_quarantine(self) -> None:
        """Quarantines out-of-range popularity (<0 or >100), negative streams, and invalid audio features."""
        sample = pd.DataFrame([
            {
                "track_id": "t_ok", "track_name": "Good Song", "artist_id": "a1", "artist_name": "Artist 1",
                "artist_country": "US", "album_id": "alb1", "album_name": "Alb", "genre": "Pop",
                "release_date": "2023-01-01", "streams": 500000, "popularity": 75,
                "danceability": 0.7, "energy": 0.8, "valence": 0.6, "tempo": 120.0,
                "acousticness": 0.1, "instrumentalness": 0.0, "liveness": 0.2,
                "speechiness": 0.05, "loudness": -5.0, "duration_ms": 190000,
                "explicit": False, "playlist_adds": 100,
            },
            {
                "track_id": "t_high_pop", "track_name": "Bad Pop", "artist_id": "a1", "artist_name": "Artist 1",
                "artist_country": "US", "album_id": "alb1", "album_name": "Alb", "genre": "Pop",
                "release_date": "2023-01-01", "streams": 500000, "popularity": 150,
                "danceability": 0.7, "energy": 0.8, "valence": 0.6, "tempo": 120.0,
                "acousticness": 0.1, "instrumentalness": 0.0, "liveness": 0.2,
                "speechiness": 0.05, "loudness": -5.0, "duration_ms": 190000,
                "explicit": False, "playlist_adds": 100,
            },
            {
                "track_id": "t_neg_pop", "track_name": "Neg Pop", "artist_id": "a1", "artist_name": "Artist 1",
                "artist_country": "US", "album_id": "alb1", "album_name": "Alb", "genre": "Pop",
                "release_date": "2023-01-01", "streams": 500000, "popularity": -5,
                "danceability": 0.7, "energy": 0.8, "valence": 0.6, "tempo": 120.0,
                "acousticness": 0.1, "instrumentalness": 0.0, "liveness": 0.2,
                "speechiness": 0.05, "loudness": -5.0, "duration_ms": 190000,
                "explicit": False, "playlist_adds": 100,
            },
        ])
        valid, quarantined = validate_and_quarantine(sample)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(quarantined), 2)
        self.assertTrue(all("popularity" in r.lower() for r in quarantined["quarantine_reason"]))

    def test_03_duplicate_track_resolution(self) -> None:
        """Retains highest-stream record across exact, track_id, and logical (track+artist) duplicates."""
        base = {
            "artist_id": "a1", "artist_name": "Aria Vance", "artist_country": "US",
            "album_id": "alb1", "album_name": "Alb", "genre": "Pop", "release_date": "2024-05-01",
            "popularity": 80, "danceability": 0.7, "energy": 0.8, "valence": 0.6, "tempo": 120.0,
            "acousticness": 0.1, "instrumentalness": 0.0, "liveness": 0.2, "speechiness": 0.05,
            "loudness": -5.0, "duration_ms": 190000, "explicit": 0, "playlist_adds": 100,
        }
        df = pd.DataFrame([
            {**base, "track_id": "id1", "track_name": "Midnight Pulse", "streams": 1000000},
            {**base, "track_id": "id1", "track_name": "Midnight Pulse", "streams": 1000000},  # exact dup
            {**base, "track_id": "id1", "track_name": "Midnight Pulse", "streams": 750000},   # track_id dup
            {**base, "track_id": "id2", "track_name": "  midnight pulse ", "streams": 500000},  # logical dup
        ])
        deduped, audit = deduplicate_tracks(df)
        self.assertEqual(len(deduped), 1)
        self.assertEqual(int(deduped.iloc[0]["streams"]), 1000000)
        self.assertEqual(len(audit), 3)

    def test_04_cleaned_dataset_bounds_and_uniqueness(self) -> None:
        """Ensures zero duplicates, valid popularity [0,100], and positive streams in fact_tracks."""
        self.assertEqual(len(self.fact_df), 10000)
        self.assertEqual(self.fact_df["track_id"].nunique(), len(self.fact_df))
        self.assertTrue(((self.fact_df["popularity"] >= 0) & (self.fact_df["popularity"] <= 100)).all())
        self.assertTrue((self.fact_df["streams"] > 0).all())
        self.assertTrue(((self.fact_df["danceability"] >= 0) & (self.fact_df["danceability"] <= 1)).all())

    def test_05_star_schema_referential_integrity(self) -> None:
        """Checks foreign keys from fact_tracks resolve cleanly to dim_artist, dim_genre, dim_date."""
        self.assertTrue(set(self.fact_df["artist_key"]).issubset(set(self.dim_artist["artist_key"])))
        self.assertTrue(set(self.fact_df["genre_key"]).issubset(set(self.dim_genre["genre_key"])))
        self.assertTrue(set(self.fact_df["date_key"]).issubset(set(self.dim_date["date_key"])))
        self.assertIn(-1, set(self.dim_date["date_key"]))

    def test_06_missing_and_partial_dates_audit(self) -> None:
        """Confirms missing/invalid dates are bucketed to date_key=-1 and excluded from yearly trends."""
        missing_rows = self.fact_df[self.fact_df["date_key"] == -1]
        self.assertEqual(len(missing_rows), 40)
        self.assertTrue(missing_rows["release_year"].isna().all())
        yearly = pd.read_csv(PROCESSED_DIR / "yearly_feature_trends.csv")
        self.assertEqual(int(yearly["track_count"].sum()), 10000 - 40)

    def test_07_sqlite_parity_and_views(self) -> None:
        """Confirms 100% parity flags and valid SQLite views."""
        parity = self.payload["parity"]
        self.assertTrue(parity["top10_artists_parity"])
        self.assertTrue(parity["genre_parity"])
        self.assertTrue(parity["yearly_trends_parity"])
        self.assertTrue(parity["correlation_parity"])

        conn = sqlite3.connect(str(PROCESSED_DIR / "music_analytics.db"))
        try:
            top10 = conn.execute("SELECT COUNT(*) FROM vw_top_artists LIMIT 10;").fetchone()[0]
            self.assertGreaterEqual(top10, 10)
        finally:
            conn.close()

    def test_08_independent_top10_artist_verification(self) -> None:
        """Runs independent pure-Python scalar verification of Top 10 artists & correlations."""
        matched, rows = verify_top10_and_correlations()
        self.assertTrue(matched)
        self.assertEqual(len(rows), 10)

    def test_09_dashboard_payload_and_popularity_tiers(self) -> None:
        """Verifies dashboard_payload.json completeness and popularity tier mapping."""
        self.assertEqual(classify_popularity_tier(85), "Viral Hit (80-100)")
        self.assertEqual(classify_popularity_tier(65), "Mainstream (60-79)")
        self.assertEqual(classify_popularity_tier(45), "Rising (40-59)")
        self.assertEqual(classify_popularity_tier(20), "Niche (<40)")
        payload = json.loads((PROCESSED_DIR / "dashboard_payload.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["top_artists"]), 60)
        self.assertEqual(len(payload["genres"]), 8)
        self.assertEqual(len(payload["yearly_trends"]), 11)
        self.assertEqual(len(payload["correlations"]), 10)


if __name__ == "__main__":
    unittest.main()
