-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- Script: 01_ddl_star_schema.sql (Oracle 19c / 21c / 23ai)
-- Purpose: Create staging table, quarantine table, star-schema dimensions,
--          fact table, constraints, and analytical indexes.
-- ============================================================================

-- Clean re-run support (ignore ORA-00942 if tables do not exist yet)
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_tracks CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_genre CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_artist CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE stg_spotify_tracks_quarantine CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE stg_spotify_tracks_raw CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/

-- 1. Raw Staging Table (loaded via SQL*Loader)
CREATE TABLE stg_spotify_tracks_raw (
    track_id         VARCHAR2(64),
    track_name       VARCHAR2(300),
    artist_id        VARCHAR2(64),
    artist_name      VARCHAR2(200),
    artist_country   VARCHAR2(100),
    album_id         VARCHAR2(64),
    album_name       VARCHAR2(300),
    genre            VARCHAR2(60),
    release_date     VARCHAR2(30),
    streams          NUMBER(18),
    popularity       NUMBER(6),
    danceability     NUMBER(8, 4),
    energy           NUMBER(8, 4),
    valence          NUMBER(8, 4),
    tempo            NUMBER(8, 2),
    acousticness     NUMBER(8, 4),
    instrumentalness NUMBER(8, 4),
    liveness         NUMBER(8, 4),
    speechiness      NUMBER(8, 4),
    loudness         NUMBER(8, 2),
    duration_ms      NUMBER(12),
    explicit_flag    VARCHAR2(10),
    playlist_adds    NUMBER(12)
);

-- 2. Quarantine Table for Outlier Popularity & Corrupted Metrics
CREATE TABLE stg_spotify_tracks_quarantine (
    quarantine_id     NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    track_id          VARCHAR2(64),
    track_name        VARCHAR2(300),
    artist_name       VARCHAR2(200),
    release_date      VARCHAR2(30),
    streams           NUMBER(18),
    popularity        NUMBER(6),
    danceability      NUMBER(8, 4),
    tempo             NUMBER(8, 2),
    quarantine_reason VARCHAR2(200) NOT NULL,
    quarantined_at    TIMESTAMP DEFAULT SYSTIMESTAMP
);

-- 3. Dimension: Artist
CREATE TABLE dim_artist (
    artist_key      NUMBER(10) PRIMARY KEY,
    artist_id       VARCHAR2(64)  NOT NULL UNIQUE,
    artist_name     VARCHAR2(200) NOT NULL,
    artist_country  VARCHAR2(100) NOT NULL,
    primary_genre   VARCHAR2(60)  NOT NULL
);

-- 4. Dimension: Genre
CREATE TABLE dim_genre (
    genre_key   NUMBER(10) PRIMARY KEY,
    genre_name  VARCHAR2(60) NOT NULL UNIQUE
);

-- 5. Dimension: Release Date (includes -1 sentinel for Missing/Invalid dates)
CREATE TABLE dim_date (
    date_key        NUMBER(10) PRIMARY KEY,
    release_date    DATE,
    release_year    NUMBER(4),
    release_month   NUMBER(2),
    release_quarter VARCHAR2(10) NOT NULL,
    month_name      VARCHAR2(12) NOT NULL,
    release_decade  VARCHAR2(12) NOT NULL
);

-- 6. Fact Table: Track Streaming & Audio Features
CREATE TABLE fact_tracks (
    track_key         NUMBER(12) PRIMARY KEY,
    track_id          VARCHAR2(64)  NOT NULL UNIQUE,
    track_name        VARCHAR2(300) NOT NULL,
    album_id          VARCHAR2(64)  NOT NULL,
    album_name        VARCHAR2(300) NOT NULL,
    artist_key        NUMBER(10)    NOT NULL REFERENCES dim_artist(artist_key),
    genre_key         NUMBER(10)    NOT NULL REFERENCES dim_genre(genre_key),
    date_key          NUMBER(10)    NOT NULL REFERENCES dim_date(date_key),
    date_quality_flag VARCHAR2(20)  NOT NULL CHECK (date_quality_flag IN ('Exact', 'Month_Only', 'Year_Only', 'Missing_Date', 'Invalid_Date')),
    release_year      NUMBER(4),
    streams           NUMBER(18)    NOT NULL CHECK (streams > 0),
    popularity        NUMBER(3)     NOT NULL CHECK (popularity BETWEEN 0 AND 100),
    popularity_tier   VARCHAR2(30)  NOT NULL,
    danceability      NUMBER(6, 4)  NOT NULL CHECK (danceability BETWEEN 0 AND 1),
    energy            NUMBER(6, 4)  NOT NULL CHECK (energy BETWEEN 0 AND 1),
    valence           NUMBER(6, 4)  NOT NULL CHECK (valence BETWEEN 0 AND 1),
    tempo             NUMBER(6, 2)  NOT NULL CHECK (tempo > 0 AND tempo <= 300),
    acousticness      NUMBER(6, 4)  NOT NULL CHECK (acousticness BETWEEN 0 AND 1),
    instrumentalness  NUMBER(6, 4)  NOT NULL CHECK (instrumentalness BETWEEN 0 AND 1),
    liveness          NUMBER(6, 4)  NOT NULL CHECK (liveness BETWEEN 0 AND 1),
    speechiness       NUMBER(6, 4)  NOT NULL CHECK (speechiness BETWEEN 0 AND 1),
    loudness          NUMBER(6, 2)  NOT NULL CHECK (loudness BETWEEN -60 AND 5),
    duration_ms       NUMBER(12)    NOT NULL CHECK (duration_ms > 0),
    duration_sec      NUMBER(8, 2)  NOT NULL,
    duration_min      NUMBER(8, 3)  NOT NULL,
    explicit          NUMBER(1)     NOT NULL CHECK (explicit IN (0, 1)),
    playlist_adds     NUMBER(12)    NOT NULL
);

CREATE INDEX idx_fact_tracks_artist ON fact_tracks(artist_key);
CREATE INDEX idx_fact_tracks_genre  ON fact_tracks(genre_key);
CREATE INDEX idx_fact_tracks_date   ON fact_tracks(date_key);
CREATE INDEX idx_fact_tracks_year   ON fact_tracks(release_year);
CREATE INDEX idx_fact_tracks_pop    ON fact_tracks(popularity DESC, streams DESC);
