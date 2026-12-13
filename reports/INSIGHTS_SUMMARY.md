# Executive Insights Summary (`Music Streaming Trends Analysis`)

## Catalog Snapshot (2015–2025)

- **Validated Catalog:** `10,000` unique tracks across `60` artists and `8` genres
- **Cumulative Streams:** `226,571,680,096` (`226.57B` streams)
- **Average Track Popularity:** `52.89 / 100` (`160` Viral Hits `>= 80`, `3,148` Mainstream `60–79`, `5,102` Rising `40–59`, `1,590` Niche `<40`)
- **Explicit Split:** `27.66%` Explicit (`2,766` tracks) vs `72.34%` Clean (`7,234` tracks)

---

## 1. Top 10 Artists Drive 68.36% of Total Catalog Streams

The top 10 artists collectively account for **`154.86B`** of the `226.57B` total catalog streams (**`68.36%`** share), led by:
1. **Mateo Cruz (Colombia)** — `28.48B` streams (`12.57%` share across `376` tracks, avg popularity `64.39`, top track *Glass Horizon* at `754.78M`)
2. **Aria Vance (United States)** — `25.74B` streams (`11.36%` share across `444` tracks, avg popularity `61.61`)
3. **Kaelen Brooks (United States)** — `21.95B` streams (`9.69%` share across `407` tracks, avg popularity `61.52`)
4. **Elena Solis (Spain)** — `16.25B` streams (`7.17%` share)
5. **Sora Takahashi (Japan)** — `15.84B` streams (`6.99%` share)

![Top 10 Artists](figures/top_10_artists_streams.png)

---

## 2. Latin, Pop, and Hip-Hop Capture 75.05% of Streaming Volume

- **Latin (`27.56%` share, `62.43B` streams)** leads all genres in both total streams and average popularity (`61.48`), driven by high danceability (`0.8169`) and high valence (`0.6918`).
- **Pop (`27.05%` share, `61.28B` streams)** has the largest catalog volume (`1,774` tracks, avg popularity `59.51`).
- **Hip-Hop (`20.44%` share, `46.31B` streams)** exhibits the highest explicit rate (`75.43%`), shortest average track length (`173.82s`), and highest speechiness (`0.2526`).
- **Acoustic / Folk (`0.51%` share, `1.17B` streams)** has the lowest average popularity (`27.83`) and highest acousticness (`0.7067`).

![Genre Performance](figures/genre_streams_and_popularity.png)

---

## 3. Eleven-Year Audio Evolution (2015–2025): Shorter, More Danceable, Louder Tracks

Comparing 2015 vs 2025 releases (`9,960` dated tracks):
- **Track Duration Compression (`-15.8%`):** Average track duration fell steadily every year from **`207.67s` (3m 28s)** in 2015 to **`174.81s` (2m 55s)** in 2025 (`-32.86` seconds), reflecting streaming-era hook-first songwriting.
- **Rising Danceability (`+8.5%`):** Mean danceability rose from **`0.6747`** in 2015 to **`0.7320`** in 2025.
- **Higher Mastering Loudness:** Mean loudness shifted from **`-6.54 dB`** in 2015 to **`-5.47 dB`** in 2025 (`+1.07 dB`).
- **Average Popularity Lift:** Newer releases average `56.75` popularity in 2025 vs `49.04` in 2015, reflecting active playlist momentum.

![Yearly Audio Feature Trends](figures/yearly_audio_feature_trends.png)

---

## 4. What Audio Features Drive Popularity?

Pearson correlation (`r`) and Spearman rank correlation (`rho`) across all `10,000` tracks reveal clear production signals:

| Feature | Pearson `r` | Spearman `rho` | Direction & Strength |
|---|---:|---:|---|
| **`loudness`** | **`+0.5533`** | `+0.4572` | Moderate-to-Strong Positive |
| **`acousticness`** | **`-0.5280`** | `-0.3666` | Moderate-to-Strong Negative |
| **`danceability`** | **`+0.5086`** | `+0.5004` | Moderate-to-Strong Positive |
| **`energy`** | **`+0.4435`** | `+0.3520` | Moderate-to-Strong Positive |
| **`duration_sec`** | **`-0.3707`** | `-0.3621` | Moderate-to-Strong Negative |
| **`instrumentalness`** | **`-0.3013`** | `-0.3457` | Moderate-to-Strong Negative |
| **`speechiness`** | `+0.2825` | `+0.3043` | Moderate Positive |
| **`valence`** | `+0.2317` | `+0.2402` | Moderate Positive |

![Audio Feature Correlations](figures/audio_feature_popularity_correlations.png)

**Strategic Takeaway for A&R and Playlist Curation:** Tracks with **high danceability (`> 0.72`)**, **punchy mastering (`-6 dB` to `-4 dB`)**, **low instrumentalness**, and **tight runtimes (`165–195s`)** consistently outperform long, stripped-back acoustic arrangements in algorithmic and editorial playlist popularity.
