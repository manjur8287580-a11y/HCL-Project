# Music Streaming Trends Analysis (Project 23)

An industry-grade **Sports & Entertainment Data Analytics** solution implementing end-to-end **Spotify Streaming & Audio-Feature Analysis** across **Python (`pandas`, `scipy`)**, **SQL (`Oracle SQL` & `SQLite` parity)**, **Power BI Build Kit (DAX + Power Query M + Theme)**, and **Interactive Web Dashboards** (`docs/index.html` static Plotly app + `streamlit_app.py`).

---

## Verified Key Results (2015–2025 Catalog)

- **Data Quality Funnel:** `10,095` raw rows -> `50` outlier/corrupted rows quarantined + `45` exact/logical duplicate tracks removed -> **`10,000` validated clean tracks** (`9,960` dated releases + `40` missing/invalid dates mapped to sentinel `date_key = -1`)
- **Catalog Scale:** **`226,571,680,096` (`226.57B`) total streams** across **`60` artists** and **`8` genres** | Average Popularity: **`52.89 / 100`** | Explicit Share: **`27.66%`**
- **Top 10 Artists by Streams (`68.36%` Catalog Share):** Led by **Mateo Cruz** (`28.48B` streams, `12.57%` share), **Aria Vance** (`25.74B`, `11.36%`), **Kaelen Brooks** (`21.95B`, `9.69%`), **Elena Solis** (`16.25B`), and **Sora Takahashi** (`15.84B`)
- **Genre Leadership:** **Latin** (`62.43B`, `27.56%` share, avg popularity `61.48`), **Pop** (`61.28B`, `27.05%`), and **Hip-Hop** (`46.31B`, `20.44%`) capture **`75.05%`** of all streams
- **11-Year Audio Evolution (2015 vs 2025):** Track duration compressed **`-15.8%`** (`207.67s` -> `174.81s`), danceability rose **`+8.5%`** (`0.6747` -> `0.7320`), and loudness rose from `-6.54 dB` to `-5.47 dB`
- **Feature–Popularity Correlations:** `loudness` ($r = +0.5533$), `acousticness` ($r = -0.5280$), `danceability` ($r = +0.5086$), `energy` ($r = +0.4435$), and `duration_sec` ($r = -0.3707$)
- **100% Cross-Tool Parity:** `10 / 10` Top Artists and `5 / 5` core Pearson correlations matched 100% across Python `pandas`/`scipy`, SQLite (`vw_top_artists`), and independent pure-Python scalar verification (`reports/verification_top10_artists.md`), with **`9 / 9` automated unit tests passing**

### Visual Highlights

| Top 10 Artists by Total Streams | Genre Streams & Popularity Profile |
|---|---|
| ![Top 10 Artists](reports/figures/top_10_artists_streams.png) | ![Genre Performance](reports/figures/genre_streams_and_popularity.png) |

| Yearly Audio-Feature Evolution (2015–2025) | Audio Features vs Popularity Correlations |
|---|---|
| ![Yearly Trends](reports/figures/yearly_audio_feature_trends.png) | ![Correlations](reports/figures/audio_feature_popularity_correlations.png) |

---

## Repository Structure

