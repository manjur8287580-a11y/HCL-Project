"""Build reproducible Jupyter Notebook `notebooks/music_streaming_analysis.ipynb`."""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf

ROOT_DIR = Path(__file__).resolve().parent.parent
NOTEBOOK_PATH = ROOT_DIR / "notebooks" / "music_streaming_analysis.ipynb"


def build_notebook() -> None:
    nb = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            "# Music Streaming Trends Analysis (Spotify Tracks 2015–2025)\n\n"
            "End-to-end exploratory and statistical analysis covering:\n"
            "1. **Data Quality Audit** (outlier popularity quarantine, track deduplication, missing/partial release dates)\n"
            "2. **Top 10 Artists by Total Streams** & Market Share\n"
            "3. **Genre Performance & Audio DNA**\n"
            "4. **Yearly Audio-Feature Evolution (2015–2025)**\n"
            "5. **Pearson & Spearman Correlations between Audio Features and Track Popularity**\n"
            "6. **SQLite Analytical Parity Verification**"
        ),
        nbf.v4.new_code_cell(
            "from pathlib import Path\n"
            "import sqlite3\n"
            "import pandas as pd\n"
            "import numpy as np\n"
            "from scipy import stats\n\n"
            "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
            "RAW_PATH = ROOT / 'data' / 'raw' / 'spotify_tracks_raw.csv'\n"
            "PROC_DIR = ROOT / 'data' / 'processed'\n"
            "print('Workspace root:', ROOT)\n"
        ),
        nbf.v4.new_code_cell(
            "# Load raw and cleaned star-schema tables\n"
            "raw_df = pd.read_csv(RAW_PATH, dtype={'release_date': str}, keep_default_na=False)\n"
            "fact_df = pd.read_csv(PROC_DIR / 'fact_tracks.csv')\n"
            "dim_artist = pd.read_csv(PROC_DIR / 'dim_artist.csv')\n"
            "dim_genre = pd.read_csv(PROC_DIR / 'dim_genre.csv')\n"
            "print(f'Raw rows: {len(raw_df):,} -> Clean tracks: {len(fact_df):,}')\n"
            "print(f'Total streams: {fact_df[\"streams\"].sum():,}')\n"
            "fact_df.head(5)"
        ),
        nbf.v4.new_code_cell(
            "# Top 10 Artists by Total Streams\n"
            "top_artists = pd.read_csv(PROC_DIR / 'top_artists_summary.csv')\n"
            "top_artists.head(10)[['stream_rank', 'artist_name', 'artist_country', 'track_count', 'total_streams', 'avg_popularity', 'top_track_name', 'stream_share_pct']]"
        ),
        nbf.v4.new_code_cell(
            "# Genre Summary & Audio DNA\n"
            "genre_summary = pd.read_csv(PROC_DIR / 'genre_summary.csv')\n"
            "genre_summary[['genre_rank', 'genre', 'track_count', 'total_streams', 'stream_share_pct', 'avg_popularity', 'avg_danceability', 'avg_energy', 'avg_duration_sec']]"
        ),
        nbf.v4.new_code_cell(
            "# Yearly Audio Feature Trends (excluding Missing/Invalid release dates)\n"
            "yearly_trends = pd.read_csv(PROC_DIR / 'yearly_feature_trends.csv')\n"
            "yearly_trends"
        ),
        nbf.v4.new_code_cell(
            "# Audio Feature vs Popularity Correlations\n"
            "correlations = pd.read_csv(PROC_DIR / 'feature_popularity_correlations.csv')\n"
            "correlations"
        ),
        nbf.v4.new_code_cell(
            "# SQLite Analytical Parity Check\n"
            "conn = sqlite3.connect(str(PROC_DIR / 'music_analytics.db'))\n"
            "sql_top10 = pd.read_sql_query('SELECT * FROM vw_top_artists LIMIT 10;', conn)\n"
            "conn.close()\n"
            "assert list(sql_top10['artist_name']) == list(top_artists.head(10)['artist_name'])\n"
            "print('100% SQLite vs Pandas Top 10 Artist Parity Verified!')\n"
            "sql_top10"
        ),
    ]
    nb["cells"] = cells
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NOTEBOOK_PATH, "w", encoding="utf-8") as fh:
        nbf.write(nb, fh)
    print(f"Generated notebook: {NOTEBOOK_PATH}")


if __name__ == "__main__":
    build_notebook()
