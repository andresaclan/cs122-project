"""Data collection and storage — OWNER: Ryan (Author #1).

Everything in this file is about getting the Our World in Data (OWID)
electricity data onto disk and into a clean pandas DataFrame. The rest of
the app (analysis.py, charts.py, app.py) only ever sees the CLEAN DataFrame
described below, so as long as you keep that contract the two halves of the
project can be built at the same time.

DATA SOURCE: the OWID chart data API, used the way the chart's
Download -> "Python" tab shows (pandas + requests):
https://ourworldindata.org/grapher/electricity-mix?tab=table&source=total&metric=by_source

CLEAN DATAFRAME CONTRACT ("long"/tidy format, one row per country-year-source)
-------------------------------------------------------------------------------
    column    dtype    example
    country   str      "Germany"
    code      str      "DEU"        (ISO-3 code from OWID)
    year      int      2015
    source    str      "wind"       (one of SOURCES below)
    twh       float    79.21        (electricity generated, terawatt-hours)

Run this file directly to download + clean + save the data:
    python data.py
"""

from pathlib import Path

import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Constants shared with the rest of the app — please keep these names.
# ---------------------------------------------------------------------------

# OWID chart data API (from the chart's download page).
_QUERY = "?v=1&csvType=full&useColumnShortNames=true&source=total&metric=by_source&frequency=annual"
DATA_URL = "https://ourworldindata.org/grapher/electricity-mix.csv" + _QUERY
METADATA_URL = "https://ourworldindata.org/grapher/electricity-mix.metadata.json" + _QUERY
USER_AGENT = {"User-Agent": "Our World In Data data fetch/1.0"}  # OWID rejects requests without one

DATA_DIR = Path(__file__).parent / "data"
RAW_PATH = DATA_DIR / "raw" / "electricity_mix_raw.csv"
METADATA_PATH = DATA_DIR / "raw" / "electricity_mix_metadata.json"
CLEAN_PATH = DATA_DIR / "renewables_clean.csv"

# Renewable sources we keep. Key = value used in the clean `source` column,
# value = the column name in the raw OWID CSV.
# (The raw file also has nuclear, gas, oil and coal — those get dropped.)
SOURCES = {
    "hydro": "hydro_generation__twh",
    "wind": "wind_generation__twh",
    "solar": "solar_generation__twh",
    "bioenergy": "bioenergy_stacked_generation__twh",
    "other_renewables": "other_renewables_generation__twh",
}

# Pretty labels for the UI and chart legends.
SOURCE_LABELS = {
    "hydro": "Hydro",
    "wind": "Wind",
    "solar": "Solar",
    "bioenergy": "Bioenergy",
    "other_renewables": "Other renewables",
}


# ---------------------------------------------------------------------------
# TODO (Ryan): implement the functions below.
# ---------------------------------------------------------------------------

def download_raw(path=RAW_PATH, metadata_path=METADATA_PATH):
    """Fetch the data + metadata from the OWID API and save local copies.

    Return the CSV path. With local copies the app doesn't need the internet
    after the first run.

    The example from the chart's download page:
        df = pd.read_csv(DATA_URL, storage_options=USER_AGENT)
        metadata = requests.get(METADATA_URL, headers=USER_AGENT).json()

    Hints:
      - Make sure the data/raw/ folder exists first (path.parent.mkdir(...)).
      - Save the metadata with json.dump. It has the citation, units and
        source descriptions, which we can show on the page (credit the data!).
    """
    raise NotImplementedError("data.download_raw")


def clean(raw):
    """Turn the raw OWID DataFrame into the CLEAN contract described at the top.

    Raw columns: entity, code, year, <one column per source in TWh>

    Things to handle:
      - Keep only the renewable columns listed in SOURCES.
      - Rename `entity` -> `country`.
      - Drop regional aggregates. Rows like "ASEAN (Ember)" or "Europe" either
        have NO code or an "OWID_..." code. Decide what to do with
        "World" (OWID_WRL) — it is useful to compare against, so maybe keep it.
        Careful: OWID_KOS is Kosovo (a real country), OWID_USS is the USSR.
      - Reshape wide -> long (pd.melt) so each row is one source.
      - Missing values: decide drop vs. keep, and write the choice in the README.
      - Make sure `year` is int and `twh` is float.
      - Sort by country, year, source and reset the index.
    """
    raise NotImplementedError("data.clean")


def save_clean(df, path=CLEAN_PATH):
    """Write the clean DataFrame to CSV (no index). Return the path."""
    raise NotImplementedError("data.save_clean")


def load_clean(path=CLEAN_PATH):
    """Read the clean CSV back into a DataFrame with the correct dtypes.

    app.py calls this once at startup.
    """
    raise NotImplementedError("data.load_clean")


def list_countries(df):
    """Return a sorted list of unique country names (for the country picker)."""
    raise NotImplementedError("data.list_countries")


def year_bounds(df):
    """Return (first_year, last_year) present in the data as ints."""
    raise NotImplementedError("data.year_bounds")


def filter_data(df, countries, sources, start_year, end_year):
    """Return only the rows matching the user's selection.

    Keep rows where country is in `countries`, source is in `sources`,
    and start_year <= year <= end_year (inclusive on both ends).
    """
    raise NotImplementedError("data.filter_data")


def build_dataset():
    """Download -> clean -> save. Used by `python data.py`."""
    raw_path = download_raw()
    raw = pd.read_csv(raw_path)
    df = clean(raw)
    out = save_clean(df)
    print(f"Saved {len(df):,} rows to {out}")


if __name__ == "__main__":
    build_dataset()
