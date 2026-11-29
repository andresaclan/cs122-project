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

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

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
CLEAN_DTYPES = {"country": str, "code": str, "year": "int64", "source": str, "twh": "float64"}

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


def download_raw(path=RAW_PATH, metadata_path=METADATA_PATH):
    """Download the OWID CSV and citation metadata, then return the CSV path."""
    csv_response = requests.get(DATA_URL, headers=USER_AGENT, timeout=30)
    csv_response.raise_for_status()
    metadata_response = requests.get(METADATA_URL, headers=USER_AGENT, timeout=30)
    metadata_response.raise_for_status()
    metadata = metadata_response.json()

    path = Path(path)
    metadata_path = Path(metadata_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(csv_response.content)
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def clean(raw):
    """Keep country and World data and reshape the renewable sources into rows."""
    keep = raw["code"].str.fullmatch(r"[A-Z]{3}|OWID_KOS|OWID_WRL", na=False)
    source_names = {column: source for source, column in SOURCES.items()}
    columns = ["entity", "code", "year", *source_names]
    renewable = raw.loc[keep, columns].rename(columns={"entity": "country", **source_names})
    long = renewable.melt(
        id_vars=["country", "code", "year"], var_name="source", value_name="twh"
    )
    return (
        long.dropna(subset=["twh"])
        .astype(CLEAN_DTYPES)
        .sort_values(["country", "year", "source"], ignore_index=True)
    )


def save_clean(df, path=CLEAN_PATH):
    """Write the clean DataFrame to CSV (no index). Return the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replace the old CSV only after the new one has been written completely.
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary_path = Path(file.name)
    try:
        df.to_csv(temporary_path, index=False)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return path


def load_clean(path=CLEAN_PATH):
    """Read the clean CSV back into a DataFrame with the correct dtypes."""
    return pd.read_csv(path, dtype=CLEAN_DTYPES, keep_default_na=False)


def list_countries(df):
    """Return a sorted list of unique country names (for the country picker)."""
    return sorted(df["country"].unique())


def year_bounds(df):
    """Return (first_year, last_year) present in the data as ints."""
    return int(df["year"].min()), int(df["year"].max())


def filter_data(df, countries, sources, start_year, end_year):
    """Return rows for the selected countries, sources, and inclusive year range."""
    matches = (
        df["country"].isin(countries)
        & df["source"].isin(sources)
        & df["year"].between(start_year, end_year)
    )
    return df.loc[matches].copy()


def build_dataset():
    """Download -> clean -> save. Used by `python data.py`."""
    raw_path = download_raw()
    raw = pd.read_csv(raw_path, keep_default_na=False, na_values=[""])
    df = clean(raw)
    if df.empty:
        raise ValueError("The OWID CSV contains no usable renewable electricity data.")
    out = save_clean(df)
    print(f"Saved {len(df):,} rows to {out}")


if __name__ == "__main__":
    build_dataset()
