"""Tests for analysis.py (Andres). Run: pytest tests/test_analysis.py"""

import math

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
