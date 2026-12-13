-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- Script: 04_views_and_kpi_summary.sql (Oracle 19c / 21c / 23ai)
-- Purpose: Reporting views for Power BI DirectQuery / Import connectivity.
-- ============================================================================

CREATE OR REPLACE VIEW vw_music_kpi_overview AS
SELECT
    COUNT(*) AS total_clean_tracks,
    COUNT(DISTINCT artist_key) AS total_artists,
    COUNT(DISTINCT genre_key) AS total_genres,
    SUM(streams) AS total_streams,
    ROUND(AVG(popularity), 2) AS avg_popularity,
    ROUND(AVG(danceability), 4) AS avg_danceability,
    ROUND(AVG(energy), 4) AS avg_energy,
    ROUND(AVG(duration_sec), 2) AS avg_duration_sec,
    ROUND(AVG(explicit) * 100.0, 2) AS explicit_pct
FROM fact_tracks;

CREATE OR REPLACE VIEW vw_top_artists_leaderboard AS
SELECT
    RANK() OVER (ORDER BY SUM(f.streams) DESC) AS stream_rank,
    a.artist_key,
    a.artist_id,
    a.artist_name,
    a.artist_country,
    a.primary_genre,
    COUNT(*) AS track_count,
    SUM(f.streams) AS total_streams,
    ROUND(AVG(f.streams), 2) AS avg_streams_per_track,
    ROUND(AVG(f.popularity), 2) AS avg_popularity,
    ROUND(SUM(f.streams) * 100.0 / SUM(SUM(f.streams)) OVER (), 2) AS stream_share_pct
FROM fact_tracks f
JOIN dim_artist a ON f.artist_key = a.artist_key
GROUP BY a.artist_key, a.artist_id, a.artist_name, a.artist_country, a.primary_genre;

CREATE OR REPLACE VIEW vw_genre_audio_dna AS
SELECT
    RANK() OVER (ORDER BY SUM(f.streams) DESC) AS genre_rank,
    g.genre_key,
    g.genre_name AS genre,
    COUNT(*) AS track_count,
    SUM(f.streams) AS total_streams,
    ROUND(AVG(f.popularity), 2) AS avg_popularity,
    ROUND(AVG(f.danceability), 4) AS avg_danceability,
    ROUND(AVG(f.energy), 4) AS avg_energy,
    ROUND(AVG(f.valence), 4) AS avg_valence,
    ROUND(AVG(f.tempo), 2) AS avg_tempo,
    ROUND(AVG(f.acousticness), 4) AS avg_acousticness,
    ROUND(AVG(f.duration_sec), 2) AS avg_duration_sec
FROM fact_tracks f
JOIN dim_genre g ON f.genre_key = g.genre_key
GROUP BY g.genre_key, g.genre_name;

CREATE OR REPLACE VIEW vw_yearly_audio_trends AS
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
GROUP BY d.release_year;
