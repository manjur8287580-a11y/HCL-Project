# Independent Verification: Top 10 Artists by Streams & Correlations

This audit independently recomputes Top 10 artists by total streams and Pearson feature-popularity correlations from `data/processed/fact_tracks.csv` using pure-Python scalar arithmetic (`csv` + `math`), and reconciles them 1:1 against `pandas` (`top_artists_summary.csv`) and `SQLite` (`vw_top_artists`).

**Overall Verification Status:** `10/10 TOP ARTISTS & 5/5 CORRELATIONS MATCH (100%)`

## 1. Top 10 Artists by Total Streams Reconciliation

| Rank | Artist | Country | Tracks | Scalar Streams | Pandas Streams | SQLite Streams | Avg Pop | Share % | Status |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | Mateo Cruz | Colombia | 376 | 28,482,806,237 | 28,482,806,237 | 28,482,806,237 | 64.39 | 12.57% | **MATCH** |
| 2 | Aria Vance | United States | 444 | 25,736,861,018 | 25,736,861,018 | 25,736,861,018 | 61.61 | 11.36% | **MATCH** |
| 3 | Kaelen Brooks | United States | 407 | 21,949,057,936 | 21,949,057,936 | 21,949,057,936 | 61.52 | 9.69% | **MATCH** |
| 4 | Elena Solis | Spain | 349 | 16,245,925,998 | 16,245,925,998 | 16,245,925,998 | 61.86 | 7.17% | **MATCH** |
| 5 | Sora Takahashi | Japan | 350 | 15,844,715,811 | 15,844,715,811 | 15,844,715,811 | 60.51 | 6.99% | **MATCH** |
| 6 | Neon Pulse | Sweden | 370 | 13,381,966,438 | 13,381,966,438 | 13,381,966,438 | 57.75 | 5.91% | **MATCH** |
| 7 | Zane Mercer | Canada | 325 | 12,396,474,838 | 12,396,474,838 | 12,396,474,838 | 59.00 | 5.47% | **MATCH** |
| 8 | Liam O'Connor | Ireland | 289 | 9,155,950,966 | 9,155,950,966 | 9,155,950,966 | 59.14 | 4.04% | **MATCH** |
| 9 | Vespera | United Kingdom | 240 | 5,954,853,518 | 5,954,853,518 | 5,954,853,518 | 57.54 | 2.63% | **MATCH** |
| 10 | Aether Drift | Netherlands | 250 | 5,709,734,840 | 5,709,734,840 | 5,709,734,840 | 55.66 | 2.52% | **MATCH** |

## 2. Audio Feature vs Popularity Pearson Correlation Reconciliation

| Feature | Scalar Pearson r | SciPy/Pandas Pearson r | Status |
|---|---:|---:|---|
| `loudness` | +0.5533 | +0.5533 | **MATCH** |
| `acousticness` | -0.5280 | -0.5280 | **MATCH** |
| `danceability` | +0.5086 | +0.5086 | **MATCH** |
| `energy` | +0.4435 | +0.4435 | **MATCH** |
| `duration_sec` | -0.3707 | -0.3707 | **MATCH** |
