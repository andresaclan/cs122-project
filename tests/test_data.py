"""Tests for data.py (Ryan). Run: pytest tests/test_data.py"""

import data

CLEAN_COLUMNS = ["country", "code", "year", "source", "twh"]


def test_clean_matches_contract(raw_df):
    df = data.clean(raw_df)
    assert list(df.columns) == CLEAN_COLUMNS
    assert set(df["source"]) <= set(data.SOURCES)
    assert df["year"].dtype.kind == "i"
    assert df["twh"].dtype.kind == "f"


def test_clean_drops_aggregates_and_fossil(raw_df):
    df = data.clean(raw_df)
    for aggregate in ("Europe", "ASEAN (Ember)"):
        assert aggregate not in set(df["country"])
    assert {"Aland", "Boland"} <= set(df["country"])
    assert "World" in set(df["country"])
    assert "Kosovo" in set(df["country"])  # OWID_KOS is a real country
    assert "coal" not in set(df["source"])


def test_clean_keeps_zero_and_drops_missing_measurements(raw_df):
    df = data.clean(raw_df)
    assert not df["twh"].isna().any()
    assert df.loc[(df["country"] == "Aland") & (df["source"] == "solar"), "twh"].tolist() == [0.0, 2.0]
    assert df.loc[(df["country"] == "Boland") & (df["source"] == "solar"), "year"].tolist() == [2020]


def test_save_and_load_round_trip(raw_df, tmp_path):
    df = data.clean(raw_df)
    path = data.save_clean(df, tmp_path / "clean.csv")
    loaded = data.load_clean(path)
    assert loaded.equals(df)


def test_helpers(clean_df):
    assert data.list_countries(clean_df) == ["A", "B"]
    assert data.year_bounds(clean_df) == (2000, 2002)


def test_filter_data(clean_df):
    out = data.filter_data(clean_df, ["A"], ["wind"], 2001, 2002)
    assert set(out["country"]) == {"A"}
    assert set(out["source"]) == {"wind"}
    assert sorted(out["year"]) == [2001, 2002]
