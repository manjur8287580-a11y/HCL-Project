# Demo Video Script (2–3 Minute Walkthrough)

1. **Hook & Problem Statement (0:00 – 0:25)**
   - Introduce Project 23: **Music Streaming Trends Analysis** (Spotify tracks dataset, 2015–2025).
   - Highlight the three core data-quality challenges solved: duplicate tracks, missing/malformed release dates, and outlier popularity scores.

2. **Data Cleaning & Star Schema Pipeline (0:25 – 0:55)**
   - Show `src/music_pipeline.py` processing `10,095` raw rows -> quarantining `50` outlier/corrupt rows, deduplicating `45` exact/logical duplicates -> `10,000` clean tracks (`226.57B` total streams).
   - Display `docs/STAR_SCHEMA.md` (`fact_tracks`, `dim_artist`, `dim_genre`, `dim_date` with `-1` Unknown sentinel).

3. **Oracle SQL & Independent Verification (0:55 – 1:30)**
   - Walk through `sql/oracle/03_top_artists_and_trends.sql` (`RANK()`, `LAG()`, `CORR()`).
   - Run `sqlite3 data/processed/music_analytics.db < sql/sqlite/music_analytics_queries.sql` and `python3 -m src.verify_music_analytics` showing `10/10` Top Artists and `5/5` correlations match 100%, plus `9/9` passing `unittest` cases.

4. **Interactive Dashboard Walkthrough (1:30 – 2:30)**
   - Open `docs/index.html` (or deployed URL / Streamlit app).
   - Demonstrate interactive slicers (**Genre**, **Release Year Range**, **Popularity Tier**, **Explicit Filter**), KPI cards updating live, Top 10 Artists drill-down, 2015–2025 audio-feature trend lines (duration compression from `207.7s` to `174.8s`), and feature-vs-popularity scatter & correlation charts (`loudness r=+0.553`, `danceability r=+0.509`, `acousticness r=-0.528`).
