import datetime as dt
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src import analysis as an

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def run():
    return AppTest.from_file(APP, default_timeout=90).run()


def test_cleaning():
    df, report = an.load_data()
    assert (df.groupby("date").size() == 50).all()
    assert not df.duplicated(["date", "position"]).any()
    assert report["duplicate_rows_removed"] == 50


def test_artist_splitting():
    assert an.split_artists("Becky Hill & Chase & Status") == ["Becky Hill", "Chase & Status"]
    assert an.split_artists("Charli XCX") == ["Charli xcx"]
    assert an.split_artists("Tyler, The Creator") == ["Tyler, The Creator"]


def test_metrics_on_known_input():
    assert an.balance(pd.Series(["a", "b"]), 2) == 1.0
    assert an.balance(pd.Series(["a", "a"]), 2) == 0.0
    df, _ = an.load_data()
    k = an.kpis(df)
    assert 0 < k["hhi"] <= k["cr5"] <= 1
    assert 0 <= k["variety_index"] <= 1


def test_default_view():
    at = run()
    assert not at.exception
    assert len(at.metric) >= 8


def test_every_filter():
    at = run()
    for mode in ["Solo", "Collaboration", "All"]:
        at.sidebar.radio[0].set_value(mode).run()
        assert not at.exception
    for kind in ["album", "single", "compilation"]:
        at.sidebar.multiselect[1].set_value([kind]).run()
        assert not at.exception
    at.sidebar.multiselect[1].set_value([]).run()
    assert not at.exception and at.warning


def test_artist_filter_and_short_ranges():
    for artist in ["Taylor Swift", "The Killers", "Chase & Status"]:
        at = run()
        at.sidebar.multiselect[0].set_value([artist]).run()
        assert not at.exception
    at = run()
    day = dt.date(2025, 3, 1)
    at.sidebar.date_input[0].set_value((day, day)).run()
    assert not at.exception
    at.sidebar.date_input[0].set_value((dt.date(2025, 3, 14), dt.date(2025, 3, 14))).run()  # missing date
    assert not at.exception and at.warning
    at.sidebar.date_input[0].set_value((day,)).run()
    assert not at.exception
