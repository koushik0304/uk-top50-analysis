"""Data cleaning and market-structure metrics for the UK Top 50 playlist."""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "Atlantic_United_Kingdom.csv"
COUNTRY_PATH = ROOT / "data" / "artist_countries.csv"

# Acts whose own name contains "&", so they must not be split.
PROTECTED = ["Chase & Status", "Earth, Wind & Fire", 'Bobby "Boris" Pickett & The Crypt-Kickers',
             "Richy Mitch & The Coal Miners"]
ALIASES = {"charli xcx": "Charli xcx", "lightning seeds": "The Lightning Seeds"}
NOT_ARTISTS = {"sped up + slowed"}

DURATION_BINS = [0, 150, 180, 210, 240, np.inf]
DURATION_LABELS = ["<2:30", "2:30-3:00", "3:00-3:30", "3:30-4:00", "4:00+"]
SIZE_BINS = [0, 1, 6, 12, 17, np.inf]
SIZE_LABELS = ["1 track", "2-6", "7-12", "13-17", "18+"]
POP_BINS = [0, 69, 79, 89, 100]
POP_LABELS = ["1-69", "70-79", "80-89", "90-100"]


def split_artists(credit: str) -> list:
    """Split a credit string on '&', keeping protected band names whole."""
    text = " ".join(str(credit).split())
    for i, name in enumerate(PROTECTED):
        text = text.replace(name, f"__{i}__")
    result = []
    for part in text.split(" & "):
        part = part.strip()
        for i, name in enumerate(PROTECTED):
            part = part.replace(f"__{i}__", name)
        part = ALIASES.get(part.lower(), part)
        if part and part not in NOT_ARTISTS and part not in result:
            result.append(part)
    return result


def load_data(path=DATA_PATH):
    """Return (clean dataframe, validation report)."""
    raw = pd.read_csv(path)
    report = {"raw_rows": len(raw), "missing_values": int(raw.isna().sum().sum())}
    df = raw.copy()
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    for col in ("song", "artist", "album_type"):
        df[col] = df[col].str.strip()
    df["album_type"] = df["album_type"].str.lower()

    # One date can hold two snapshots: keep the first row for each date and position.
    before = len(df)
    df = df.drop_duplicates(["date", "position"], keep="first")
    report["duplicate_rows_removed"] = before - len(df)
    df = df.sort_values(["date", "position"]).reset_index(drop=True)

    per_day = df.groupby("date").size()
    full = pd.date_range(df["date"].min(), df["date"].max())
    report.update(
        clean_rows=len(df), days=len(per_day), start=df["date"].min(), end=df["date"].max(),
        incomplete_days=int((per_day != 50).sum()),
        missing_dates=[d.strftime("%d %b %Y") for d in full.difference(per_day.index)],
        zero_popularity_rows=int((df["popularity"] == 0).sum()),
    )

    df["artists"] = df["artist"].map(split_artists)
    df["n_artists"] = df["artists"].str.len()
    df["credit"] = df["artists"].str.join(" & ")
    df["is_collab"] = df["n_artists"] > 1
    df["collab_type"] = np.where(df["is_collab"], "Collaboration", "Solo")
    df["content"] = np.where(df["is_explicit"], "Explicit", "Clean")
    df["rank_group"] = np.where(df["position"] <= 10, "Top 10", "11-50")
    df["duration_min"] = df["duration_ms"] / 60000
    df["duration_bucket"] = pd.cut(df["duration_ms"] / 1000, DURATION_BINS, labels=DURATION_LABELS, right=False)
    df["size_bucket"] = pd.cut(df["total_tracks"], SIZE_BINS, labels=SIZE_LABELS)
    # A popularity of 0 is treated as not recorded.
    df["popularity_bucket"] = pd.cut(df["popularity"], POP_BINS, labels=POP_LABELS)
    df["track_id"] = df["song"].str.lower() + " | " + df["credit"].str.lower()

    countries = load_countries()
    df["origin"] = df["artists"].map(lambda a: track_origin(a, countries))
    return df, report


def load_countries(path=COUNTRY_PATH) -> dict:
    table = pd.read_csv(path)
    return dict(zip(table["artist"], table["country"]))


def track_origin(artists: list, countries: dict) -> str:
    found = [countries.get(a, "Unknown") for a in artists]
    uk = sum(c == "United Kingdom" for c in found)
    if uk == len(found):
        return "UK only"
    if uk:
        return "UK + international"
    if "Unknown" in found:
        return "Unknown"
    return "International only"


