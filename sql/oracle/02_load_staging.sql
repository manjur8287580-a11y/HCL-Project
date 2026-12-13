-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- Script: 02_load_staging.sql (Oracle 19c / 21c / 23ai)
-- Purpose: Quarantine outlier/invalid raw rows, deduplicate tracks, normalize
--          partial/missing release dates, and populate Star Schema tables.
-- ============================================================================

-- 1. Quarantine out-of-range popularity, negative streams, and invalid audio metrics
INSERT INTO stg_spotify_tracks_quarantine (
    track_id, track_name, artist_name, release_date,
    streams, popularity, danceability, tempo, quarantine_reason
)
SELECT
    track_id,
    track_name,
    artist_name,
    release_date,
    streams,
    popularity,
    danceability,
    tempo,
    CASE
        WHEN popularity IS NULL OR popularity < 0 OR popularity > 100
            THEN 'Outlier popularity outside [0, 100]'
        WHEN streams IS NULL OR streams <= 0
            THEN 'Invalid non-positive streams'
        WHEN tempo IS NULL OR tempo <= 0 OR tempo > 300
            THEN 'Out-of-range tempo BPM'
        WHEN duration_ms IS NULL OR duration_ms <= 0
            THEN 'Invalid non-positive duration_ms'
        WHEN danceability NOT BETWEEN 0 AND 1
          OR energy NOT BETWEEN 0 AND 1
          OR valence NOT BETWEEN 0 AND 1
          OR acousticness NOT BETWEEN 0 AND 1
          OR instrumentalness NOT BETWEEN 0 AND 1
          OR liveness NOT BETWEEN 0 AND 1
          OR speechiness NOT BETWEEN 0 AND 1
            THEN 'Audio feature outside [0, 1]'
        ELSE 'Out-of-range loudness dB'
    END AS quarantine_reason
FROM stg_spotify_tracks_raw
WHERE popularity IS NULL OR popularity < 0 OR popularity > 100
   OR streams IS NULL OR streams <= 0
   OR tempo IS NULL OR tempo <= 0 OR tempo > 300
   OR duration_ms IS NULL OR duration_ms <= 0
   OR loudness IS NULL OR loudness < -60 OR loudness > 5
   OR danceability NOT BETWEEN 0 AND 1
   OR energy NOT BETWEEN 0 AND 1
   OR valence NOT BETWEEN 0 AND 1
   OR acousticness NOT BETWEEN 0 AND 1
   OR instrumentalness NOT BETWEEN 0 AND 1
   OR liveness NOT BETWEEN 0 AND 1
   OR speechiness NOT BETWEEN 0 AND 1;

-- 2. Deduplicated & Date-Normalized Clean CTE Materialization via MERGE
-- Insert sentinel Unknown Date (-1)
MERGE INTO dim_date d
USING (SELECT -1 AS date_key FROM dual) src
ON (d.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, release_date, release_year, release_month, release_quarter, month_name, release_decade)
    VALUES (-1, NULL, NULL, NULL, 'Unknown', 'Unknown', 'Unknown');

-- Populate dim_genre
MERGE INTO dim_genre g
USING (
    SELECT
        ROW_NUMBER() OVER (ORDER BY genre_name) AS genre_key,
        genre_name
    FROM (
        SELECT DISTINCT TRIM(genre) AS genre_name
        FROM stg_spotify_tracks_raw
        WHERE popularity BETWEEN 0 AND 100 AND streams > 0
    )
) src
ON (g.genre_name = src.genre_name)
WHEN NOT MATCHED THEN
    INSERT (genre_key, genre_name)
    VALUES (src.genre_key, src.genre_name);

