-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- Script: 03_top_artists_and_trends.sql (Oracle 19c / 21c / 23ai)
-- Purpose: Core analytical queries for Top 10 Artists by streams, Genre
--          performance, Yearly audio-feature trends, and CORR() analysis.
-- ============================================================================

-- Q1: Top 10 Artists by Total Streams (with RANK, DENSE_RANK, Share %, and Top Track)
WITH artist_totals AS (
    SELECT
        a.artist_key,
        a.artist_id,
        a.artist_name,
        a.artist_country,
        a.primary_genre,
        COUNT(*) AS track_count,
        SUM(f.streams) AS total_streams,
        ROUND(AVG(f.streams), 2) AS avg_streams_per_track,
        ROUND(AVG(f.popularity), 2) AS avg_popularity,
        ROUND(AVG(f.danceability), 4) AS avg_danceability,
        ROUND(AVG(f.energy), 4) AS avg_energy,
        ROUND(SUM(f.streams) * 100.0 / SUM(SUM(f.streams)) OVER (), 2) AS stream_share_pct
    FROM fact_tracks f
    JOIN dim_artist a ON f.artist_key = a.artist_key
    GROUP BY a.artist_key, a.artist_id, a.artist_name, a.artist_country, a.primary_genre
),
artist_top_track AS (
    SELECT
        artist_key,
        track_name AS top_track_name,
        streams AS top_track_streams,
        ROW_NUMBER() OVER (PARTITION BY artist_key ORDER BY streams DESC, track_id ASC) AS rn
    FROM fact_tracks
)
SELECT
    RANK() OVER (ORDER BY at.total_streams DESC) AS stream_rank,
    DENSE_RANK() OVER (ORDER BY at.total_streams DESC) AS dense_stream_rank,
    at.artist_name,
    at.artist_country,
    at.primary_genre,
    at.track_count,
    at.total_streams,
    at.stream_share_pct,
    at.avg_streams_per_track,
    at.avg_popularity,
    att.top_track_name,
    att.top_track_streams
FROM artist_totals at
JOIN artist_top_track att ON at.artist_key = att.artist_key AND att.rn = 1
ORDER BY at.total_streams DESC
FETCH FIRST 10 ROWS ONLY;

-- Q2: Genre Ranking, Audio DNA & Explicit Share
SELECT
    RANK() OVER (ORDER BY SUM(f.streams) DESC) AS genre_rank,
    g.genre_name AS genre,
    COUNT(*) AS track_count,
    SUM(f.streams) AS total_streams,
    ROUND(SUM(f.streams) * 100.0 / SUM(SUM(f.streams)) OVER (), 2) AS stream_share_pct,
    ROUND(AVG(f.popularity), 2) AS avg_popularity,
    ROUND(AVG(f.danceability), 4) AS avg_danceability,
    ROUND(AVG(f.energy), 4) AS avg_energy,
    ROUND(AVG(f.valence), 4) AS avg_valence,
    ROUND(AVG(f.tempo), 2) AS avg_tempo,
    ROUND(AVG(f.acousticness), 4) AS avg_acousticness,
    ROUND(AVG(f.duration_sec), 2) AS avg_duration_sec,
    ROUND(AVG(f.explicit) * 100.0, 2) AS explicit_share_pct
FROM fact_tracks f
JOIN dim_genre g ON f.genre_key = g.genre_key
GROUP BY g.genre_name
ORDER BY total_streams DESC;

-- Q3: Yearly Audio-Feature Trends (2015-2025) with Year-over-Year Deltas via LAG()
WITH yearly_stats AS (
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
)
SELECT
    release_year,
    track_count,
    total_streams,
    avg_popularity,
    avg_danceability,
    ROUND(avg_danceability - LAG(avg_danceability) OVER (ORDER BY release_year), 4) AS yoy_danceability_delta,
    avg_energy,
    avg_valence,
    avg_loudness,
    avg_duration_sec,
    ROUND(avg_duration_sec - LAG(avg_duration_sec) OVER (ORDER BY release_year), 2) AS yoy_duration_delta_sec
FROM yearly_stats
ORDER BY release_year;

-- Q4: Pearson Correlation Between Audio Features and Popularity (Oracle Native CORR)
SELECT 'loudness' AS feature, ROUND(CORR(loudness, popularity), 4) AS pearson_r FROM fact_tracks
UNION ALL
SELECT 'acousticness', ROUND(CORR(acousticness, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'danceability', ROUND(CORR(danceability, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'energy', ROUND(CORR(energy, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'duration_sec', ROUND(CORR(duration_sec, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'instrumentalness', ROUND(CORR(instrumentalness, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'speechiness', ROUND(CORR(speechiness, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'valence', ROUND(CORR(valence, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'tempo', ROUND(CORR(tempo, popularity), 4) FROM fact_tracks
UNION ALL
SELECT 'liveness', ROUND(CORR(liveness, popularity), 4) FROM fact_tracks
ORDER BY ABS(pearson_r) DESC;

-- Q5: Date Quality Audit Summary (Missing/Partial Release Dates Edge Case)
SELECT
    date_quality_flag,
    COUNT(*) AS track_count,
    SUM(streams) AS total_streams,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS track_share_pct
FROM fact_tracks
GROUP BY date_quality_flag
ORDER BY track_count DESC;