```text
music-streaming-trends-analysis/
├── .gitignore
├── .gitattributes
├── .streamlit/config.toml                  # Streamlit Cloud dark theme & headless config
├── vercel.json                             # Zero-config static deployment (outputs docs/)
├── requirements.txt                        # Dependencies for Python / Streamlit Cloud
├── streamlit_app.py                        # Interactive Streamlit dashboard
├── README.md
├── data/
│   ├── raw/
│   │   └── spotify_tracks_raw.csv          # 10,095 raw records with injected edge cases
│   └── processed/
│       ├── dim_artist.csv                  # Star schema artist dimension
│       ├── dim_genre.csv                   # Star schema genre dimension
│       ├── dim_date.csv                    # Star schema date dimension (-1 Unknown sentinel)
│       ├── fact_tracks.csv                 # 10,000 validated tracks fact table
│       ├── top_artists_summary.csv         # All 60 artists ranked by total streams
│       ├── genre_summary.csv               # Genre totals & audio averages
│       ├── yearly_feature_trends.csv       # 2015-2025 yearly feature evolution
│       ├── feature_popularity_correlations.csv
│       ├── dashboard_payload.json          # Pre-built JSON payload
│       └── music_analytics.db              # SQLite analytical database & views
├── docs/
│   ├── index.html                          # Self-contained interactive Plotly dashboard
│   ├── PROBLEM_STATEMENT_AND_KPIS.md       # Business problem, KPI formulas, edge-case rules
│   └── STAR_SCHEMA.md                      # Kimball star schema & Mermaid ER diagram
├── notebooks/
│   └── music_streaming_analysis.ipynb      # Reproducible Jupyter analysis notebook
├── powerbi/
│   ├── POWER_BI_GUIDE.md                   # Step-by-step .pbix assembly guide
│   ├── DAX_Measures.dax                    # Ready-to-paste DAX KPIs & rankings
│   ├── PowerQuery_M.pq                     # Power Query M import script
│   └── spotify_theme.json                  # Spotify Dark Power BI theme
├── reports/
│   ├── DATA_QUALITY_REPORT.md              # Funnel, quarantine, dedup & date audit
│   ├── INSIGHTS_SUMMARY.md                 # Executive findings & A&R takeaways
│   ├── DEMO_VIDEO_SCRIPT.md                # 2-3 minute walkthrough script
│   ├── verification_top10_artists.md       # 10/10 Top Artist scalar reconciliation
│   ├── verification_top10_artists.csv
│   ├── quarantined_raw_rows.csv            # 50 quarantined outlier/corrupted rows
│   ├── deduplication_audit.csv             # 45 removed duplicate rows
│   ├── release_date_audit.csv              # 72 non-exact release date audit rows
│   └── figures/                            # 4 high-DPI analytical PNG figures
├── sql/
│   ├── oracle/
│   │   ├── 01_ddl_star_schema.sql          # Oracle 19c/21c/23ai DDL & constraints
│   │   ├── 02_spotify_tracks.ctl           # SQL*Loader control file
│   │   ├── 02_load_staging.sql             # Quarantine, dedup & MERGE star schema load
│   │   ├── 03_top_artists_and_trends.sql   # RANK, DENSE_RANK, LAG, CORR() analytics
│   │   └── 04_views_and_kpi_summary.sql    # Power BI reporting views
│   └── sqlite/
│       └── music_analytics_queries.sql     # Runnable SQLite verification suite
├── src/
│   ├── generate_data.py                    # Deterministic dataset generator
│   ├── music_pipeline.py                   # Cleaning, star schema & SQLite parity
│   ├── verify_music_analytics.py           # Pure-Python scalar verification
│   ├── generate_charts.py                  # Static publication charts
│   ├── build_dashboard.py                  # Static Plotly dashboard builder (docs/index.html)
│   └── build_notebook.py                   # Jupyter notebook generator
└── tests/
    └── test_music_pipeline.py              # 9 automated unittest cases
```

---

## Quickstart (Local)

```bash
# 1. Run end-to-end pipeline (cleaning + star schema + SQLite parity)
python3 -m src.music_pipeline

# 2. Run independent Top-10 Artist & correlation verification
python3 -m src.verify_music_analytics

# 3. Run all 9 automated unit & integration tests
python3 -m unittest discover -s tests -v

# 4. Run SQLite verification queries
sqlite3 data/processed/music_analytics.db < sql/sqlite/music_analytics_queries.sql

# 5. Preview the interactive web dashboard locally
python3 -m http.server --directory docs 8080
# Open http://localhost:8080
```

---

## Deploy Links (Zero-Friction Hosting)

Because `docs/index.html` is completely self-contained and `vercel.json` + `streamlit_app.py` are pre-configured, you can deploy to a live public URL in under 60 seconds:

1. **Instant No-Git Static Deploy (Netlify Drop — fastest):**
   - Open **[https://app.netlify.com/drop](https://app.netlify.com/drop)**
   - Drag and drop the `docs/` folder (from the unzipped project) onto the page for an instant live HTTPS URL.
2. **Vercel 1-Click Import (uses pre-configured `vercel.json`):**
   - Push this repo to GitHub (`https://github.com/new`), then open **[https://vercel.com/new](https://vercel.com/new)**, select your repository, and click **Deploy** (`outputDirectory: "docs"` is already configured).
3. **GitHub Pages (Free Static Hosting):**
   - Push to GitHub -> **Settings -> Pages -> Deploy from a branch** -> Branch: `main`, Folder: `/docs` -> **Save**.
4. **Streamlit Community Cloud (Python App):**
   - Push to GitHub -> open **[https://share.streamlit.io/deploy](https://share.streamlit.io/deploy)** -> select your repository, branch `main`, main file `streamlit_app.py`, and click **Deploy**.
