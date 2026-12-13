-- ============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 02_spotify_tracks.ctl (Oracle SQL*Loader)
-- Usage: sqlldr userid=user/pass@db control=02_spotify_tracks.ctl log=load.log
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=500)
LOAD DATA
INFILE '../../data/raw/spotify_tracks_raw.csv'
BADFILE 'spotify_tracks_bad.bad'
DISCARDFILE 'spotify_tracks_discard.dsc'
TRUNCATE INTO TABLE stg_spotify_tracks_raw
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    track_id         CHAR(64),
    track_name       CHAR(300),
    artist_id        CHAR(64),
    artist_name      CHAR(200),
    artist_country   CHAR(100),
    album_id         CHAR(64),
    album_name       CHAR(300),
    genre            CHAR(60),
    release_date     CHAR(30),
    streams          INTEGER EXTERNAL,
    popularity       INTEGER EXTERNAL,
    danceability     DECIMAL EXTERNAL,
    energy           DECIMAL EXTERNAL,
    valence          DECIMAL EXTERNAL,
    tempo            DECIMAL EXTERNAL,
    acousticness     DECIMAL EXTERNAL,
    instrumentalness DECIMAL EXTERNAL,
    liveness         DECIMAL EXTERNAL,
    speechiness      DECIMAL EXTERNAL,
    loudness         DECIMAL EXTERNAL,
    duration_ms      INTEGER EXTERNAL,
    explicit_flag    CHAR(10),
    playlist_adds    INTEGER EXTERNAL
)
