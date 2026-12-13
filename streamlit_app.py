"""Interactive Streamlit Dashboard for Project 23: Music Streaming Trends Analysis."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

st.set_page_config(
    page_title="Music Streaming Trends Analysis",
    page_icon="🎵",
    layout="wide",
)


@st.cache_data
def load_star_schema() -> pd.DataFrame:
    fact_path = PROCESSED_DIR / "fact_tracks.csv"
    if not fact_path.exists():
        from src.music_pipeline import run_pipeline
        run_pipeline()

    fact = pd.read_csv(PROCESSED_DIR / "fact_tracks.csv")
    dim_artist = pd.read_csv(PROCESSED_DIR / "dim_artist.csv")
    dim_genre = pd.read_csv(PROCESSED_DIR / "dim_genre.csv")
    merged = (
        fact.merge(dim_artist[["artist_key", "artist_name", "artist_country"]], on="artist_key", how="left")
        .merge(dim_genre[["genre_key", "genre_name"]], on="genre_key", how="left")
    )
    return merged


df = load_star_schema()

st.title("🎵 Music Streaming Trends Analysis (Spotify 2015–2025)")
st.caption("10,095 raw tracks → 50 outliers quarantined & 45 duplicates removed → 10,000 validated tracks")

with st.sidebar:
    st.header("Dashboard Slicers")
    genres = sorted(df["genre_name"].unique().tolist())
    sel_genres = st.multiselect("Genre", genres, default=genres)

    valid_years = sorted([int(y) for y in df["release_year"].dropna().unique()])
    year_range = st.slider("Release Year", min(valid_years), max(valid_years), (min(valid_years), max(valid_years)))
    include_unknown = st.checkbox("Include Unknown Release Dates (40 tracks)", value=True)

    tiers = ["Viral Hit (80-100)", "Mainstream (60-79)", "Rising (40-59)", "Niche (<40)"]
    sel_tiers = st.multiselect("Popularity Tier", tiers, default=tiers)

    exp_opt = st.radio("Explicit Filter", ["All", "Clean Only", "Explicit Only"], horizontal=True)

mask = (
    df["genre_name"].isin(sel_genres)
    & df["popularity_tier"].isin(sel_tiers)
)
year_mask = df["release_year"].between(year_range[0], year_range[1])
if include_unknown:
    year_mask = year_mask | df["release_year"].isna()
mask = mask & year_mask

if exp_opt == "Clean Only":
    mask = mask & (df["explicit"] == 0)
elif exp_opt == "Explicit Only":
    mask = mask & (df["explicit"] == 1)

fdf = df.loc[mask].copy()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Filtered Tracks", f"{len(fdf):,}")
c2.metric("Total Streams", f"{fdf['streams'].sum() / 1e9:.2f}B")
c3.metric("Avg Popularity", f"{fdf['popularity'].mean():.2f}" if len(fdf) else "-")
c4.metric("Avg Danceability", f"{fdf['danceability'].mean():.3f}" if len(fdf) else "-")
c5.metric("Avg Duration", f"{fdf['duration_sec'].mean():.1f}s" if len(fdf) else "-")

col_l, col_r = st.columns(2)

with col_l:
    st.subheader("Top 10 Artists by Total Streams")
    top_art = (
        fdf.groupby("artist_name", as_index=False)
        .agg(total_streams=("streams", "sum"), track_count=("track_id", "count"), avg_pop=("popularity", "mean"))
        .sort_values("total_streams", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    fig_art = px.bar(
        top_art, x=top_art["total_streams"] / 1e9, y="artist_name", orientation="h",
        text=top_art["track_count"].astype(str) + " tracks",
        color_discrete_sequence=["#1DB954"],
        labels={"x": "Total Streams (Billions)", "artist_name": "Artist"},
    )
    fig_art.update_layout(template="plotly_dark", height=390, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_art, use_container_width=True)

with col_r:
    st.subheader("Genre Streams & Popularity")
    g_df = (
        fdf.groupby("genre_name", as_index=False)
        .agg(total_streams=("streams", "sum"), avg_popularity=("popularity", "mean"))
        .sort_values("total_streams", ascending=False)
    )
    fig_gen = go.Figure()
    fig_gen.add_trace(go.Bar(x=g_df["genre_name"], y=g_df["total_streams"] / 1e9, name="Streams (B)", marker_color="#38BDF8"))
    fig_gen.add_trace(go.Scatter(x=g_df["genre_name"], y=g_df["avg_popularity"], name="Avg Pop", yaxis="y2", mode="lines+markers", line=dict(color="#F59E0B", width=3)))
    fig_gen.update_layout(
        template="plotly_dark", height=390,
        yaxis=dict(title="Streams (Billions)"),
        yaxis2=dict(title="Avg Popularity", overlaying="y", side="right", range=[0, 85]),
        margin=dict(l=10, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_gen, use_container_width=True)

col_l2, col_r2 = st.columns(2)

with col_l2:
    st.subheader("Yearly Audio-Feature Evolution")
    y_df = (
        fdf.dropna(subset=["release_year"])
        .groupby("release_year", as_index=False)
        .agg(danceability=("danceability", "mean"), energy=("energy", "mean"), acousticness=("acousticness", "mean"), duration_sec=("duration_sec", "mean"))
        .sort_values("release_year")
    )
    fig_yr = go.Figure()
    fig_yr.add_trace(go.Scatter(x=y_df["release_year"], y=y_df["danceability"], name="Danceability", line=dict(color="#1DB954", width=2.5)))
    fig_yr.add_trace(go.Scatter(x=y_df["release_year"], y=y_df["energy"], name="Energy", line=dict(color="#38BDF8", width=2.2)))
    fig_yr.add_trace(go.Scatter(x=y_df["release_year"], y=y_df["acousticness"], name="Acousticness", line=dict(color="#FB7185", width=2.2)))
    fig_yr.add_trace(go.Scatter(x=y_df["release_year"], y=y_df["duration_sec"], name="Duration (s)", yaxis="y2", line=dict(color="#F59E0B", dash="dot")))
    fig_yr.update_layout(
        template="plotly_dark", height=380,
        yaxis=dict(title="Mean Feature (0-1)"),
        yaxis2=dict(title="Duration (s)", overlaying="y", side="right"),
        margin=dict(l=10, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_yr, use_container_width=True)

with col_r2:
    st.subheader("Audio Feature Correlations with Popularity")
    feats = ["loudness", "acousticness", "danceability", "energy", "duration_sec", "instrumentalness", "speechiness", "valence", "tempo"]
    corr_rows = []
    if len(fdf) > 2:
        for ft in feats:
            r_val, _ = stats.pearsonr(fdf[ft], fdf["popularity"])
            corr_rows.append({"feature": ft, "pearson_r": round(float(r_val), 4)})
    c_df = pd.DataFrame(corr_rows).sort_values("pearson_r")
    fig_corr = px.bar(
        c_df, x="pearson_r", y="feature", orientation="h",
        color=c_df["pearson_r"] >= 0,
        color_discrete_map={True: "#1DB954", False: "#FB7185"},
        labels={"pearson_r": "Pearson r", "feature": "Audio Feature"},
    )
    fig_corr.update_layout(template="plotly_dark", showlegend=False, height=380, xaxis=dict(range=[-0.75, 0.75]), margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_corr, use_container_width=True)

st.subheader("Top 25 Tracks Drill-Down")
st.dataframe(
    fdf.sort_values("streams", ascending=False)[
        ["track_name", "artist_name", "genre_name", "release_year", "streams", "popularity", "danceability", "energy", "duration_sec"]
    ].head(25),
    use_container_width=True,
)
