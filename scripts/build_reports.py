"""Build the research paper and executive summary (.docx) with figures.

Usage:  python scripts/build_reports.py [--author "Your Name"]
All figures and numbers are computed from the data; the interpretation text is written for this dataset.
"""
import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import analysis as an  # noqa: E402

OUT, FIG = ROOT / "reports", ROOT / "reports" / "figures"
BLUE, ORANGE = "#2a78d6", "#eb6834"

parser = argparse.ArgumentParser()
parser.add_argument("--author", default="")
args = parser.parse_args()
FIG.mkdir(parents=True, exist_ok=True)

df, rep = an.load_data()
k = an.kpis(df)
board = an.artist_leaderboard(df)
tracks = an.track_table(df)
tracks["is_explicit"] = tracks["is_explicit"].astype(bool)
tracks["is_collab"] = tracks["is_collab"].astype(bool)
monthly = an.monthly(df)
top10, rest = df[df.position <= 10], df[df.position > 10]
k10, krest = an.kpis(top10), an.kpis(rest)
w24 = an.kpis(df[df.date.between("2024-06-01", "2024-11-27")])
w25 = an.kpis(df[df.date.between("2025-06-01", "2025-11-27")])


def uk_track_share(start, end):
    t = an.track_table(df[df.date.between(start, end)])
    return t[t.origin != "Unknown"].origin.str.startswith("UK").mean()


ukt24 = uk_track_share("2024-06-01", "2024-11-27")
ukt25 = uk_track_share("2025-06-01", "2025-11-27")
def run_days(start, end, uk):
    t = an.track_table(df[df.date.between(start, end)])
    t = t[t.origin != "Unknown"]
    return t[t.origin.str.startswith("UK") == uk].days.median()


uk_run = [run_days("2024-06-01", "2024-11-27", True), run_days("2025-06-01", "2025-11-27", True)]
int_run = [run_days("2024-06-01", "2024-11-27", False), run_days("2025-06-01", "2025-11-27", False)]
dec = an.kpis(df[df.date.between("2024-12-01", "2024-12-31")])


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def p_value(column, metric):
    p = stats.mannwhitneyu(tracks[tracks[column]][metric], tracks[~tracks[column]][metric]).pvalue
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def med(column, value, metric):
    return tracks[tracks[column] == value][metric].median()


# ------------------------------------------------------------ figures
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=180)
    plt.close(fig)


def barh(labels, values, title, name, xlabel):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.barh(labels, values, color=BLUE)
    ax.invert_yaxis()
    ax.set_title(title, loc="left")
    ax.set_xlabel(xlabel)
    save(fig, name)


def grouped(column, categories, title, name):
    table = pd.DataFrame({
        "Top 10": top10[column].astype(str).value_counts(normalize=True),
        "Positions 11-50": rest[column].astype(str).value_counts(normalize=True),
    }).reindex(categories).fillna(0) * 100
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    table.plot.bar(ax=ax, color=[BLUE, ORANGE], rot=0, width=0.75)
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.0f%%", fontsize=8)
    ax.set_title(title, loc="left")
    ax.set_ylabel("Share of entries (%)")
    ax.set_xlabel("")
    ax.legend(frameon=False)
    save(fig, name)


top = board.head(12)
barh(top.artist_name, top.appearances, "Most frequent artists", "artists.png", "Playlist appearances")
grouped("origin", ["UK only", "UK + international", "International only", "Unknown"], "Artist origin by rank group", "origin.png")
grouped("collab_type", ["Solo", "Collaboration"], "Solo and collaborative tracks", "collab.png")
grouped("content", ["Clean", "Explicit"], "Explicit and clean content", "explicit.png")
grouped("album_type", ["single", "album", "compilation"], "Release format", "format.png")
grouped("size_bucket", an.SIZE_LABELS, "Album size (total tracks)", "size.png")
grouped("duration_bucket", an.DURATION_LABELS, "Track duration", "duration.png")

