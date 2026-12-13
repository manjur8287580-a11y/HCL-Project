// ============================================================================
// Project 23: Music Streaming Trends Analysis — Power Query (M) Import Script
// Update `ProjectRoot` parameter to your local repository path.
// ============================================================================

let
    ProjectRoot = "C:\Projects\music-streaming-trends-analysis\data\processed\",

    LoadFactTracks = Csv.Document(File.Contents(ProjectRoot & "fact_tracks.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedFact = Table.PromoteHeaders(LoadFactTracks, [PromoteAllScalars=true]),
    TypedFact = Table.TransformColumnTypes(PromotedFact, {
        {"track_key", Int64.Type},
        {"track_id", type text},
        {"track_name", type text},
        {"album_id", type text},
        {"album_name", type text},
        {"artist_key", Int64.Type},
        {"genre_key", Int64.Type},
        {"date_key", Int64.Type},
        {"date_quality_flag", type text},
        {"release_year", Int64.Type},
        {"streams", Int64.Type},
        {"popularity", Int64.Type},
        {"popularity_tier", type text},
        {"danceability", type number},
        {"energy", type number},
        {"valence", type number},
        {"tempo", type number},
        {"acousticness", type number},
        {"instrumentalness", type number},
        {"liveness", type number},
        {"speechiness", type number},
        {"loudness", type number},
        {"duration_ms", Int64.Type},
        {"duration_sec", type number},
        {"duration_min", type number},
        {"explicit", Int64.Type},
        {"playlist_adds", Int64.Type}
    })
in
    TypedFact
