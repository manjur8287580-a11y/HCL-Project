# Power BI Desktop Build Guide (`Music Streaming Trends Analysis`)

> **Note on `.pbix` Binary Packaging:** Power BI Desktop (`.pbix`) is a Windows-native desktop application format. Because this repository is cross-platform and engineered for instant inspection, it ships the complete **Star Schema CSVs**, **Oracle Views**, **Power Query M script** (`PowerQuery_M.pq`), **DAX Measures** (`DAX_Measures.dax`), and **Theme JSON** (`spotify_theme.json`) to assemble the `.pbix` in under 5 minutes — alongside a live **interactive web dashboard** (`docs/index.html` & `streamlit_app.py`) with the same slicers and drill-downs.

---

## 1. Import Star Schema Tables

1. Open **Power BI Desktop** -> **Get Data** -> **Text/CSV** (or connect to Oracle views `vw_top_artists_leaderboard`, `vw_genre_audio_dna`, `vw_yearly_audio_trends`).
2. Load the four tables from `data/processed/`:
   - `fact_tracks.csv`
   - `dim_artist.csv`
   - `dim_genre.csv`
   - `dim_date.csv`
3. Alternatively, paste `powerbi/PowerQuery_M.pq` into **Blank Query -> Advanced Editor** and update `ProjectRoot`.
4. Import `powerbi/spotify_theme.json` under **View -> Themes -> Browse for themes**.

---

## 2. Configure Star Schema Relationships (Model View)

- `dim_artist[artist_key]` `1 -> *` `fact_tracks[artist_key]` (Single filter direction)
- `dim_genre[genre_key]` `1 -> *` `fact_tracks[genre_key]` (Single filter direction)
- `dim_date[date_key]` `1 -> *` `fact_tracks[date_key]` (Single filter direction)

---

## 3. Add DAX Measures

Create a `_Measures` table and add the measures from `powerbi/DAX_Measures.dax`:
- `[Total Tracks]`, `[Total Streams (Billions)]`, `[Avg Popularity]`, `[Avg Danceability]`, `[Avg Duration (Sec)]`, `[Explicit Share %]`, `[Artist Stream Rank]`, `[YoY Danceability Delta]`.

---

## 4. Recommended 3-Page Report Layout (with Slicers & Drill-Down)

- **Global Slicers (All Pages):** `dim_genre[genre_name]`, `dim_date[release_year]` (Between 2015–2025), `fact_tracks[popularity_tier]`, `fact_tracks[explicit]`.
- **Page 1 — Executive Streaming & Top Artists:**
  - 5 KPI Cards (`Total Tracks`, `Total Streams (Billions)`, `Avg Popularity`, `Avg Danceability`, `Avg Duration (Sec)`).
  - Horizontal Bar Chart: **Top 10 Artists by Total Streams** (enable Drill-Down: `Artist -> Album -> Track`).
  - Combo Chart: **Genre Streams vs Avg Popularity**.
- **Page 2 — Audio Feature Trends (2015–2025):**
  - Filter visual to `dim_date[release_year] IS NOT BLANK` (excludes `-1` Unknown Date).
  - Multi-line Chart: `Avg Danceability`, `Avg Energy`, `Avg Valence`, `Avg Acousticness` by `release_year`.
  - Line Chart: `Avg Duration (Sec)` compression (`207.7s` -> `174.8s`).
- **Page 3 — Popularity Drivers & Track Explorer:**
  - Scatter Chart: `loudness` / `danceability` / `acousticness` vs `popularity` by `genre_name`.
  - Matrix Drill-Down: `Genre -> Artist -> Track Name` with `Streams`, `Popularity`, `Danceability`, `Tempo`.