-- Populate dim_artist (mode primary_genre per artist)
MERGE INTO dim_artist a
USING (
    WITH ranked_genres AS (
        SELECT
            TRIM(artist_id) AS artist_id,
            TRIM(artist_name) AS artist_name,
            TRIM(artist_country) AS artist_country,
            TRIM(genre) AS genre,
            COUNT(*) AS cnt,
            ROW_NUMBER() OVER (PARTITION BY TRIM(artist_id) ORDER BY COUNT(*) DESC, TRIM(genre) ASC) AS rn
        FROM stg_spotify_tracks_raw
        WHERE popularity BETWEEN 0 AND 100 AND streams > 0
        GROUP BY TRIM(artist_id), TRIM(artist_name), TRIM(artist_country), TRIM(genre)
    )
    SELECT
        ROW_NUMBER() OVER (ORDER BY artist_name) AS artist_key,
        artist_id,
        artist_name,
        artist_country,
        genre AS primary_genre
    FROM ranked_genres
    WHERE rn = 1
) src
ON (a.artist_id = src.artist_id)
WHEN NOT MATCHED THEN
    INSERT (artist_key, artist_id, artist_name, artist_country, primary_genre)
    VALUES (src.artist_key, src.artist_id, src.artist_name, src.artist_country, src.primary_genre);

-- Populate dim_date from valid / partial release dates
MERGE INTO dim_date d
USING (
    WITH parsed_dates AS (
        SELECT DISTINCT
            CASE
                WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}-\d{2}-\d{2}$')
                    THEN TO_DATE(TRIM(release_date) DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}-\d{2}$')
                    THEN TO_DATE(TRIM(release_date) || '-01' DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}$')
                    THEN TO_DATE(TRIM(release_date) || '-01-01' DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
                ELSE NULL
            END AS clean_dt
        FROM stg_spotify_tracks_raw
        WHERE popularity BETWEEN 0 AND 100 AND streams > 0
    )
    SELECT
        TO_NUMBER(TO_CHAR(clean_dt, 'YYYYMMDD')) AS date_key,
        clean_dt AS release_date,
        EXTRACT(YEAR FROM clean_dt) AS release_year,
        EXTRACT(MONTH FROM clean_dt) AS release_month,
        'Q' || TO_CHAR(clean_dt, 'Q') AS release_quarter,
        TO_CHAR(clean_dt, 'Mon', 'NLS_DATE_LANGUAGE=ENGLISH') AS month_name,
        TO_CHAR(FLOOR(EXTRACT(YEAR FROM clean_dt) / 10) * 10) || 's' AS release_decade
    FROM parsed_dates
    WHERE clean_dt IS NOT NULL
      AND EXTRACT(YEAR FROM clean_dt) BETWEEN 1900 AND 2026
) src
ON (d.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, release_date, release_year, release_month, release_quarter, month_name, release_decade)
    VALUES (src.date_key, src.release_date, src.release_year, src.release_month, src.release_quarter, src.month_name, src.release_decade);

