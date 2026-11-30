# Renewable Electricity Growth Explorer

## Authors

- Author #1: Ryan Tran ([`rytgo`](https://github.com/rytgo))
- Author #2: Andres Aclan ([`andresaclan`](https://github.com/andresaclan))

## Project Description

This project explores how renewable electricity generation has changed over time across selected countries. It uses publicly accessible annual data from Our World in Data. Users can choose countries and a year range through a Python interface. The program calculates changes in renewable electricity generation and visualizes comparisons over time. The goal is to make renewable energy growth easier to explore.

## Project Outline/Plan

### Interface Plan

We plan to build a Flask web app with a home screen for choosing countries, years, and analysis options, and a results screen for displaying summaries and charts. Planned controls include country selectors, start and end year selectors, a metric selector, chart options, and buttons to load, compare, and reset results. We will check that the final interface has at least 10 interactive widgets.

### Data Collection and Storage Plan — Author #1

Author #1 (Ryan Tran) will collect publicly available renewable electricity generation data from Our World in Data using a CSV dataset. The program will use Python's Pandas library to load, clean, and organize the data by country and year. Missing values and irrelevant data will be handled to ensure accurate comparisons. The cleaned data will be stored locally in a CSV file and loaded into a Pandas DataFrame for analysis and visualization.

### Data Analysis and Visualization Plan — Author #2

Author #2 (Andres Aclan) will calculate total change and year-over-year growth for each selected country. The program will display a line chart comparing generation over time and a chart ranking countries by growth over the selected period.

## Running the app

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data.py      # fetch (OWID chart API) + clean the OWID data -> data/renewables_clean.csv
python app.py       # open http://127.0.0.1:5000
pytest              # run the tests
```

The app starts even before the data and analysis code exist. Missing pieces show up as a notice on the page and as placeholder charts.

## Repository layout

| File | Owner | What it does |
| --- | --- | --- |
| `data.py` | Ryan | Fetch the OWID data and metadata from the chart data API (pandas + requests), keep renewable sources, drop regional aggregates, reshape to long format, save and load `data/renewables_clean.csv`, and filter it for the UI |
| `analysis.py` | Andres | Totals per year, year-over-year growth, total change, CAGR, and ranking |
| `charts.py` | Andres | Matplotlib charts returned as PNG bytes and drawn per request |
| `app.py` | Shared | Flask routes: `/` (home), `/results`, `/chart/<kind>.png`, `/download.csv` |
| `templates/index.html`, `static/explore.js` | Ryan | Home page: the selection form |
| `templates/results.html` | Andres | Results page: charts, summary table, CSV download |
| `templates/base.html`, `static/style.css` | Shared | Shared header, footer, and styles |
| `tests/` | Both | `test_data.py` (Ryan), `test_analysis.py` (Andres), `test_app.py` (smoke tests) |

### The contract between `data.py` and everything else

`data.load_clean()` and `data.filter_data()` return a long-format DataFrame with **one row per country, year, and source**:

| country | code | year | source | twh |
| --- | --- | --- | --- | --- |
| Germany | DEU | 2015 | wind | 79.21 |

`source` is one of `hydro`, `wind`, `solar`, `bioenergy`, `other_renewables` (`data.SOURCES`). Both halves are built against this shape. If you need to change it, tell your partner first and update `tests/conftest.py`.

`tests/conftest.py` contains small made-up DataFrames, so each person can develop and test their part without waiting on the other. Your part is done when your test file passes.

## How the analysis works

- **Total generation:** the selected sources are added up per country and year (TWh).
- **Year-over-year growth:** `(this year - last year) / last year × 100`. Growth from 0 TWh is undefined and left blank. A year missing from the data leaves a gap, so growth is never measured across it.
- **Summary and ranking:** each country is measured from its **first to its last year with data** inside the selected range, and the table shows which years were used. Many countries' records only begin in 2000, so this keeps a 1990–2025 comparison fair.
  - Total change = end − start (TWh)
  - Total change (%) = (end − start) / start × 100
  - Average annual growth (CAGR) = ((end / start)^(1 / years) − 1) × 100
  - Countries that start from 0 TWh have no % change or CAGR. They are listed under the ranking chart as "not ranked".
- **Charts:** each country keeps one color on every chart, in the order it was selected, and World is always gray. The colors come from a colorblind-checked palette. Lines are labeled at their ends when there are 5 or fewer countries. Log scale applies to the total-generation chart only, because log axes misrepresent stacked areas and can't show negative growth.

## Interface widgets (requirement: 10 or more)

The app has two pages. The selection is passed between them in the URL, so **Edit selection** returns to the form with every choice kept.

**Home page (Ryan)**

- **1** Country search box with a dropdown checklist (removable tags for selected countries)
- **2–4** Preset buttons: G7, BRICS, Nordics
- **5** Clear all button
- **6** "Add the World total" checkbox
- **7–11** Source toggles (hydro, wind, solar, bioenergy, other renewables)
- **12–13** Start year and end year selects
- **14** Main chart cards (total TWh / year-over-year growth % / breakdown by source)
- **15** Country to break down (select, shown for the by-source chart)
- **16** Rank-by metric select (total change TWh / % change / CAGR)
- **17** Log scale checkbox
- **18** Summary table checkbox
- **19** Reset button
- **20** Compare button

**Results page (Andres)**

- **21** Edit selection button
- **22** Download CSV button

The form opens with defaults (US, China, Germany, India, Brazil; all sources; 2000 to the latest year), so you can press Compare right away.

## Future updates

- Show each country's renewable share of total electricity, not just TWh
- Add per-capita generation
- Add a world map view
- Make the charts interactive (hover values, zoom) instead of static images
- Add a button to refresh the data from Our World in Data

## Workflow

- Work on your own branch (`ryan/data`, `andres/analysis`) and open a PR into `main`. The other person reviews it.
- Keep `app.py` and the template changes small and say what you changed in the PR, because both of us edit those files.
