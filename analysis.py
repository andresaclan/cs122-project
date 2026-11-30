"""Data analysis — OWNER: Andres (Author #2).

Every function here takes the FILTERED clean DataFrame from
data.filter_data() (columns: country, code, year, source, twh) and returns
plain pandas objects that charts.py and the templates can display.
"""

import numpy as np
import pandas as pd

import data

# Metrics the user can rank countries by (value -> label shown in the UI).
RANK_METRICS = {
    "abs_change": "Total change (TWh)",
    "pct_change": "Total change (%)",
    "cagr": "Average annual growth (CAGR %)",
}


def _full_years(wide):
    """Give `wide` one row for every year in its range.

    A missing year becomes a NaN row instead of disappearing, so growth is
    never measured across a gap in the data.
    """
    if wide.empty:
        return wide
    years = range(int(wide.index.min()), int(wide.index.max()) + 1)
    return wide.reindex(years).rename_axis("year")


def total_by_year(df):
    """Sum all selected sources into one renewable total per country per year.

    Return a "wide" DataFrame: index = year, columns = country, values = TWh.
    """
    wide = df.pivot_table(index="year", columns="country", values="twh", aggfunc="sum")
    wide.columns.name = None
    return _full_years(wide)


def by_source(df, country):
    """For ONE country, return index = year, columns = source, values = TWh.

    Columns keep the fixed order of data.SOURCES (hydro, wind, solar, ...)
    so each source is always stacked in the same place with the same color.
    """
    rows = df[df["country"] == country]
    wide = rows.pivot_table(index="year", columns="source", values="twh", aggfunc="sum")
    wide = wide[[s for s in data.SOURCES if s in wide.columns]]
    wide.columns.name = None
    return _full_years(wide)


def yoy_growth(wide):
    """Year-over-year growth in percent for each column of a wide DataFrame.

    growth[t] = (value[t] - value[t-1]) / value[t-1] * 100

    Growth from 0 TWh is undefined (division by zero), so it becomes NaN and
    simply leaves a gap in the chart.
    """
    growth = (wide / wide.shift(1) - 1) * 100
    return growth.replace([np.inf, -np.inf], np.nan)


def summary(wide):
    """One row per country summarizing the selected period.

    Returns a DataFrame indexed by country with columns:
        start_year, start_twh, end_year, end_twh, abs_change, pct_change, cagr

    Each country is measured from its FIRST to its LAST year with data inside
    the selection. Many countries' records only begin in 2000, so a 1990–2024
    selection still gives them a fair comparison; start_year/end_year say which
    years were actually used.

        abs_change = end - start
        pct_change = (end - start) / start * 100
        cagr       = ((end / start) ** (1 / n_years) - 1) * 100

    Percent change and CAGR are NaN when the start value is 0 (no base to grow
    from) or when there is only a single year of data.
    """
    rows = {}
    for country in wide.columns:
        values = wide[country].dropna()
        if values.empty:
            continue
        start_year, end_year = int(values.index[0]), int(values.index[-1])
        start, end = float(values.iloc[0]), float(values.iloc[-1])
        n_years = end_year - start_year

        pct_change = cagr = np.nan
        if start > 0:
            pct_change = (end - start) / start * 100
            if n_years > 0:
                cagr = ((end / start) ** (1 / n_years) - 1) * 100

        rows[country] = {
            "start_year": start_year,
            "start_twh": start,
            "end_year": end_year,
            "end_twh": end,
            "abs_change": end - start,
            "pct_change": pct_change,
            "cagr": cagr,
        }

    columns = ["start_year", "start_twh", "end_year", "end_twh", "abs_change", "pct_change", "cagr"]
    result = pd.DataFrame.from_dict(rows, orient="index", columns=columns)
    result.index.name = "country"
    return result


def rank(summary_df, metric="abs_change"):
    """Sort summary_df by `metric` (one of RANK_METRICS), largest first.

    Countries where the metric can't be computed (NaN) go to the bottom.
    """
    if metric not in RANK_METRICS:
        raise ValueError(f"Unknown metric {metric!r}; expected one of {list(RANK_METRICS)}")
    return summary_df.sort_values(metric, ascending=False, na_position="last", kind="stable")