fig, axes = plt.subplots(2, 2, figsize=(6.5, 4.6), sharex=True)
for ax, (col, title) in zip(axes.flat, [("uk_presence", "UK artist presence"), ("cr5", "Top 5 artists share"),
                                         ("collab_ratio", "Collaboration ratio"), ("single_share", "Singles share")]):
    ax.plot(monthly.month, monthly[col] * 100, color=BLUE, linewidth=2)
    ax.set_title(title + " (%)", loc="left", fontsize=10)
    ax.set_ylim(0)
    ax.tick_params(axis="x", rotation=45, labelsize=8)
save(fig, "trends.png")

net = an.collaboration_edges(df).head(10)
barh([f"{a} + {b}" for a, b in zip(net.source, net.target)], net.entries,
     "Most persistent artist pairings", "pairs.png", "Shared playlist entries")


# ------------------------------------------------------------ documents
def new_doc(title, subtitle):
    doc = Document()
    for section in doc.sections:
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(0.8)
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    for name in ("Title", "Heading 1", "Heading 2"):
        doc.styles[name].font.color.rgb = RGBColor(0x0D, 0x36, 0x6B)
    doc.styles["Title"].font.size = Pt(20)
    doc.add_heading(title, 0)
    doc.add_paragraph(subtitle)
    if args.author:
        doc.add_paragraph(f"Prepared by: {args.author}")
    return doc


