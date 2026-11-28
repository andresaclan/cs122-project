"""Data analysis — OWNER: Andres (Author #2).

Every function here takes the FILTERED clean DataFrame from
data.filter_data() (columns: country, code, year, source, twh) and returns
plain pandas objects that charts.py and the templates can display.
"""

import pandas as pd

# Metrics the user can rank countries by (value -> label shown in the UI).
RANK_METRICS = {
    "abs_change": "Total change (TWh)",
    "pct_change": "Total change (%)",
    "cagr": "Average annual growth (CAGR %)",
}


# ---------------------------------------------------------------------------
# TODO (Andres): implement the functions below.
# ---------------------------------------------------------------------------

def total_by_year(df):
    """Sum all selected sources into one renewable total per country per year.

    Return a "wide" DataFrame: index = year, columns = country, values = TWh.
    Hint: df.pivot_table(index="year", columns="country", values="twh", aggfunc="sum")
    """
    raise NotImplementedError("analysis.total_by_year")


def by_source(df, country):
    """For ONE country, return index = year, columns = source, values = TWh.

    Used for the "break out by source" chart.
    """
    raise NotImplementedError("analysis.by_source")


def yoy_growth(wide):
    """Year-over-year growth in percent for each column of a wide DataFrame.

    growth[t] = (value[t] - value[t-1]) / value[t-1] * 100
    Watch out for division by zero (e.g. solar = 0 TWh in early years).
    Hint: wide.pct_change() * 100, then replace +/-inf with NaN.
    """
    raise NotImplementedError("analysis.yoy_growth")


def summary(wide):
    """One row per country summarizing the selected period.

    Return a DataFrame indexed by country with columns:
        start_twh, end_twh, abs_change, pct_change, cagr
    where (first/last year = first/last row of `wide`):
        abs_change = end - start
        pct_change = (end - start) / start * 100
        cagr       = ((end / start) ** (1 / n_years) - 1) * 100
    """
    raise NotImplementedError("analysis.summary")


def rank(summary_df, metric="abs_change"):
    """Sort summary_df by `metric` (one of RANK_METRICS), largest first."""
    raise NotImplementedError("analysis.rank")
