# Star Schema & Data Model (`Music Streaming Trends Analysis`)

## 1. Kimball Star Schema Overview

The analytical model follows a clean **Star Schema** centered on `fact_tracks` (one row per unique, validated Spotify track) joined to three conformed dimensions (`dim_artist`, `dim_genre`, `dim_date`).

```mermaid
erDiagram
    DIM_ARTIST ||--o{ FACT_TRACKS : "artist_key (1:N)"
    DIM_GENRE ||--o{ FACT_TRACKS : "genre_key (1:N)"
    DIM_DATE ||--o{ FACT_TRACKS : "date_key (1:N)"

    DIM_ARTIST {
        NUMBER artist_key PK
        VARCHAR2 artist_id UK
        VARCHAR2 artist_name
        VARCHAR2 artist_country
        VARCHAR2 primary_genre
    }

    DIM_GENRE {
        NUMBER genre_key PK
        VARCHAR2 genre_name UK
    }

    DIM_DATE {
        NUMBER date_key PK "YYYYMMDD or -1 Unknown"
        DATE release_date
        NUMBER release_year
        NUMBER release_month
        VARCHAR2 release_quarter
        VARCHAR2 month_name
        VARCHAR2 release_decade
    }

    FACT_TRACKS {
        NUMBER track_key PK
        VARCHAR2 track_id UK
        VARCHAR2 track_name
        VARCHAR2 album_id
        VARCHAR2 album_name
        NUMBER artist_key FK
        NUMBER genre_key FK
        NUMBER date_key FK
        VARCHAR2 date_quality_flag
        NUMBER release_year
        NUMBER streams
        NUMBER popularity "0-100"
        VARCHAR2 popularity_tier
        NUMBER danceability
        NUMBER energy
        NUMBER valence
        NUMBER tempo
        NUMBER acousticness
        NUMBER instrumentalness
        NUMBER liveness
        NUMBER speechiness
        NUMBER loudness
        NUMBER duration_ms
        NUMBER duration_sec
        NUMBER duration_min
        NUMBER explicit "0 or 1"
        NUMBER playlist_adds
    }
```

---

## 2. Design Notes

- **Grain:** One unique, validated track (`track_id`) after resolving exact and logical `(track_name, artist_name)` duplicates.
- **Sentinel Unknown Date (`date_key = -1`):** Ensures referential integrity (`NOT NULL` foreign key on `fact_tracks.date_key`) even when `release_date` is missing or unparseable, without dropping valid artist/genre stream revenue.
- **Oracle & SQLite Parity:** `sql/oracle/01_ddl_star_schema.sql` enforces identical `CHECK` constraints, `UNIQUE` keys, and foreign-key relationships verified locally via `data/processed/music_analytics.db`.