def table(doc, rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            t.cell(i, j).text = str(value)
    doc.add_paragraph()


def figure(doc, name, caption):
    doc.add_picture(str(FIG / name), width=Inches(6.0))
    p = doc.add_paragraph(caption)
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(9)


def bullets(doc, items, style="List Bullet"):
    for item in items:
        doc.add_paragraph(item, style=style)


period = f"{rep['start']:%d %B %Y} to {rep['end']:%d %B %Y}"
uk10, ukrest = k10["uk_presence"], krest["uk_presence"]

# ---------------- research paper
d = new_doc("United Kingdom Top 50 Playlist: Market Structure, Artist Diversity and Content Localisation",
            f"Research paper for Atlantic Recording Corporation. Data period: {period}.")
d.add_heading("Abstract", 1)
d.add_paragraph(
    f"This paper analyses {rep['days']} daily snapshots of the UK Top 50 playlist ({rep['clean_rows']:,} entries, "
    f"{k['unique_tracks']} unique tracks, {k['unique_artists']} credited artists). Dominance is moderate: the five most "
    f"frequent artists hold {pct(k['cr5'])} of artist credits. {pct(k['uk_presence'])} of entries feature at least one UK artist. "
    f"Comparing June to November in 2024 and 2025, that figure fell from {pct(w24['uk_presence'])} to {pct(w25['uk_presence'])} "
    f"while concentration rose. Explicit tracks and singles are both more common in the Top 10 than lower down.")

d.add_heading("1. Introduction", 1)
d.add_paragraph(
    "Marketing and signing decisions for the UK should rest on how the UK chart is actually built, not on assumptions "
    "carried over from other markets. This study asks five questions: how concentrated artist presence is; how domestic "
    "and international artists compare; how collaborations relate to chart presence; whether explicit content performs "
    "differently; and how release format and album size relate to success. The dataset covers the UK only, so no direct "
    "comparison with the United States is made.")

d.add_heading("2. Data and preparation", 1)
d.add_paragraph("Fields: date, position, song, artist, popularity, duration, album type, total tracks, explicit flag and artwork URL.")
bullets(d, [
    f"{rep['raw_rows']:,} raw rows with {rep['missing_values']} missing values.",
    f"{rep['duplicate_rows_removed']} repeated date and position rows removed (a second snapshot on one date); "
    f"every remaining date has exactly 50 entries.",
    f"{len(rep['missing_dates'])} dates have no snapshot: {', '.join(rep['missing_dates'])}.",
    f"{rep['zero_popularity_rows']} rows with a popularity score of 0 are treated as not recorded in popularity analysis.",
    "Collaborations are split on '&'. Acts whose names contain '&' (for example Chase & Status) are kept whole, "
    "and spelling variants are merged.",
    "Artist nationality is not in the source data. It was compiled manually (data/artist_countries.csv), using "
    "country of origin or where a group was formed. Unidentified artists are marked Unknown and left out of "
    "UK presence figures. Irish artists count as international.",
])

d.add_heading("3. Method and indicators", 1)
d.add_paragraph("An entry is one song on one date. An artist credit is one artist on one entry, so a three-artist song gives three credits. "
                "Entry-based shares give more weight to long-running songs; track-level comparisons count each song once.")
table(d, [
    ["Indicator", "Definition"],
    ["Artist Concentration Index", "Herfindahl-Hirschman Index: sum of squared artist shares of credits"],
    ["Top 5 share (CR5)", "Share of credits held by the five most frequent artists"],
    ["Diversity score", "Unique artists divided by entries (reported daily and for the whole period)"],
    ["Collaboration ratio", "Entries with two or more artists divided by all entries"],
    ["Explicit content share", "Explicit entries divided by all entries"],
    ["Single : album ratio", "Single entries divided by album entries (compilations excluded)"],
    ["Content Variety Index", "Mean normalised Shannon entropy over artists, solo/collaboration, explicit/clean, "
                              "single/other and duration band (0 to 1). Defined for this study."],
])

d.add_heading("4. Results", 1)
d.add_heading("4.1 Headline indicators", 2)
table(d, [
    ["Indicator", "Value"],
    ["Artist Concentration Index", f"{k['hhi']:.4f} (equivalent to {k['effective_artists']:.0f} equally sized artists)"],
    ["Top 5 share", pct(k["cr5"])],
    ["Unique artists", f"{k['unique_artists']}"],
    ["Diversity score, daily average", f"{k['daily_unique_artists'] / 50:.2f}"],
    ["Diversity score, whole period", f"{k['diversity_score']:.4f}"],
    ["Collaboration ratio", pct(k["collab_ratio"])],
    ["Explicit content share", pct(k["explicit_share"])],
    ["Single : album ratio", f"{k['single_album_ratio']:.2f}"],
    ["Content Variety Index", f"{k['variety_index']:.2f}"],
])

d.add_heading("4.2 Artist dominance", 2)
lead = board.iloc[0]
d.add_paragraph(
    f"{lead.artist_name} is the most frequent artist with {lead.appearances:,} appearances ({pct(lead.share_of_credits)} of credits) "
    f"from {lead.tracks} different tracks. The next four are {', '.join(board.artist_name.iloc[1:5])}. "
    f"An HHI of {k['hhi']:.4f} indicates low concentration over the full period.")
figure(d, "artists.png", "Figure 1. Artists with the most playlist appearances.")

d.add_heading("4.3 Domestic and international artists", 2)
d.add_paragraph(
    f"{pct(k['uk_presence'])} of entries with identified artists feature a UK act. International artists are the majority. "
    f"UK presence is lower in the Top 10 ({pct(uk10)}) than in positions 11-50 ({pct(ukrest)}).")
figure(d, "origin.png", "Figure 2. Artist origin in the Top 10 and in positions 11-50.")

d.add_heading("4.4 Collaboration structure", 2)
d.add_paragraph(
    f"{pct(k['collab_ratio'])} of entries are collaborations, with {k['avg_artists']:.2f} artists per entry on average. "
    f"The share is similar in the Top 10 ({pct(k10['collab_ratio'])}) and in positions 11-50 ({pct(krest['collab_ratio'])}). "
    f"At track level, the median chart run is {med('is_collab', True, 'days'):.0f} days for collaborations and "
    f"{med('is_collab', False, 'days'):.0f} days for solo songs ({p_value('is_collab', 'days')}), "
    "so there is no clear sign that collaborating alone extends chart life. The interactive network is in the dashboard.")
figure(d, "collab.png", "Figure 3. Collaboration share by rank group.")
figure(d, "pairs.png", "Figure 4. Artist pairs that shared the most playlist entries.")

d.add_heading("4.5 Explicit content", 2)
d.add_paragraph(
    f"Explicit tracks make up {pct(k['explicit_share'])} of entries, {pct(k10['explicit_share'])} in the Top 10 and "
    f"{pct(krest['explicit_share'])} below it. Counted once each, {pct(tracks.is_explicit.mean())} of tracks are explicit. "
    f"Explicit tracks stay for fewer days (median {med('is_explicit', True, 'days'):.0f} against {med('is_explicit', False, 'days'):.0f}; "
    f"{p_value('is_explicit', 'days')}) but have a slightly better median average position "
    f"({med('is_explicit', True, 'avg_position'):.1f} against {med('is_explicit', False, 'avg_position'):.1f}, lower is better; "
    f"{p_value('is_explicit', 'avg_position')}). The data shows no general penalty on chart rank. "
    "It does not measure listener attitudes, radio rules or playlist editorial policy.")
figure(d, "explicit.png", "Figure 5. Explicit content by rank group.")

d.add_heading("4.6 Album structure and release format", 2)
d.add_paragraph(
    f"Album tracks account for {pct(k['album_share'])} of entries and singles for {pct(k['single_share'])}. In the Top 10 the order "
    f"reverses: singles hold {pct(k10['single_share'])}. The median single stays {med('album_type', 'single', 'days'):.1f} days "
    f"against {med('album_type', 'album', 'days'):.1f} for an album track. Part of that gap is expected, because an album release "
    "can place many tracks at once and most of them leave quickly.")
figure(d, "format.png", "Figure 6. Release format by rank group.")
figure(d, "size.png", "Figure 7. Album size by rank group.")

d.add_heading("4.7 Track duration", 2)
rated = df[df.popularity > 0]
high = rated.assign(high=rated.popularity >= 90).groupby("duration_bucket", observed=False)["high"].mean()
d.add_paragraph(
    f"The average track lasts {k['avg_duration']:.2f} minutes. Entries of four minutes or more reach a popularity score of 90+ "
    f"less often ({pct(high['4:00+'])}) than shorter bands ({pct(high.iloc[:-1].min())} to {pct(high.iloc[:-1].max())}). "
    "Differences among the shorter bands are small, so duration alone is a weak indicator of preference.")
figure(d, "duration.png", "Figure 8. Duration bands by rank group.")

d.add_heading("4.8 Change over time", 2)
d.add_paragraph("The same months are compared in both years to limit seasonal effects (1 June to 27 November).")
table(d, [
    ["Indicator", "2024", "2025"],
    ["UK artist presence (entries)", pct(w24["uk_presence"]), pct(w25["uk_presence"])],
    ["UK artist presence (unique tracks)", pct(ukt24), pct(ukt25)],
    ["Median days on chart, UK-featuring tracks", f"{uk_run[0]:.0f}", f"{uk_run[1]:.0f}"],
    ["Median days on chart, international tracks", f"{int_run[0]:.0f}", f"{int_run[1]:.0f}"],
    ["Top 5 share", pct(w24["cr5"]), pct(w25["cr5"])],
    ["Unique artists", w24["unique_artists"], w25["unique_artists"]],
    ["Collaboration ratio", pct(w24["collab_ratio"]), pct(w25["collab_ratio"])],
    ["Singles share", pct(w24["single_share"]), pct(w25["single_share"])],
    ["Content Variety Index", f"{w24['variety_index']:.2f}", f"{w25['variety_index']:.2f}"],
])
d.add_paragraph(
    "The fall in UK presence is a fall in how much chart space UK songs occupy, not in how many different UK-featuring "
    "songs appear: their share of unique tracks barely moved. Instead, their chart runs became much shorter "
    "while international runs did not.")
figure(d, "trends.png", "Figure 9. Monthly indicators. The first month is partial and the last ends on 27 November 2025.")
d.add_paragraph(
    f"December 2024 behaves differently: {dec['unique_artists']} unique artists and an explicit share of {pct(dec['explicit_share'])}, "
    "consistent with seasonal catalogue songs returning. Plan release timing and benchmarks around this.")

d.add_heading("5. Discussion and recommendations", 1)
bullets(d, [
    "A&R: the market is open to many artists over time, but the recent rise in concentration means new signings face "
    "more competition for the same space. Judge UK prospects on weeks retained, not only on chart entry.",
    "Domestic strategy: UK songs still enter the chart at a similar rate. Budget for sustaining them after release "
    "week, and test whether this improves retention.",
    "Release format: lead priority tracks as singles. For albums, expect a short burst across several tracks and pick "
    "one or two for follow-up promotion.",
    "Explicit content: do not rule out explicit releases on chart-rank grounds. Check broadcaster and brand-partner "
    "requirements separately and prepare clean edits where needed.",
    "Collaborations: choose partners for audience fit. A featured artist by itself did not show a reliable advantage.",
    "Cross-border promotion: international acts hold most of the chart, so plan UK campaigns for overseas artists "
    "against strong global competition and consider UK collaborators where there is a genuine creative match.",
    "Monitoring: review the dashboard monthly, with the same months compared year on year.",
], "List Number")

d.add_heading("6. Limitations", 1)
bullets(d, [
    "One playlist in one market; it is not a measure of total UK consumption or sales.",
    "No stream counts, so rank and days on the chart stand in for performance.",
    "Daily snapshots are strongly related to each other. Significance tests use unique tracks, but tracks by the same "
    "artist are still not independent, so p-values are indicative.",
    "Nationality was compiled manually and may contain errors; check it before using figures for individual decisions.",
    "Album type and track count come from the release a track is listed under, which may be a reissue or compilation.",
    "The findings are associations and do not show cause.",
])
d.add_heading("7. Conclusion", 1)
d.add_paragraph(
    "Over the whole period the UK Top 50 was varied, led by international artists, and made up mostly of solo tracks. "
    "Over the comparable months of 2024 and 2025 it became more concentrated, with less space held by UK artists. "
    "UK strategy should therefore focus on keeping songs on the chart as much as on getting them there.")
d.save(OUT / "Research_Paper.docx")

# ---------------- executive summary
s = new_doc("Executive Summary: Domestic Representation in the UK Top 50 Playlist",
            f"For government and cultural-policy stakeholders. Data period: {period}.")
s.add_heading("Why it matters", 1)
s.add_paragraph("A widely followed playlist shapes which artists listeners discover. Its make-up is one indicator of how "
                "visible British music is in its home market.")
s.add_heading("Key findings", 1)
table(s, [
    ["Question", "Finding"],
    ["How visible are UK artists?", f"{pct(k['uk_presence'])} of entries feature a UK artist; {pct(uk10)} in the Top 10."],
    ["Is that changing?", f"Down from {pct(w24['uk_presence'])} to {pct(w25['uk_presence'])} (June to November, 2024 vs 2025)."],
    ["Are fewer UK songs appearing?", f"No clear fall: UK share of unique tracks was {pct(ukt24)}, then {pct(ukt25)}."],
    ["Do UK songs last as long?", f"Median run fell from {uk_run[0]:.0f} to {uk_run[1]:.0f} days; international went from {int_run[0]:.0f} to {int_run[1]:.0f}."],
    ["Is the chart more concentrated?", f"Top 5 artists' share rose from {pct(w24['cr5'])} to {pct(w25['cr5'])} over the same months."],
    ["How common is explicit content?", f"{pct(k['explicit_share'])} of entries; {pct(k10['explicit_share'])} in the Top 10."],
])
figure(s, "trends.png", "Monthly indicators, May 2024 to November 2025.")
s.add_heading("Considerations for policy", 1)
bullets(s, [
    "Look at how long British songs stay visible, not only how many break through.",
    "Confirm the pattern with wider evidence, such as national sales and streaming data, before acting on it.",
    "Encourage consistent, open metadata on artist nationality so domestic representation can be measured reliably.",
    "Where explicit content and young audiences are a concern, gather audience-age and parental-control evidence; "
    "this dataset contains neither.",
])
s.add_heading("Limits of this evidence", 1)
s.add_paragraph("The analysis covers one playlist and uses a manually compiled nationality list. It describes what appeared "
                "on the chart and does not explain why. It was prepared for Atlantic Recording Corporation, a record "
                "company with a commercial interest in this market.")
s.save(OUT / "Executive_Summary.docx")
print("Reports written to", OUT)
