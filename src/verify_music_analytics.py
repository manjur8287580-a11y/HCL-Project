"""Independent pure-Python scalar verification of Top 10 Artists by Streams and Correlations.

Avoids pandas/numpy aggregation logic by recomputing artist totals, ranks, and
Pearson correlations directly via Python's built-in `csv`, `math`, and `sqlite3`
modules, then cross-checking against pipeline CSV exports and SQLite views.
"""

from __future__ import annotations

import csv
import math
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DB_PATH = PROCESSED_DIR / "music_analytics.db"


def _scalar_pearson(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    return num / (den_x * den_y)


def verify_top10_and_correlations() -> Tuple[bool, List[Dict[str, object]]]:
    """Recompute Top 10 artists & correlations via scalar loops and verify 100% match."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    artist_lookup: Dict[str, Tuple[str, str]] = {}
    with open(PROCESSED_DIR / "dim_artist.csv", "r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            artist_lookup[row["artist_key"]] = (row["artist_name"], row["artist_country"])

    artist_streams: Dict[str, int] = defaultdict(int)
    artist_tracks: Dict[str, int] = defaultdict(int)
    artist_pop_sum: Dict[str, int] = defaultdict(int)
    total_streams_all = 0

    pops: List[float] = []
    feature_vals: Dict[str, List[float]] = {
        "loudness": [],
        "acousticness": [],
        "danceability": [],
        "energy": [],
        "duration_sec": [],
    }

    with open(PROCESSED_DIR / "fact_tracks.csv", "r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            akey = row["artist_key"]
            streams = int(row["streams"])
            pop = int(row["popularity"])
            artist_streams[akey] += streams
            artist_tracks[akey] += 1
            artist_pop_sum[akey] += pop
            total_streams_all += streams

            pops.append(float(pop))
            for feat in feature_vals:
                feature_vals[feat].append(float(row[feat]))

    ranked_scalar = sorted(
        [
            {
                "artist_key": k,
                "artist_name": artist_lookup[k][0],
                "artist_country": artist_lookup[k][1],
                "track_count": artist_tracks[k],
                "scalar_total_streams": artist_streams[k],
                "scalar_avg_popularity": round(artist_pop_sum[k] / artist_tracks[k], 2),
                "scalar_share_pct": round(artist_streams[k] * 100.0 / total_streams_all, 2),
            }
            for k in artist_streams
        ],
        key=lambda r: (-r["scalar_total_streams"], r["artist_name"]),
    )[:10]

    # Load pipeline CSV top 10
    with open(PROCESSED_DIR / "top_artists_summary.csv", "r", encoding="utf-8") as fh:
        pipeline_top10 = list(csv.DictReader(fh))[:10]

    # Load SQLite view top 10
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        sql_top10 = [dict(r) for r in conn.execute("SELECT * FROM vw_top_artists LIMIT 10;").fetchall()]
    finally:
        conn.close()

    verified_rows: List[Dict[str, object]] = []
    all_matched = True
    for idx, (sc, py, sq) in enumerate(zip(ranked_scalar, pipeline_top10, sql_top10), start=1):
        py_streams = int(py["total_streams"])
        sq_streams = int(sq["total_streams"])
        py_tracks = int(py["track_count"])
        sq_tracks = int(sq["track_count"])
        match = (
            sc["artist_name"] == py["artist_name"] == sq["artist_name"]
            and sc["scalar_total_streams"] == py_streams == sq_streams
            and sc["track_count"] == py_tracks == sq_tracks
        )
        if not match:
            all_matched = False
        verified_rows.append({
            "rank": idx,
            "artist_name": sc["artist_name"],
            "artist_country": sc["artist_country"],
            "track_count": sc["track_count"],
            "scalar_streams": sc["scalar_total_streams"],
            "pandas_streams": py_streams,
            "sqlite_streams": sq_streams,
            "scalar_avg_popularity": sc["scalar_avg_popularity"],
            "stream_share_pct": sc["scalar_share_pct"],
            "status": "MATCH" if match else "MISMATCH",
        })

    # Verify correlations against pipeline CSV
    with open(PROCESSED_DIR / "feature_popularity_correlations.csv", "r", encoding="utf-8") as fh:
        py_corr = {r["feature"]: float(r["pearson_r"]) for r in csv.DictReader(fh)}

    corr_checks = []
    for feat, xs in feature_vals.items():
        sc_r = round(_scalar_pearson(xs, pops), 4)
        py_r = py_corr[feat]
        ok = abs(sc_r - py_r) <= 0.0001
        if not ok:
            all_matched = False
        corr_checks.append((feat, sc_r, py_r, "MATCH" if ok else "MISMATCH"))

    # Export CSV
    csv_out = REPORTS_DIR / "verification_top10_artists.csv"
    with open(csv_out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(verified_rows[0].keys()))
        writer.writeheader()
        writer.writerows(verified_rows)

    # Export Markdown report
    md_lines = [
        "# Independent Verification: Top 10 Artists by Streams & Correlations",
        "",
        "This audit independently recomputes Top 10 artists by total streams and Pearson feature-popularity correlations from `data/processed/fact_tracks.csv` using pure-Python scalar arithmetic (`csv` + `math`), and reconciles them 1:1 against `pandas` (`top_artists_summary.csv`) and `SQLite` (`vw_top_artists`).",
        "",
        f"**Overall Verification Status:** `{'10/10 TOP ARTISTS & 5/5 CORRELATIONS MATCH (100%)' if all_matched else 'DISCREPANCY DETECTED'}`",
        "",
        "## 1. Top 10 Artists by Total Streams Reconciliation",
        "",
        "| Rank | Artist | Country | Tracks | Scalar Streams | Pandas Streams | SQLite Streams | Avg Pop | Share % | Status |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in verified_rows:
        md_lines.append(
            f"| {r['rank']} | {r['artist_name']} | {r['artist_country']} | {r['track_count']} | "
            f"{r['scalar_streams']:,} | {r['pandas_streams']:,} | {r['sqlite_streams']:,} | "
            f"{r['scalar_avg_popularity']:.2f} | {r['stream_share_pct']:.2f}% | **{r['status']}** |"
        )

    md_lines.extend([
        "",
        "## 2. Audio Feature vs Popularity Pearson Correlation Reconciliation",
        "",
        "| Feature | Scalar Pearson r | SciPy/Pandas Pearson r | Status |",
        "|---|---:|---:|---|",
    ])
    for feat, sc_r, py_r, status in corr_checks:
        md_lines.append(f"| `{feat}` | {sc_r:+.4f} | {py_r:+.4f} | **{status}** |")

    md_out = REPORTS_DIR / "verification_top10_artists.md"
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    if not all_matched:
        raise AssertionError("Top 10 artist or correlation verification failed!")

    print(f"Verification passed: 10/10 Top Artists & {len(corr_checks)}/{len(corr_checks)} correlations matched 100%.")
    return all_matched, verified_rows


if __name__ == "__main__":
    verify_top10_and_correlations()
