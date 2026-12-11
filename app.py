"""Streamlit dashboard: UK Top 50 market structure, artist diversity and localisation."""
import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analysis as an

BLUE, ORANGE, AQUA, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#b8b7b2"

st.set_page_config(page_title="UK Top 50 Market Structure", layout="wide")


@st.cache_data
def get_data():
    return an.load_data()


def show(fig, percent_axis=None):
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
    if percent_axis == "y":
        fig.update_yaxes(tickformat=".0%")
    elif percent_axis == "x":
        fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(fig, width="stretch")


def split_bar(data, column, title, order, colors):
    """Share of each category in the Top 10, positions 11-50 and the full Top 50."""
    both = pd.concat([data, data.assign(rank_group="All Top 50")], ignore_index=True)
    table = an.share_table(both, "rank_group", column)
    long = table.reset_index().melt("rank_group", var_name=column, value_name="share")
    fig = px.bar(long, x="rank_group", y="share", color=column, barmode="group", title=title,
                 category_orders={"rank_group": ["Top 10", "11-50", "All Top 50"], column: order},
                 color_discrete_sequence=colors, text_auto=".0%",
                 labels={"rank_group": "", "share": "Share of entries"})
    show(fig, "y")


def network_figure(edges, max_pairs):
    edges = edges.head(max_pairs)
    graph = nx.Graph()
    for row in edges.itertuples():
        graph.add_edge(row.source, row.target, entries=row.entries, tracks=row.tracks)
    pos = nx.spring_layout(graph, seed=7, k=0.9, iterations=100)
    xs, ys = [], []
    for a, b in graph.edges():
        xs += [pos[a][0], pos[b][0], None]
        ys += [pos[a][1], pos[b][1], None]
    nodes = list(graph.nodes())
    degree = dict(graph.degree())
    labelled = set(sorted(nodes, key=lambda n: (-degree[n], n))[:20])
    fig = go.Figure()
    fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color=GREY, width=1), hoverinfo="skip")
    fig.add_scatter(
        x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers+text",
        text=[n if n in labelled else "" for n in nodes], textposition="top center",
        hovertext=[f"{n}: {degree[n]} partner(s)" for n in nodes], hoverinfo="text",
        marker=dict(size=[9 + 4 * degree[n] for n in nodes], color=BLUE, line=dict(color="white", width=2)),
    )
    fig.update_layout(showlegend=False, height=650, title="Artist collaboration network")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


df, report = get_data()

# ---------------------------------------------------------------- filters
st.sidebar.header("Filters")
first, last = df["date"].min().date(), df["date"].max().date()
picked = st.sidebar.date_input("Date range", value=(first, last), min_value=first, max_value=last)
if not isinstance(picked, (list, tuple)) or len(picked) != 2:
    st.info("Select both a start date and an end date.")
    st.stop()
start, end = picked

all_artists = sorted({a for names in df["artists"] for a in names}, key=str.lower)
chosen = st.sidebar.multiselect("Artist", all_artists, placeholder="All artists")
mode = st.sidebar.radio("Track type", ["All", "Solo", "Collaboration"], horizontal=True)
types = sorted(df["album_type"].unique())
chosen_types = st.sidebar.multiselect("Album type", types, default=types)

view = df[(df["date"].dt.date >= start) & (df["date"].dt.date <= end)]
if chosen:
    wanted = set(chosen)
    view = view[view["artists"].map(lambda names: bool(wanted & set(names)))]
if mode != "All":
    view = view[view["collab_type"] == mode]
view = view[view["album_type"].isin(chosen_types)]

st.title("UK Top 50 Playlist: Market Structure")
st.caption("Artist diversity, collaboration, content and release format. Prepared for Atlantic Recording Corporation.")

if view.empty:
    st.warning("No playlist entries match these filters. Widen the date range or clear a filter.")
    st.stop()
if chosen or mode != "All" or len(chosen_types) < len(types):
    st.info("Metrics describe the filtered entries only, not the whole chart.")

k = an.kpis(view)
row1 = st.columns(4)
row1[0].metric("Artist Concentration Index (HHI)", f"{k['hhi']:.4f}",
               help="Sum of squared artist shares of all credits. Higher means more concentrated.")
