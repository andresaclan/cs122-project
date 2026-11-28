"""Shared test fixtures. The numbers here are MADE UP so the expected
answers are easy to check by hand — they are not real OWID data."""

import sys
from pathlib import Path

import pandas as pd
import pytest

# Let tests `import data`, `import analysis`, ... from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def raw_df():
    """Looks like the raw OWID chart CSV: wide, with aggregates and fossil columns."""
    return pd.DataFrame(
        {
            "entity": ["Aland", "Aland", "Boland", "Boland", "Europe", "World", "ASEAN (Ember)", "Kosovo"],
            "code": ["ALD", "ALD", "BLD", "BLD", "OWID_EUR", "OWID_WRL", None, "OWID_KOS"],
            "year": [2020, 2021, 2020, 2021, 2020, 2020, 2020, 2020],
            "other_renewables_generation__twh": [0, 0, 1, 1, 5, 50, 2, 0],
            "bioenergy_stacked_generation__twh": [1, 1, 0, 0, 5, 50, 2, 0],
            "solar_generation__twh": [0, 2, 1, None, 5, 50, 2, 0],
            "wind_generation__twh": [4, 5, 2, 3, 5, 50, 2, 0],
            "hydro_generation__twh": [5, 6, 6, 6, 5, 50, 2, 1],
            "nuclear_generation__twh": [9, 9, 9, 9, 9, 9, 9, 9],
            "gas_generation__twh": [9, 9, 9, 9, 9, 9, 9, 9],
            "oil_generation__twh": [9, 9, 9, 9, 9, 9, 9, 9],
            "coal_generation__twh": [9, 9, 9, 9, 9, 9, 9, 9],
        }
    )


@pytest.fixture
def clean_df():
    """Matches the CLEAN contract in data.py. Totals per country-year:
    A: 2000=10, 2001=15, 2002=20      B: 2000=20, 2001=20, 2002=35"""
    rows = []
    totals = {"A": {2000: (4, 6), 2001: (5, 10), 2002: (8, 12)},
              "B": {2000: (10, 10), 2001: (5, 15), 2002: (15, 20)}}
    for country, years in totals.items():
        for year, (solar, wind) in years.items():
            rows.append({"country": country, "code": country * 3, "year": year, "source": "solar", "twh": float(solar)})
            rows.append({"country": country, "code": country * 3, "year": year, "source": "wind", "twh": float(wind)})
    return pd.DataFrame(rows)
