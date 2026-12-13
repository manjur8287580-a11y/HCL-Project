# Data Quality Report (`Music Streaming Trends Analysis`)

## 1. Ingestion & Cleansing Funnel

| Stage | Row Count | Delta | Artifact / Disposition |
|---|---:|---:|---|
| **Raw Input (`data/raw/spotify_tracks_raw.csv`)** | `10,095` | — | Source Spotify tracks feed |
| **Outlier / Corrupted Metric Quarantine** | `50` | `-50` | Logged to `reports/quarantined_raw_rows.csv` |
| **Duplicate Track Resolution** | `45` | `-45` | Logged to `reports/deduplication_audit.csv` |
| **Validated Clean Catalog (`fact_tracks.csv`)** | **`10,000`** | — | Loaded to Star Schema & SQLite/Oracle |

---

## 2. Test Case 1: Outlier Popularity & Corrupted Metrics (`50` Quarantined Rows)

All numeric bounds were validated prior to deduplication:

| Quarantine Reason | Row Count | Rule Enforced |
|---|---:|---|
| `Outlier popularity outside [0, 100]` | `22` | `0 <= popularity <= 100` |
| `Invalid non-positive streams` | `10` | `streams > 0` |
| `Out-of-range tempo BPM (must be in (0, 300])` | `9` | `0 < tempo <= 300` |
| `Audio feature 'danceability' outside [0, 1]` | `9` | `0.0 <= feature <= 1.0` |
| **Total Quarantined** | **`50`** | Excluded from `fact_tracks` |

---

## 3. Test Case 2: Duplicate Tracks (`45` Deduplicated Rows)

Duplicates were resolved deterministically in three passes (retaining the canonical record with highest `streams`, then non-missing `release_date`, then `track_id`):

| Deduplication Pass | Removed Rows | Rule Enforced |
|---|---:|---|
| **Exact Duplicate Rows** | `20` | Identical across all 23 raw columns |
| **Duplicate `track_id`** | `12` | Conflicting stream snapshots for same Spotify `track_id` |
| **Logical Duplicate `(track_name, artist_name)`** | `13` | Case/whitespace-normalized re-uploads or compilation duplicates |
| **Total Removed** | **`45`** | Full audit in `reports/deduplication_audit.csv` |

---

## 4. Test Case 3: Missing, Partial & Malformed Release Dates (`72` Non-Exact Rows)

| `date_quality_flag` | Track Count | Handling & Star Schema Mapping |
|---|---:|---|
| `Exact` (`YYYY-MM-DD`) | `9,928` | Mapped directly to `dim_date` (`date_key = YYYYMMDD`) |
| `Year_Only` (`YYYY`) | `18` | Normalized to `YYYY-01-01`; included in yearly trends |
| `Month_Only` (`YYYY-MM`) | `14` | Normalized to `YYYY-MM-01`; included in yearly & monthly trends |
| `Missing_Date` (null / blank) | `25` | Mapped to sentinel `date_key = -1` (`release_year = NULL`) |
| `Invalid_Date` (`TBD`, `2025-13-45`, etc.) | `15` | Mapped to sentinel `date_key = -1` (`release_year = NULL`) |
| **Total Clean Tracks** | **`10,000`** | `9,960` dated tracks in yearly trends + `40` in `Unknown Date` |

By mapping the `40` missing/invalid-date tracks to `date_key = -1` rather than deleting them, artist and genre cumulative stream totals (`226,571,680,096` streams) remain 100% preserved while yearly feature-trend views cleanly exclude `release_year IS NULL`.

---

## 5. Cross-Tool Reconciliation Summary

- **Python `pandas` vs SQLite Parity:** `100%` match across Top 10 Artists, all 8 Genres, all 11 Release Years (`2015–2025`), and Pearson correlation formula.
- **Independent Scalar Verification:** `10 / 10` Top Artists and `5 / 5` core Pearson correlations matched 100% in `reports/verification_top10_artists.md`.
