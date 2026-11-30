"""Tests for analysis.py (Andres). Run: pytest tests/test_analysis.py"""

import math

import numpy as np
import pandas as pd
import pytest

import analysis


def test_total_by_year(clean_df):
    wide = analysis.total_by_year(clean_df)
    assert list(wide.index) == [2000, 2001, 2002]
    assert list(wide["A"]) == [10, 15, 20]
    assert list(wide["B"]) == [20, 20, 35]


def test_by_source(clean_df):
    out = analysis.by_source(clean_df, "A")
    assert set(out.columns) == {"solar", "wind"}
    assert out.loc[2002, "wind"] == 12


def test_yoy_growth(clean_df):
    growth = analysis.yoy_growth(analysis.total_by_year(clean_df))
    assert math.isnan(growth.loc[2000, "A"])
    assert growth.loc[2001, "A"] == pytest.approx(50.0)
    assert growth.loc[2002, "B"] == pytest.approx(75.0)


def test_summary(clean_df):
    s = analysis.summary(analysis.total_by_year(clean_df))
    assert s.loc["A", "start_twh"] == 10
    assert s.loc["A", "end_twh"] == 20
    assert s.loc["A", "abs_change"] == 10
    assert s.loc["A", "pct_change"] == pytest.approx(100.0)
    assert s.loc["A", "cagr"] == pytest.approx((2 ** 0.5 - 1) * 100)


def test_rank(clean_df):
    s = analysis.summary(analysis.total_by_year(clean_df))
    assert list(analysis.rank(s, "abs_change").index) == ["B", "A"]  # B +15 TWh, A +10 TWh
    assert list(analysis.rank(s, "pct_change").index) == ["A", "B"]  # A +100%, B +75%


def test_summary_uses_each_countrys_own_first_year():
    # C has no data for 2000, so its comparison starts in 2001.
    wide = pd.DataFrame({"C": [np.nan, 10.0, 40.0]}, index=[2000, 2001, 2002])
    s = analysis.summary(wide)
    assert s.loc["C", "start_year"] == 2001
    assert s.loc["C", "start_twh"] == 10
    assert s.loc["C", "cagr"] == pytest.approx(300.0)  # 10 -> 40 in one year


def test_growth_from_zero_is_undefined():
    wide = pd.DataFrame({"D": [0.0, 5.0]}, index=[2000, 2001])
    s = analysis.summary(wide)
    assert s.loc["D", "abs_change"] == 5
    assert math.isnan(s.loc["D", "pct_change"])
    assert math.isnan(s.loc["D", "cagr"])
    assert math.isnan(analysis.yoy_growth(wide).loc[2001, "D"])
    # ...and it sorts below countries that do have a value.
    both = pd.concat([s, analysis.summary(pd.DataFrame({"E": [1.0, 2.0]}, index=[2000, 2001]))])
    assert list(analysis.rank(both, "pct_change").index) == ["E", "D"]


def test_missing_year_leaves_a_gap(clean_df):
    rows = clean_df[clean_df["year"] != 2001]
    wide = analysis.total_by_year(rows)
    assert list(wide.index) == [2000, 2001, 2002]  # 2001 kept as an empty row
    assert math.isnan(analysis.yoy_growth(wide).loc[2002, "A"])  # no growth across the gap


def test_charts_render_png(clean_df):
    import charts

    wide = analysis.total_by_year(clean_df)
    for png in (
        charts.line_chart(wide, "Totals", "Generation (TWh)"),
        charts.line_chart(wide, "Totals", "Generation (TWh)", log_scale=True),
        charts.line_chart(analysis.yoy_growth(wide), "Growth", "Growth (%)"),
        charts.stacked_source_chart(analysis.by_source(clean_df, "A"), "A"),
        charts.ranking_chart(analysis.summary(wide), "cagr", analysis.RANK_METRICS["cagr"]),
    ):
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
