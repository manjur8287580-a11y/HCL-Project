# Problem Statement & KPI Definitions

## 1. Business Context & Problem Statement

Music streaming platforms and A&R analytics teams manage catalogs spanning tens of thousands of tracks across diverse genres, release years, and artist tiers. Raw catalog feeds often contain duplicate track uploads, missing or partial release dates, and out-of-range popularity/audio metadata that distort executive reporting.

**Objective:** Build an audited, star-schema analytics pipeline across **Python**, **Oracle SQL / SQLite**, and **Interactive Dashboards (Power BI + Web)** to:
1. Establish a clean, deduplicated track catalog with explicit handling of missing dates and outlier popularity scores.
2. Rank **Top Artists** and **Genres** by cumulative streams and market share.
3. Quantify **yearly audio-feature evolution** (2015–2025) — such as track duration compression, danceability, energy, loudness, and valence shifts.
4. Measure **statistical correlations** (Pearson $r$ and Spearman $\rho$) between Spotify audio features and track popularity to guide playlist curation and production strategy.

---

## 2. Core KPI Definitions

| KPI Name | Formula / Rule | Grain / Filter |
|---|---|---|
| **Clean Track Count** | Count of deduplicated, validated `track_id` rows in `fact_tracks` | Catalog |
| **Total Streams** | $\sum \text{streams}$ across validated tracks | Catalog / Artist / Genre / Year |
| **Artist Stream Share (%)** | $\frac{\text{Artist Total Streams}}{\text{Catalog Total Streams}} \times 100$ | Artist |
| **Avg Streams per Track** | $\frac{\sum \text{streams}}{\text{Track Count}}$ | Artist / Genre |
| **Average Popularity** | $\text{AVG}(\text{popularity})$ on $[0, 100]$ scale | Catalog / Artist / Genre / Year |
| **Duration (Seconds)** | $\text{duration\_ms} / 1000.0$ | Track / Yearly Trend |
| **Explicit Track Share (%)** | $\frac{\sum \text{explicit}}{\text{Track Count}} \times 100$ | Genre / Catalog |
| **Feature–Popularity Correlation** | Pearson $r = \frac{\text{Cov}(X, \text{popularity})}{\sigma_X \sigma_{\text{popularity}}}$ and Spearman $\rho$ | Track-level audio features |
| **Dated Catalog Coverage** | Tracks with `release_year IS NOT NULL` (Exact, Month_Only, Year_Only) | Yearly Trend Views |

---

## 3. Popularity Tier Buckets

| Tier | Score Range | Interpretation |
|---|---|---|
| **Viral Hit** | `80 – 100` | Chart-topping global hits & editorial flagship placements |
| **Mainstream** | `60 – 79` | High-performing catalog & recurring playlist staples |
| **Rising** | `40 – 59` | Mid-tier discovery and regional/genre growth tracks |
| **Niche** | `0 – 39` | Deep catalog, acoustic/ambient, or specialized listener segments |

---

## 4. Data-Quality Edge-Case Rules

1. **Outlier Popularity & Corrupted Metrics (Quarantined):** Any raw record with `popularity < 0` or `popularity > 100`, `streams <= 0`, `tempo <= 0` or `> 300`, `duration_ms <= 0`, `loudness` outside `[-60, 5]`, or bounded audio features (`danceability`, `energy`, `valence`, `acousticness`, `instrumentalness`, `liveness`, `speechiness`) outside `[0, 1]` is moved to `reports/quarantined_raw_rows.csv`.
2. **Duplicate Tracks (Deduplicated):** Exact row duplicates, `track_id` collisions, and normalized `(track_name, artist_name)` duplicates are consolidated by keeping the highest-stream canonical record (tie-broken by valid `release_date` and `track_id`), with all removed rows logged in `reports/deduplication_audit.csv`.
3. **Missing & Partial Release Dates:** `YYYY-MM` normalizes to `YYYY-MM-01` (`Month_Only`); `YYYY` normalizes to `YYYY-01-01` (`Year_Only`); null or malformed dates map to sentinel `date_key = -1` (`release_year = NULL`) so artist/genre stream totals remain intact while yearly trend views filter `WHERE release_year IS NOT NULL`.
