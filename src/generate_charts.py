"""Generate high-resolution publication charts for Music Streaming Trends Analysis."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_music_cache")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
FIGURES_DIR = ROOT_DIR / "reports" / "figures"

SPOTIFY_GREEN = "#1DB954"
DARK_BG = "#12151C"
CARD_BG = "#1A1F29"
TEXT_COLOR = "#F1F5F9"
MUTED_TEXT = "#94A3B8"
ACCENT_BLUE = "#38BDF8"
ACCENT_AMBER = "#F59E0B"
ACCENT_CORAL = "#FB7185"


def _apply_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": DARK_BG,
        "axes.facecolor": CARD_BG,
        "axes.edgecolor": "#2D3648",
        "axes.labelcolor": TEXT_COLOR,
        "text.color": TEXT_COLOR,
        "xtick.color": MUTED_TEXT,
        "ytick.color": TEXT_COLOR,
        "grid.color": "#2A3241",
        "grid.alpha": 0.6,
        "font.family": "sans-serif",
        "font.size": 10,
    })


def plot_top_10_artists(artists_df: pd.DataFrame) -> None:
    top10 = artists_df.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=180)

    bars = ax.barh(
        top10["artist_name"],
        top10["total_streams"] / 1e9,
        color=SPOTIFY_GREEN,
        edgecolor="#4ADE80",
        linewidth=0.8,
        height=0.66,
    )
    for bar, (_, row) in zip(bars, top10.iterrows()):
        val_b = row["total_streams"] / 1e9
        ax.text(
            val_b + 0.35,
            bar.get_y() + bar.get_height() / 2,
            f"{val_b:.2f}B  ({row['stream_share_pct']:.1f}% | {int(row['track_count'])} tracks | Pop {row['avg_popularity']:.1f})",
            va="center",
            fontsize=8.8,
            color=TEXT_COLOR,
        )

    ax.set_xlim(0, top10["total_streams"].max() / 1e9 * 1.42)
    ax.set_xlabel("Total Streams (Billions)", fontweight="bold")
    ax.set_title("Top 10 Artists by Total Streams (2015–2025 Catalog)", fontsize=13.5, fontweight="bold", pad=14)
    ax.grid(axis="x", linestyle="--")
    ax.set_axisbelow(True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "top_10_artists_streams.png", facecolor=DARK_BG)
    plt.close(fig)


def plot_genre_performance(genre_df: pd.DataFrame) -> None:
    gdf = genre_df.sort_values("total_streams", ascending=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.8), dpi=180)

    ax1.barh(gdf["genre"], gdf["total_streams"] / 1e9, color=ACCENT_BLUE, height=0.62)
    for i, (_, r) in enumerate(gdf.iterrows()):
        ax1.text(r["total_streams"] / 1e9 + 0.8, i, f"{r['total_streams']/1e9:.1f}B ({r['stream_share_pct']:.1f}%)", va="center", fontsize=8.8)
    ax1.set_xlim(0, gdf["total_streams"].max() / 1e9 * 1.32)
    ax1.set_title("Total Streams & Market Share by Genre", fontsize=12, fontweight="bold", pad=10)
    ax1.set_xlabel("Total Streams (Billions)")
    ax1.grid(axis="x", linestyle="--")
    ax1.set_axisbelow(True)

    y_pos = np.arange(len(gdf))
    ax2.barh(y_pos - 0.18, gdf["avg_popularity"], height=0.34, color=SPOTIFY_GREEN, label="Avg Popularity (0-100)")
    ax2.barh(y_pos + 0.18, gdf["avg_danceability"] * 100, height=0.34, color=ACCENT_AMBER, label="Avg Danceability (x100)")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(gdf["genre"])
    ax2.set_xlim(0, 98)
    ax2.set_xlabel("Score (0–100 Scale)")
    ax2.set_title("Genre Popularity vs Danceability Profile", fontsize=12, fontweight="bold", pad=10)
    ax2.legend(loc="lower right", frameon=True, facecolor=DARK_BG, edgecolor="#334155")
    ax2.grid(axis="x", linestyle="--")
    ax2.set_axisbelow(True)

    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "genre_streams_and_popularity.png", facecolor=DARK_BG)
    plt.close(fig)


def plot_yearly_trends(yearly_df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.5), dpi=180)

    years = yearly_df["release_year"]
    ax1.plot(years, yearly_df["avg_danceability"], marker="o", linewidth=2.4, color=SPOTIFY_GREEN, label="Danceability")
    ax1.plot(years, yearly_df["avg_energy"], marker="s", linewidth=2.2, color=ACCENT_BLUE, label="Energy")
    ax1.plot(years, yearly_df["avg_valence"], marker="^", linewidth=2.2, color=ACCENT_AMBER, label="Valence")
    ax1.plot(years, yearly_df["avg_acousticness"], marker="d", linewidth=2.0, color=ACCENT_CORAL, label="Acousticness")
    ax1.set_ylim(0.15, 0.80)
    ax1.set_title("Audio Feature Evolution (2015–2025)", fontsize=12, fontweight="bold", pad=10)
    ax1.set_xlabel("Release Year")
    ax1.set_ylabel("Mean Feature Score (0–1)")
    ax1.grid(True, linestyle="--")
    ax1.legend(loc="center right", frameon=True, facecolor=DARK_BG, edgecolor="#334155")

    ax2.plot(years, yearly_df["avg_duration_sec"], marker="o", linewidth=2.6, color=ACCENT_CORAL, label="Avg Track Duration (sec)")
    ax2_twin = ax2.twinx()
    ax2_twin.plot(years, yearly_df["avg_popularity"], marker="s", linewidth=2.4, linestyle="--", color=SPOTIFY_GREEN, label="Avg Popularity")

    ax2.set_title("Track Duration Compression vs Popularity", fontsize=12, fontweight="bold", pad=10)
    ax2.set_xlabel("Release Year")
    ax2.set_ylabel("Average Duration (Seconds)", color=ACCENT_CORAL)
    ax2_twin.set_ylabel("Average Popularity (0–100)", color=SPOTIFY_GREEN)
    ax2.grid(True, linestyle="--")

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper center", frameon=True, facecolor=DARK_BG, edgecolor="#334155")

    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "yearly_audio_feature_trends.png", facecolor=DARK_BG)
    plt.close(fig)


def plot_correlations(corr_df: pd.DataFrame, fact_df: pd.DataFrame) -> None:
    cdf = corr_df.sort_values("pearson_r", ascending=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8), dpi=180, gridspec_kw={"width_ratios": [1.05, 1.15]})

    colors = [SPOTIFY_GREEN if r >= 0 else ACCENT_CORAL for r in cdf["pearson_r"]]
    bars = ax1.barh(cdf["feature"], cdf["pearson_r"], color=colors, height=0.62)
    ax1.axvline(0, color=MUTED_TEXT, linewidth=1.0)
    for bar, r_val in zip(bars, cdf["pearson_r"]):
        offset = 0.02 if r_val >= 0 else -0.02
        ha = "left" if r_val >= 0 else "right"
        ax1.text(r_val + offset, bar.get_y() + bar.get_height() / 2, f"{r_val:+.3f}", va="center", ha=ha, fontsize=8.8)
    ax1.set_xlim(-0.72, 0.72)
    ax1.set_xlabel("Pearson Correlation with Popularity (r)")
    ax1.set_title("Audio Features Correlated with Track Popularity", fontsize=12, fontweight="bold", pad=10)
    ax1.grid(axis="x", linestyle="--")
    ax1.set_axisbelow(True)

    heat_cols = ["popularity", "loudness", "danceability", "energy", "valence", "speechiness", "acousticness", "instrumentalness", "duration_sec"]
    corr_mat = fact_df[heat_cols].corr()
    sns.heatmap(
        corr_mat,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        center=0,
        vmin=-0.8,
        vmax=0.8,
        ax=ax2,
        cbar_kws={"shrink": 0.82},
        annot_kws={"size": 7.8},
    )
    ax2.set_title("Audio Feature Correlation Matrix", fontsize=12, fontweight="bold", pad=10)
    ax2.tick_params(axis="x", rotation=35)

    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "audio_feature_popularity_correlations.png", facecolor=DARK_BG)
    plt.close(fig)


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    _apply_style()

    artists_df = pd.read_csv(PROCESSED_DIR / "top_artists_summary.csv")
    genre_df = pd.read_csv(PROCESSED_DIR / "genre_summary.csv")
    yearly_df = pd.read_csv(PROCESSED_DIR / "yearly_feature_trends.csv")
    corr_df = pd.read_csv(PROCESSED_DIR / "feature_popularity_correlations.csv")
    fact_df = pd.read_csv(PROCESSED_DIR / "fact_tracks.csv")

    plot_top_10_artists(artists_df)
    plot_genre_performance(genre_df)
    plot_yearly_trends(yearly_df)
    plot_correlations(corr_df, fact_df)
    print(f"Generated 4 charts in {FIGURES_DIR}")


if __name__ == "__main__":
    main()
