-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- Runnable SQLite Verification Suite (sql/sqlite/music_analytics_queries.sql)
-- Usage: sqlite3 data/processed/music_analytics.db < sql/sqlite/music_analytics_queries.sql
-- ============================================================================
.headers on
.mode column

-- 1. Portfolio KPI Summary
SELECT
    COUNT(*) AS clean_tracks,
    COUNT(DISTINCT artist_key) AS unique_artists,
    SUM(streams) AS total_streams,
    ROUND(AVG(popularity), 2) AS avg_popularity,
    ROUND(AVG(danceability), 4) AS avg_danceability,
    ROUND(AVG(duration_sec), 2) AS avg_duration_sec
FROM fact_tracks;

-- 2. Top 10 Artists by Total Streams
SELECT
    stream_rank,
    artist_name,
    artist_country,
    track_count,
    total_streams,
    avg_popularity,
    stream_share_pct
FROM vw_top_artists
LIMIT 10;

-- 3. Genre Performance & Audio Profile
SELECT * FROM vw_genre_performance;

-- 4. Yearly Audio-Feature Trends (2015-2025)
SELECT * FROM vw_yearly_feature_trends;

-- 5. Pearson Correlation with Popularity (SQL Formula Verification)
SELECT
    'loudness' AS feature,
    ROUND((COUNT(*) * SUM(loudness * popularity) - SUM(loudness) * SUM(popularity)) /
          SQRT((COUNT(*) * SUM(loudness * loudness) - SUM(loudness) * SUM(loudness)) *
               (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))), 4) AS pearson_r
FROM fact_tracks
UNION ALL
SELECT
    'acousticness',
    ROUND((COUNT(*) * SUM(acousticness * popularity) - SUM(acousticness) * SUM(popularity)) /
          SQRT((COUNT(*) * SUM(acousticness * acousticness) - SUM(acousticness) * SUM(acousticness)) *
               (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))), 4)
FROM fact_tracks
UNION ALL
SELECT
    'danceability',
    ROUND((COUNT(*) * SUM(danceability * popularity) - SUM(danceability) * SUM(popularity)) /
          SQRT((COUNT(*) * SUM(danceability * danceability) - SUM(danceability) * SUM(danceability)) *
               (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))), 4)
FROM fact_tracks
UNION ALL
SELECT
    'energy',
    ROUND((COUNT(*) * SUM(energy * popularity) - SUM(energy) * SUM(popularity)) /
          SQRT((COUNT(*) * SUM(energy * energy) - SUM(energy) * SUM(energy)) *
               (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))), 4)
FROM fact_tracks
UNION ALL
SELECT
    'duration_sec',
    ROUND((COUNT(*) * SUM(duration_sec * popularity) - SUM(duration_sec) * SUM(popularity)) /
          SQRT((COUNT(*) * SUM(duration_sec * duration_sec) - SUM(duration_sec) * SUM(duration_sec)) *
               (COUNT(*) * SUM(popularity * popularity) - SUM(popularity) * SUM(popularity))), 4)
FROM fact_tracks;