row1[1].metric("Top 5 artists share", f"{k['cr5']:.1%}", help="Share of all artist credits held by the 5 biggest artists.")
row1[2].metric("Unique artists", f"{k['unique_artists']:,}")
row1[3].metric("Diversity score (daily)", f"{k['daily_unique_artists'] / (k['entries'] / k['days']):.2f}",
               help="Average unique artists per day divided by average entries per day. Can exceed 1 because of collaborations.")
row2 = st.columns(4)
row2[0].metric("Collaboration ratio", f"{k['collab_ratio']:.1%}")
row2[1].metric("Explicit content share", f"{k['explicit_share']:.1%}")
ratio = "n/a" if pd.isna(k["single_album_ratio"]) else f"{k['single_album_ratio']:.2f}"
row2[2].metric("Single : album ratio", ratio)
row2[3].metric("Content Variety Index", f"{k['variety_index']:.2f}", help="0 = no variety, 1 = perfectly balanced.")
st.caption(f"{k['entries']:,} playlist entries, {k['days']} daily snapshots, {k['unique_tracks']:,} unique tracks.")

tabs = st.tabs(["Artist dominance", "UK vs international", "Collaboration", "Explicit vs clean",
                "Album structure", "Track duration", "Trends", "Data and method"])

with tabs[0]:
    board = an.artist_leaderboard(view)
    n = st.slider("Artists to show", 5, 30, 15)
    top = board.head(n)
    fig = px.bar(top, x="appearances", y="artist_name", orientation="h", title="Artist dominance leaderboard",
                 labels={"appearances": "Playlist appearances", "artist_name": ""},
                 hover_data=["days", "tracks", "best_position"], color_discrete_sequence=[BLUE])
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=max(350, 28 * len(top)))
    show(fig)
    daily = an.credits(view).groupby("date")["artist_name"].nunique().reset_index()
    show(px.line(daily, x="date", y="artist_name", title="Unique artists per day",
                 labels={"date": "", "artist_name": "Unique artists"}, color_discrete_sequence=[BLUE]))
    st.dataframe(board, hide_index=True, width="stretch", column_config={
        "share_of_credits": st.column_config.NumberColumn(format="percent"),
        "avg_position": st.column_config.NumberColumn(format="%.1f")})

with tabs[1]:
    if pd.notna(k["uk_presence"]):
        st.metric("Entries featuring at least one UK artist", f"{k['uk_presence']:.1%}")
    split_bar(view, "origin", "Artist origin by rank group",
              ["UK only", "UK + international", "International only", "Unknown"], [BLUE, AQUA, ORANGE, GREY])
    c = an.credits(view)
    c["country"] = c["artist_name"].map(an.load_countries()).fillna("Unknown")
    countries = c["country"].value_counts().head(10).rename_axis("country").reset_index(name="credits")
    fig = px.bar(countries, x="credits", y="country", orientation="h", title="Artist credits by country (top 10)",
                 labels={"country": ""}, color_discrete_sequence=[BLUE])
    fig.update_yaxes(autorange="reversed")
    show(fig)
    st.caption("Nationality is a manually compiled lookup (data/artist_countries.csv), not part of the source data.")

with tabs[2]:
    st.metric("Average artists per song", f"{k['avg_artists']:.2f}")
    split_bar(view, "collab_type", "Solo vs collaboration by rank group", ["Solo", "Collaboration"], [BLUE, ORANGE])
    sizes = view["n_artists"].value_counts().sort_index().rename_axis("artists").reset_index(name="entries")
    show(px.bar(sizes, x="artists", y="entries", title="Number of credited artists per entry",
                color_discrete_sequence=[BLUE]).update_xaxes(dtick=1))
    edges = an.collaboration_edges(view)
    if edges.empty:
        st.info("There are no collaborations in this selection.")
    else:
        limit = len(edges)
        max_pairs = st.slider("Artist pairs in the network", 5, limit, min(60, limit)) if limit > 5 else limit
        show(network_figure(edges, max_pairs))
        st.caption("Lines join artists credited on the same track. Larger dots have more partners in the graph. "
                   "Only the best-connected artists are labelled; hover for the rest.")
        st.dataframe(edges, hide_index=True, width="stretch")