def credits(df: pd.DataFrame) -> pd.DataFrame:
    """One row per artist per playlist entry."""
    return df.explode("artists").rename(columns={"artists": "artist_name"})


def artist_leaderboard(df: pd.DataFrame) -> pd.DataFrame:
    c = credits(df)
    board = c.groupby("artist_name").agg(
        appearances=("date", "size"), days=("date", "nunique"), tracks=("track_id", "nunique"),
        best_position=("position", "min"), avg_position=("position", "mean"),
    ).reset_index()
    board["share_of_credits"] = board["appearances"] / board["appearances"].sum()
    board["country"] = board["artist_name"].map(load_countries()).fillna("Unknown")
    return board.sort_values(["appearances", "artist_name"], ascending=[False, True]).reset_index(drop=True)


def balance(series: pd.Series, categories: int = None) -> float:
    """Normalised Shannon entropy: 0 = one category only, 1 = perfectly even."""
    p = series.value_counts(normalize=True)
    p = p[p > 0].to_numpy(dtype=float)
    k = categories or len(p)
    if k <= 1 or len(p) <= 1:
        return 0.0
    return float(-(p * np.log(p)).sum() / np.log(k))


def variety_components(df: pd.DataFrame) -> dict:
    return {
        "Artists": balance(credits(df)["artist_name"]),
        "Solo / collaboration": balance(df["collab_type"], 2),
        "Explicit / clean": balance(df["content"], 2),
        "Single / album": balance(pd.Series(np.where(df["album_type"] == "single", "s", "a")), 2),
        "Track duration": balance(df["duration_bucket"].astype(str), len(DURATION_LABELS)),
    }


def kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    c = credits(df)
    shares = c["artist_name"].value_counts(normalize=True)
    singles = int((df["album_type"] == "single").sum())
    albums = int((df["album_type"] == "album").sum())
    known = df[df["origin"] != "Unknown"]
    return {
        "entries": len(df),
        "days": df["date"].nunique(),
        "unique_tracks": df["track_id"].nunique(),
        "unique_artists": c["artist_name"].nunique(),
        "daily_unique_artists": c.groupby("date")["artist_name"].nunique().mean(),
        "hhi": float((shares ** 2).sum()),
        "effective_artists": float(1 / (shares ** 2).sum()),
        "cr5": float(shares.head(5).sum()),
        "diversity_score": c["artist_name"].nunique() / len(df),
        "collab_ratio": float(df["is_collab"].mean()),
        "avg_artists": float(df["n_artists"].mean()),
        "explicit_share": float(df["is_explicit"].mean()),
        "single_share": singles / len(df),
        "album_share": albums / len(df),
        "single_album_ratio": singles / albums if albums else np.nan,
        "variety_index": float(np.mean(list(variety_components(df).values()))),
        "uk_presence": float(known["origin"].str.startswith("UK").mean()) if len(known) else np.nan,
        "avg_duration": float(df["duration_min"].mean()),
    }


def share_table(df: pd.DataFrame, index: str, column: str) -> pd.DataFrame:
    """Row-normalised shares of `column` within each `index` group."""
    return pd.crosstab(df[index], df[column], normalize="index")


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for month, part in df.groupby(df["date"].dt.to_period("M")):
        rows.append({"month": month.to_timestamp(), **kpis(part)})
    return pd.DataFrame(rows)


def track_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per unique track (removes the weighting towards long-running songs)."""
    return df.groupby("track_id").agg(
        song=("song", "first"), credit=("credit", "first"), days=("date", "nunique"),
        best_position=("position", "min"), avg_position=("position", "mean"),
        is_explicit=("is_explicit", "max"), is_collab=("is_collab", "first"),
        n_artists=("n_artists", "first"), album_type=("album_type", "first"),
        origin=("origin", "first"), duration_min=("duration_min", "median"),
    ).reset_index(drop=True)


def collaboration_edges(df: pd.DataFrame) -> pd.DataFrame:
    """Artist pairs with the number of distinct tracks and chart entries they share."""
    rows = []
    for artists, track in zip(df["artists"], df["track_id"]):
        for a, b in combinations(sorted(artists), 2):
            rows.append((a, b, track))
    if not rows:
        return pd.DataFrame(columns=["source", "target", "tracks", "entries"])
    pairs = pd.DataFrame(rows, columns=["source", "target", "track"])
    return (pairs.groupby(["source", "target"])
            .agg(tracks=("track", "nunique"), entries=("track", "size"))
            .reset_index().sort_values(["entries", "source"], ascending=[False, True]))