-- Populate fact_tracks with deduplication (keep highest streams per track_id and normalized track+artist)
INSERT INTO fact_tracks (
    track_key, track_id, track_name, album_id, album_name,
    artist_key, genre_key, date_key, date_quality_flag, release_year,
    streams, popularity, popularity_tier, danceability, energy, valence,
    tempo, acousticness, instrumentalness, liveness, speechiness,
    loudness, duration_ms, duration_sec, duration_min, explicit, playlist_adds
)
WITH valid_rows AS (
    SELECT
        TRIM(track_id) AS track_id,
        TRIM(track_name) AS track_name,
        TRIM(artist_id) AS artist_id,
        TRIM(artist_name) AS artist_name,
        TRIM(album_id) AS album_id,
        TRIM(album_name) AS album_name,
        TRIM(genre) AS genre,
        TRIM(release_date) AS raw_release_date,
        CASE
            WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}-\d{2}-\d{2}$')
                THEN TO_DATE(TRIM(release_date) DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
            WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}-\d{2}$')
                THEN TO_DATE(TRIM(release_date) || '-01' DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
            WHEN REGEXP_LIKE(TRIM(release_date), '^\d{4}$')
                THEN TO_DATE(TRIM(release_date) || '-01-01' DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD')
            ELSE NULL
        END AS clean_dt,
        streams, popularity, danceability, energy, valence, tempo,
        acousticness, instrumentalness, liveness, speechiness, loudness,
        duration_ms, explicit_flag, playlist_adds
    FROM stg_spotify_tracks_raw
    WHERE popularity BETWEEN 0 AND 100
      AND streams > 0
      AND tempo > 0 AND tempo <= 300
      AND duration_ms > 0
      AND loudness BETWEEN -60 AND 5
      AND danceability BETWEEN 0 AND 1
      AND energy BETWEEN 0 AND 1
      AND valence BETWEEN 0 AND 1
      AND acousticness BETWEEN 0 AND 1
      AND instrumentalness BETWEEN 0 AND 1
      AND liveness BETWEEN 0 AND 1
      AND speechiness BETWEEN 0 AND 1
),
dedup_id AS (
    SELECT v.*,
           ROW_NUMBER() OVER (
               PARTITION BY track_id
               ORDER BY streams DESC, CASE WHEN clean_dt IS NOT NULL THEN 1 ELSE 0 END DESC, track_id ASC
           ) AS rn_id
    FROM valid_rows v
),
dedup_logical AS (
    SELECT d.*,
           ROW_NUMBER() OVER (
               PARTITION BY LOWER(track_name), LOWER(artist_name)
               ORDER BY streams DESC, track_id ASC
           ) AS rn_logical
    FROM dedup_id d
    WHERE rn_id = 1
)
SELECT
    ROW_NUMBER() OVER (ORDER BY l.streams DESC, l.track_id ASC) AS track_key,
    l.track_id,
    l.track_name,
    l.album_id,
    l.album_name,
    da.artist_key,
    dg.genre_key,
    NVL(TO_NUMBER(TO_CHAR(l.clean_dt, 'YYYYMMDD')), -1) AS date_key,
    CASE
        WHEN l.raw_release_date IS NULL OR LOWER(l.raw_release_date) IN ('', 'null', 'none', 'nan') THEN 'Missing_Date'
        WHEN l.clean_dt IS NULL THEN 'Invalid_Date'
        WHEN REGEXP_LIKE(l.raw_release_date, '^\d{4}-\d{2}-\d{2}$') THEN 'Exact'
        WHEN REGEXP_LIKE(l.raw_release_date, '^\d{4}-\d{2}$') THEN 'Month_Only'
        WHEN REGEXP_LIKE(l.raw_release_date, '^\d{4}$') THEN 'Year_Only'
        ELSE 'Invalid_Date'
    END AS date_quality_flag,
    EXTRACT(YEAR FROM l.clean_dt) AS release_year,
    l.streams,
    l.popularity,
    CASE
        WHEN l.popularity >= 80 THEN 'Viral Hit (80-100)'
        WHEN l.popularity >= 60 THEN 'Mainstream (60-79)'
        WHEN l.popularity >= 40 THEN 'Rising (40-59)'
        ELSE 'Niche (<40)'
    END AS popularity_tier,
    l.danceability,
    l.energy,
    l.valence,
    l.tempo,
    l.acousticness,
    l.instrumentalness,
    l.liveness,
    l.speechiness,
    l.loudness,
    l.duration_ms,
    ROUND(l.duration_ms / 1000, 2) AS duration_sec,
    ROUND(l.duration_ms / 60000, 3) AS duration_min,
    CASE WHEN UPPER(TRIM(l.explicit_flag)) IN ('TRUE', '1', 'YES') THEN 1 ELSE 0 END AS explicit,
    NVL(l.playlist_adds, 0) AS playlist_adds
FROM dedup_logical l
JOIN dim_artist da ON l.artist_id = da.artist_id
JOIN dim_genre dg  ON l.genre = dg.genre_name
WHERE l.rn_logical = 1;

COMMIT;
