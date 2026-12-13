"""Build self-contained interactive Plotly web dashboard at `docs/index.html`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
PAYLOAD_PATH = ROOT_DIR / "data" / "processed" / "dashboard_payload.json"
OUT_HTML = ROOT_DIR / "docs" / "index.html"


def build_compact_client_data(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Compress track records into columnar/compact arrays so docs/index.html stays fast & small."""
    genres = sorted({t["genre"] for t in payload["tracks"]})
    genre_idx = {g: i for i, g in enumerate(genres)}

    tiers = ["Viral Hit (80-100)", "Mainstream (60-79)", "Rising (40-59)", "Niche (<40)"]
    tier_idx = {t: i for i, t in enumerate(tiers)}

    artists = sorted({t["artist_name"] for t in payload["tracks"]})
    artist_idx = {a: i for i, a in enumerate(artists)}

    # [track_name, artist_idx, genre_idx, release_year_or_0, streams, popularity, tier_idx,
    #  danceability, energy, valence, tempo, acousticness, instrumentalness, speechiness, loudness, duration_sec, explicit]
    compact_tracks: List[List[Any]] = []
    for t in payload["tracks"]:
        ry = int(t["release_year"]) if t["release_year"] is not None else 0
        compact_tracks.append([
            t["track_name"],
            artist_idx[t["artist_name"]],
            genre_idx[t["genre"]],
            ry,
            int(t["streams"]),
            int(t["popularity"]),
            tier_idx[t["popularity_tier"]],
            round(float(t["danceability"]), 3),
            round(float(t["energy"]), 3),
            round(float(t["valence"]), 3),
            round(float(t["tempo"]), 1),
            round(float(t["acousticness"]), 3),
            round(float(t["instrumentalness"]), 3),
            round(float(t["speechiness"]), 3),
            round(float(t["loudness"]), 2),
            round(float(t["duration_sec"]), 1),
            int(t["explicit"]),
        ])

    return {
        "kpis": payload["kpis"],
        "parity": payload["parity"],
        "date_quality_breakdown": payload["date_quality_breakdown"],
        "genres_list": genres,
        "tiers_list": tiers,
        "artists_list": artists,
        "tracks": compact_tracks,
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Music Streaming Trends Analysis | Spotify Audio & Artist Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {
      --bg: #0b0e14;
      --card: #141923;
      --card-border: #232b3b;
      --accent: #1db954;
      --accent-soft: rgba(29, 185, 84, 0.16);
      --blue: #38bdf8;
      --amber: #f59e0b;
      --coral: #fb7185;
      --text: #f1f5f9;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .container { max-width: 1440px; margin: 0 auto; padding: 20px 24px 48px; }
    header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 16px; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid var(--card-border);
    }
    .title-block h1 { font-size: 1.65rem; font-weight: 700; letter-spacing: -0.02em; }
    .title-block p { color: var(--muted); font-size: 0.92rem; margin-top: 4px; }
    .badge-row { display: flex; flex-wrap: wrap; gap: 8px; }
    .badge {
      background: var(--accent-soft); color: #4ade80; border: 1px solid rgba(29, 185, 84, 0.35);
      padding: 5px 11px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
    }
    .slicers {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 12px; background: var(--card); border: 1px solid var(--card-border);
      border-radius: 12px; padding: 14px 16px; margin-bottom: 20px;
    }
    .slicer-group label {
      display: block; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--muted); margin-bottom: 5px; font-weight: 600;
    }
    select, button {
      width: 100%; background: #0f141d; color: var(--text); border: 1px solid #2c364b;
      border-radius: 8px; padding: 8px 10px; font-size: 0.88rem; outline: none;
    }
    select:focus { border-color: var(--accent); }
    button.reset-btn {
      background: var(--accent); color: #052e16; font-weight: 700; border: none;
      cursor: pointer; margin-top: 20px; transition: opacity 0.15s ease;
    }
    button.reset-btn:hover { opacity: 0.9; }
    .kpi-grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
      gap: 14px; margin-bottom: 20px;
    }
    .kpi-card {
      background: var(--card); border: 1px solid var(--card-border); border-radius: 12px;
      padding: 16px 18px; position: relative; overflow: hidden;
    }
    .kpi-card::before {
      content: ""; position: absolute; top: 0; left: 0; width: 100%; height: 3px;
      background: var(--accent);
    }
    .kpi-label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .kpi-value { font-size: 1.55rem; font-weight: 700; margin-top: 6px; }
    .kpi-sub { font-size: 0.78rem; color: var(--muted); margin-top: 4px; }
    .grid-2 {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(540px, 1fr));
      gap: 18px; margin-bottom: 18px;
    }
    .panel {
      background: var(--card); border: 1px solid var(--card-border); border-radius: 12px;
      padding: 16px 18px;
    }
    .panel-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      margin-bottom: 10px;
    }
    .panel-title { font-size: 1.02rem; font-weight: 650; }
    .panel-sub { font-size: 0.8rem; color: var(--muted); }
    .chart-box { width: 100%; height: 370px; }
    .table-wrap { overflow-x: auto; max-height: 410px; }
    table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
    th, td { padding: 9px 10px; text-align: left; border-bottom: 1px solid #202837; white-space: nowrap; }
    th {
      position: sticky; top: 0; background: #18202c; color: var(--muted);
      font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em;
    }
    tr:hover td { background: rgba(255, 255, 255, 0.03); }
    .pill {
      display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; font-weight: 600;
      background: rgba(56, 189, 248, 0.14); color: #7dd3fc;
    }
    .pill-explicit { background: rgba(251, 113, 133, 0.16); color: #fda4af; }
    footer {
      margin-top: 24px; padding-top: 14px; border-top: 1px solid var(--card-border);
      color: var(--muted); font-size: 0.82rem; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
    }
    @media (max-width: 640px) {
      .grid-2 { grid-template-columns: 1fr; }
      .chart-box { height: 320px; }
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="title-block">
        <h1>Music Streaming Trends Analysis</h1>
        <p>Spotify Catalog Analytics (2015–2025) &middot; Star Schema &middot; Python + Oracle/SQLite 100% Verified</p>
      </div>
      <div class="badge-row">
        <span class="badge">10,095 Raw &rarr; 10,000 Clean Tracks</span>
        <span class="badge">50 Outliers Quarantined &middot; 45 Deduped</span>
        <span class="badge">10/10 Top Artists Verified</span>
      </div>
    </header>

    <section class="slicers" aria-label="Dashboard Filters">
      <div class="slicer-group">
        <label for="fGenre">Genre</label>
        <select id="fGenre"><option value="ALL">All Genres (8)</option></select>
      </div>
      <div class="slicer-group">
        <label for="fArtist">Artist Drill-Down</label>
        <select id="fArtist"><option value="ALL">All Artists (60)</option></select>
      </div>
      <div class="slicer-group">
        <label for="fYearStart">Release Year From</label>
        <select id="fYearStart"></select>
      </div>
      <div class="slicer-group">
        <label for="fYearEnd">Release Year To</label>
        <select id="fYearEnd"></select>
      </div>
      <div class="slicer-group">
        <label for="fTier">Popularity Tier</label>
        <select id="fTier"><option value="ALL">All Popularity Tiers</option></select>
      </div>
      <div class="slicer-group">
        <label for="fExplicit">Explicit Flag</label>
        <select id="fExplicit">
          <option value="ALL">All Tracks</option>
          <option value="0">Clean Only</option>
          <option value="1">Explicit Only</option>
        </select>
      </div>
      <div class="slicer-group">
        <button class="reset-btn" id="resetBtn" type="button">Reset Filters</button>
      </div>
    </section>

    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Filtered Tracks</div>
        <div class="kpi-value" id="kpiTracks">-</div>
        <div class="kpi-sub" id="kpiArtistsSub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Streams</div>
        <div class="kpi-value" id="kpiStreams">-</div>
        <div class="kpi-sub" id="kpiAvgStreamsSub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Popularity</div>
        <div class="kpi-value" id="kpiPop">-</div>
        <div class="kpi-sub">Scale 0–100</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Danceability</div>
        <div class="kpi-value" id="kpiDance">-</div>
        <div class="kpi-sub" id="kpiEnergySub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Track Duration</div>
        <div class="kpi-value" id="kpiDuration">-</div>
        <div class="kpi-sub" id="kpiExplicitSub">-</div>
      </div>
    </section>

    <div class="grid-2">
      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Top 10 Artists by Total Streams</div>
            <div class="panel-sub">Ranked by cumulative streams in active filter slice</div>
          </div>
        </div>
        <div id="chartTopArtists" class="chart-box"></div>
      </div>
      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Genre Streams &amp; Avg Popularity</div>
            <div class="panel-sub">Stream share (bars) vs popularity score (markers)</div>
          </div>
        </div>
        <div id="chartGenres" class="chart-box"></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Yearly Audio-Feature Evolution (2015–2025)</div>
            <div class="panel-sub">Excludes 40 tracks with Missing/Invalid release dates (date_key = -1)</div>
          </div>
        </div>
        <div id="chartYearly" class="chart-box"></div>
      </div>
      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Audio Feature Correlations with Popularity</div>
            <div class="panel-sub">Live Pearson r computed across filtered tracks</div>
          </div>
        </div>
        <div id="chartCorrelations" class="chart-box"></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Feature vs Popularity Scatter Explorer</div>
            <div class="panel-sub">Inspect relationship between audio feature &amp; popularity (sampled up to 1,500 tracks)</div>
          </div>
          <select id="scatterFeat" style="width: 170px;">
            <option value="14">Loudness (dB)</option>
            <option value="7">Danceability</option>
            <option value="8">Energy</option>
            <option value="11">Acousticness</option>
            <option value="15">Duration (sec)</option>
            <option value="12">Instrumentalness</option>
            <option value="9">Valence</option>
            <option value="10">Tempo (BPM)</option>
          </select>
        </div>
        <div id="chartScatter" class="chart-box"></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <div class="panel-title">Top 25 Tracks Drill-Down</div>
            <div class="panel-sub">Highest-stream tracks matching active slicers</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Track</th>
                <th>Artist</th>
                <th>Genre</th>
                <th>Year</th>
                <th>Streams</th>
                <th>Pop</th>
                <th>Dance</th>
                <th>Type</th>
              </tr>
            </thead>
            <tbody id="topTracksBody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <footer>
      <span>Data Pipeline: 10,095 raw rows &rarr; 50 quarantined + 45 deduplicated &rarr; 10,000 clean tracks (SQLite &amp; Scalar Parity 100%).</span>
      <span>Project 23 &middot; Music Streaming Trends Analysis</span>
    </footer>
  </div>

  <script>
    const DATA = __PAYLOAD_JSON__;
    const GENRES = DATA.genres_list;
    const ARTISTS = DATA.artists_list;
    const TIERS = DATA.tiers_list;
    const TRACKS = DATA.tracks;

    const PLOTLY_LAYOUT_BASE = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "#111620",
      font: { color: "#e2e8f0", size: 11.5 },
      margin: { l: 55, r: 24, t: 20, b: 45 },
      xaxis: { gridcolor: "#1f2937", zerolinecolor: "#334155" },
      yaxis: { gridcolor: "#1f2937", zerolinecolor: "#334155" },
    };
    const PLOTLY_CFG = { responsive: true, displayModeBar: false };

    function fmtStreams(n) {
      if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
      if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
      if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
      return String(n);
    }

    function pearson(xs, ys) {
      const n = xs.length;
      if (n < 3) return 0;
      let sx = 0, sy = 0;
      for (let i = 0; i < n; i++) { sx += xs[i]; sy += ys[i]; }
      const mx = sx / n, my = sy / n;
      let num = 0, dx = 0, dy = 0;
      for (let i = 0; i < n; i++) {
        const vx = xs[i] - mx, vy = ys[i] - my;
        num += vx * vy; dx += vx * vx; dy += vy * vy;
      }
      const den = Math.sqrt(dx * dy);
      return den === 0 ? 0 : num / den;
    }

    function initControls() {
      const fGenre = document.getElementById("fGenre");
      GENRES.forEach((g, idx) => {
        const opt = document.createElement("option");
        opt.value = String(idx); opt.textContent = g;
        fGenre.appendChild(opt);
      });

      const fArtist = document.getElementById("fArtist");
      ARTISTS.forEach((a, idx) => {
        const opt = document.createElement("option");
        opt.value = String(idx); opt.textContent = a;
        fArtist.appendChild(opt);
      });

      const fTier = document.getElementById("fTier");
      TIERS.forEach((t, idx) => {
        const opt = document.createElement("option");
        opt.value = String(idx); opt.textContent = t;
        fTier.appendChild(opt);
      });

      const ys = document.getElementById("fYearStart");
      const ye = document.getElementById("fYearEnd");
      for (let y = 2015; y <= 2025; y++) {
        const o1 = document.createElement("option"); o1.value = String(y); o1.textContent = String(y);
        const o2 = document.createElement("option"); o2.value = String(y); o2.textContent = String(y);
        ys.appendChild(o1); ye.appendChild(o2);
      }
      ys.value = "2015"; ye.value = "2025";

      ["fGenre", "fArtist", "fYearStart", "fYearEnd", "fTier", "fExplicit", "scatterFeat"].forEach(id => {
        document.getElementById(id).addEventListener("change", renderAll);
      });
      document.getElementById("resetBtn").addEventListener("click", () => {
        fGenre.value = "ALL";
        fArtist.value = "ALL";
        ys.value = "2015";
        ye.value = "2025";
        fTier.value = "ALL";
        document.getElementById("fExplicit").value = "ALL";
        renderAll();
      });
    }

    function getFilteredTracks() {
      const gVal = document.getElementById("fGenre").value;
      const aVal = document.getElementById("fArtist").value;
      const yStart = parseInt(document.getElementById("fYearStart").value, 10);
      const yEnd = parseInt(document.getElementById("fYearEnd").value, 10);
      const tVal = document.getElementById("fTier").value;
      const eVal = document.getElementById("fExplicit").value;
      const includeUnknownYear = (yStart === 2015 && yEnd === 2025);

      return TRACKS.filter(t => {
        if (gVal !== "ALL" && t[2] !== parseInt(gVal, 10)) return false;
        if (aVal !== "ALL" && t[1] !== parseInt(aVal, 10)) return false;
        if (tVal !== "ALL" && t[6] !== parseInt(tVal, 10)) return false;
        if (eVal !== "ALL" && t[16] !== parseInt(eVal, 10)) return false;
        const ry = t[3];
        if (ry === 0) {
          if (!includeUnknownYear) return false;
        } else {
          if (ry < yStart || ry > yEnd) return false;
        }
        return true;
      });
    }

    function renderAll() {
      const rows = getFilteredTracks();
      const n = rows.length;
      let totalStreams = 0, sumPop = 0, sumDance = 0, sumEnergy = 0, sumDur = 0, sumExp = 0;
      const artistSet = new Set();

      const artistAgg = new Map();
      const genreAgg = new Map();
      const yearAgg = new Map();

      for (let i = 0; i < n; i++) {
        const t = rows[i];
        const aIdx = t[1], gIdx = t[2], yr = t[3], str = t[4], pop = t[5];
        const dance = t[7], eng = t[8], val = t[9], aco = t[11], dur = t[15], exp = t[16];

        totalStreams += str;
        sumPop += pop;
        sumDance += dance;
        sumEnergy += eng;
        sumDur += dur;
        sumExp += exp;
        artistSet.add(aIdx);

        if (!artistAgg.has(aIdx)) artistAgg.set(aIdx, { streams: 0, count: 0, pop: 0 });
        const aa = artistAgg.get(aIdx);
        aa.streams += str; aa.count += 1; aa.pop += pop;

        if (!genreAgg.has(gIdx)) genreAgg.set(gIdx, { streams: 0, count: 0, pop: 0 });
        const ga = genreAgg.get(gIdx);
        ga.streams += str; ga.count += 1; ga.pop += pop;

        if (yr > 0) {
          if (!yearAgg.has(yr)) yearAgg.set(yr, { count: 0, dance: 0, eng: 0, val: 0, aco: 0, dur: 0 });
          const ya = yearAgg.get(yr);
          ya.count += 1; ya.dance += dance; ya.eng += eng; ya.val += val; ya.aco += aco; ya.dur += dur;
        }
      }

      document.getElementById("kpiTracks").textContent = n.toLocaleString();
      document.getElementById("kpiArtistsSub").textContent = `${artistSet.size} active artists`;
      document.getElementById("kpiStreams").textContent = fmtStreams(totalStreams);
      document.getElementById("kpiAvgStreamsSub").textContent = n ? `${fmtStreams(totalStreams / n)} avg / track` : "-";
      document.getElementById("kpiPop").textContent = n ? (sumPop / n).toFixed(2) : "-";
      document.getElementById("kpiDance").textContent = n ? (sumDance / n).toFixed(3) : "-";
      document.getElementById("kpiEnergySub").textContent = n ? `Avg Energy: ${(sumEnergy / n).toFixed(3)}` : "-";
      document.getElementById("kpiDuration").textContent = n ? `${(sumDur / n).toFixed(1)}s` : "-";
      document.getElementById("kpiExplicitSub").textContent = n ? `Explicit: ${((sumExp / n) * 100).toFixed(1)}%` : "-";

      // 1. Top 10 Artists
      const topArtists = Array.from(artistAgg.entries())
        .map(([idx, s]) => ({ name: ARTISTS[idx], streams: s.streams, count: s.count, avgPop: s.pop / s.count }))
        .sort((a, b) => b.streams - a.streams)
        .slice(0, 10)
        .reverse();

      Plotly.react("chartTopArtists", [{
        type: "bar",
        orientation: "h",
        y: topArtists.map(d => d.name),
        x: topArtists.map(d => d.streams / 1e9),
        text: topArtists.map(d => `${fmtStreams(d.streams)} (${d.count} tracks)`),
        textposition: "outside",
        marker: { color: "#1db954" },
      }], {
        ...PLOTLY_LAYOUT_BASE,
        margin: { l: 125, r: 95, t: 15, b: 42 },
        xaxis: { ...PLOTLY_LAYOUT_BASE.xaxis, title: "Total Streams (Billions)" },
      }, PLOTLY_CFG);

      // 2. Genre Breakdown
      const genreList = Array.from(genreAgg.entries())
        .map(([idx, s]) => ({ genre: GENRES[idx], streams: s.streams, count: s.count, avgPop: s.pop / s.count }))
        .sort((a, b) => b.streams - a.streams);

      Plotly.react("chartGenres", [
        {
          type: "bar",
          name: "Total Streams (B)",
          x: genreList.map(g => g.genre),
          y: genreList.map(g => g.streams / 1e9),
          marker: { color: "#38bdf8" },
        },
        {
          type: "scatter",
          mode: "lines+markers",
          name: "Avg Popularity",
          yaxis: "y2",
          x: genreList.map(g => g.genre),
          y: genreList.map(g => g.avgPop),
          line: { color: "#f59e0b", width: 2.5 },
          marker: { size: 8 },
        },
      ], {
        ...PLOTLY_LAYOUT_BASE,
        margin: { l: 55, r: 50, t: 15, b: 78 },
        yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: "Streams (Billions)" },
        yaxis2: { title: "Avg Popularity", overlaying: "y", side: "right", range: [0, 85], showgrid: false },
        legend: { orientation: "h", y: 1.12 },
      }, PLOTLY_CFG);

      // 3. Yearly Audio Trends
      const yearsSorted = Array.from(yearAgg.keys()).sort((a, b) => a - b);
      Plotly.react("chartYearly", [
        {
          type: "scatter", mode: "lines+markers", name: "Danceability",
          x: yearsSorted, y: yearsSorted.map(y => yearAgg.get(y).dance / yearAgg.get(y).count),
          line: { color: "#1db954", width: 2.5 },
        },
        {
          type: "scatter", mode: "lines+markers", name: "Energy",
          x: yearsSorted, y: yearsSorted.map(y => yearAgg.get(y).eng / yearAgg.get(y).count),
          line: { color: "#38bdf8", width: 2.2 },
        },
        {
          type: "scatter", mode: "lines+markers", name: "Acousticness",
          x: yearsSorted, y: yearsSorted.map(y => yearAgg.get(y).aco / yearAgg.get(y).count),
          line: { color: "#fb7185", width: 2.2 },
        },
        {
          type: "scatter", mode: "lines+markers", name: "Avg Duration (s)", yaxis: "y2",
          x: yearsSorted, y: yearsSorted.map(y => yearAgg.get(y).dur / yearAgg.get(y).count),
          line: { color: "#f59e0b", width: 2.2, dash: "dot" },
        },
      ], {
        ...PLOTLY_LAYOUT_BASE,
        margin: { l: 55, r: 55, t: 15, b: 45 },
        yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: "Mean Audio Score (0–1)" },
        yaxis2: { title: "Duration (sec)", overlaying: "y", side: "right", showgrid: false },
        legend: { orientation: "h", y: 1.12 },
      }, PLOTLY_CFG);

      // 4. Live Correlations
      const pops = rows.map(r => r[5]);
      const corrSpecs = [
        ["Loudness", 14], ["Acousticness", 11], ["Danceability", 7],
        ["Energy", 8], ["Duration (s)", 15], ["Instrumentalness", 12],
        ["Speechiness", 13], ["Valence", 9], ["Tempo", 10],
      ];
      const corrVals = corrSpecs.map(([label, idx]) => ({
        label,
        r: pearson(rows.map(r => r[idx]), pops),
      })).sort((a, b) => a.r - b.r);

      Plotly.react("chartCorrelations", [{
        type: "bar",
        orientation: "h",
        y: corrVals.map(c => c.label),
        x: corrVals.map(c => Number(c.r.toFixed(4))),
        text: corrVals.map(c => (c.r >= 0 ? "+" : "") + c.r.toFixed(3)),
        textposition: "outside",
        marker: { color: corrVals.map(c => c.r >= 0 ? "#1db954" : "#fb7185") },
      }], {
        ...PLOTLY_LAYOUT_BASE,
        margin: { l: 115, r: 45, t: 15, b: 42 },
        xaxis: { ...PLOTLY_LAYOUT_BASE.xaxis, range: [-0.75, 0.75], title: "Pearson r vs Popularity" },
      }, PLOTLY_CFG);

      // 5. Scatter Explorer (sample up to 1,500 tracks evenly)
      const featSelect = document.getElementById("scatterFeat");
      const featIdx = parseInt(featSelect.value, 10);
      const featLabel = featSelect.options[featSelect.selectedIndex].text;
      const step = Math.max(1, Math.floor(n / 1500));
      const sampled = [];
      for (let i = 0; i < n; i += step) sampled.push(rows[i]);

      Plotly.react("chartScatter", [{
        type: "scattergl",
        mode: "markers",
        x: sampled.map(t => t[featIdx]),
        y: sampled.map(t => t[5]),
        text: sampled.map(t => `${t[0]} — ${ARTISTS[t[1]]} (${GENRES[t[2]]})`),
        marker: {
          size: 5.5,
          opacity: 0.62,
          color: sampled.map(t => t[5]),
          colorscale: "Viridis",
        },
      }], {
        ...PLOTLY_LAYOUT_BASE,
        margin: { l: 55, r: 20, t: 15, b: 45 },
        xaxis: { ...PLOTLY_LAYOUT_BASE.xaxis, title: featLabel },
        yaxis: { ...PLOTLY_LAYOUT_BASE.yaxis, title: "Popularity (0–100)" },
      }, PLOTLY_CFG);

      // 6. Top 25 Tracks Table
      const top25 = rows.slice().sort((a, b) => b[4] - a[4]).slice(0, 25);
      const tbody = document.getElementById("topTracksBody");
      tbody.innerHTML = top25.map((t, idx) => `
        <tr>
          <td>${idx + 1}</td>
          <td><strong>${t[0]}</strong></td>
          <td>${ARTISTS[t[1]]}</td>
          <td><span class="pill">${GENRES[t[2]]}</span></td>
          <td>${t[3] === 0 ? "Unknown" : t[3]}</td>
          <td>${t[4].toLocaleString()}</td>
          <td>${t[5]}</td>
          <td>${t[7].toFixed(3)}</td>
          <td>${t[16] === 1 ? '<span class="pill pill-explicit">Explicit</span>' : "Clean"}</td>
        </tr>
      `).join("");
    }

    initControls();
    renderAll();
  </script>
</body>
</html>
"""


def build_dashboard() -> Path:
    payload = json.loads(PAYLOAD_PATH.read_text(encoding="utf-8"))
    compact = build_compact_client_data(payload)
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(compact, separators=(",", ":")))
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    size_kb = OUT_HTML.stat().st_size / 1024.0
    print(f"Built interactive dashboard: {OUT_HTML} ({size_kb:.1f} KB)")
    return OUT_HTML


if __name__ == "__main__":
    build_dashboard()