with tabs[3]:
    split_bar(view, "content", "Explicit vs clean by rank group", ["Clean", "Explicit"], [BLUE, ORANGE])
    by_pos = view.groupby("position")["is_explicit"].mean().reset_index()
    fig = px.bar(by_pos, x="position", y="is_explicit", title="Explicit share at each chart position",
                 labels={"is_explicit": "Explicit share"}, color_discrete_sequence=[ORANGE])
    show(fig, "y")
    tracks = an.track_table(view)
    tracks["content"] = tracks["is_explicit"].map({True: "Explicit", False: "Clean"})
    summary = tracks.groupby("content").agg(tracks=("song", "size"), median_days=("days", "median"),
                                            median_avg_position=("avg_position", "median")).reset_index()
    st.subheader("Track-level comparison")
    st.dataframe(summary, hide_index=True, width="stretch")
    st.caption("Chart data shows what was streamed, not why. It cannot measure listener sensitivity directly.")

with tabs[4]:
    split_bar(view, "album_type", "Release format by rank group", ["album", "single", "compilation"], [BLUE, ORANGE, AQUA])
    split_bar(view.assign(size=view["size_bucket"].astype(str)), "size", "Album size (total tracks) by rank group",
              an.SIZE_LABELS, ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#0d366b"])
    tracks = an.track_table(view)
    summary = tracks.groupby("album_type").agg(tracks=("song", "size"), median_days=("days", "median"),
                                               median_avg_position=("avg_position", "median")).reset_index()
    st.subheader("Chart longevity by format")
    st.dataframe(summary, hide_index=True, width="stretch")

with tabs[5]:
    st.metric("Average duration (minutes)", f"{k['avg_duration']:.2f}")
    show(px.histogram(view, x="duration_min", nbins=50, title="Duration distribution",
                      labels={"duration_min": "Minutes"}, color_discrete_sequence=[BLUE]))
    rated = view[view["popularity"] > 0].copy()
    if rated.empty:
        st.info("No popularity scores in this selection.")
    else:
        rated["duration"] = rated["duration_bucket"].astype(str)
        rated["popularity_range"] = rated["popularity_bucket"].astype(str)
        table = an.share_table(rated, "duration", "popularity_range")
        table = table.reindex(index=an.DURATION_LABELS, columns=an.POP_LABELS).dropna(how="all").fillna(0)
        show(px.imshow(table, text_auto=".0%", color_continuous_scale="Blues", aspect="auto",
                       title="Popularity mix within each duration band",
                       labels=dict(x="Popularity score", y="Duration", color="Share")))
    split_bar(view.assign(duration=view["duration_bucket"].astype(str)), "duration", "Duration bands by rank group",
              an.DURATION_LABELS, ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#0d366b"])

with tabs[6]:
    m = an.monthly(view)
    charts = [("uk_presence", "Entries featuring a UK artist", True), ("cr5", "Top 5 artists share", True),
              ("collab_ratio", "Collaboration ratio", True), ("explicit_share", "Explicit share", True),
              ("single_share", "Singles share", True), ("variety_index", "Content Variety Index", False)]
    cols = st.columns(2)
    for i, (col, title, pct) in enumerate(charts):
        with cols[i % 2]:
            fig = px.line(m, x="month", y=col, title=title, markers=True,
                          labels={"month": "", col: ""}, color_discrete_sequence=[BLUE])
            fig.update_yaxes(rangemode="tozero")
            show(fig, "y" if pct else None)
    st.caption("The first and last months in a selection may be partial.")

with tabs[7]:
    st.subheader("Data validation (full dataset)")
    st.markdown(
        f"- Raw rows: {report['raw_rows']:,}; rows after cleaning: {report['clean_rows']:,}\n"
        f"- Repeated date and position rows removed: {report['duplicate_rows_removed']}\n"
        f"- Daily snapshots: {report['days']}; days without exactly 50 entries: {report['incomplete_days']}\n"
        f"- Missing dates: {', '.join(report['missing_dates']) or 'none'}\n"
        f"- Rows with popularity 0 (left out of popularity analysis): {report['zero_popularity_rows']}")
    st.subheader("Filtered data")
    export = view.drop(columns=["artists", "track_id", "album_cover_url"])
    export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    st.dataframe(export.head(1000), hide_index=True, width="stretch")
    st.download_button("Download filtered data (CSV)", export.to_csv(index=False).encode("utf-8-sig"),
                       "uk_top50_filtered.csv", "text/csv")
