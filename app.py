"""Flask web app — SHARED by both authors.

Run it:
    python app.py
then open http://127.0.0.1:5000

The home form sends its selections to /results. The results page, charts,
and CSV download all use the same selections to filter the local data.
"""

import math

from flask import Flask, Response, abort, render_template, request

import analysis
import charts
import data

app = Flask(__name__)

# What the home page shows before the user picks anything.
DEFAULT_COUNTRIES = ["United States", "China", "Germany", "India", "Brazil"]
DEFAULT_START_YEAR = 2000

# One-click country groups on the home page.
PRESETS = {
    "G7": ["Canada", "France", "Germany", "Italy", "Japan", "United Kingdom", "United States"],
    "BRICS": ["Brazil", "Russia", "India", "China", "South Africa"],
    "Nordics": ["Denmark", "Finland", "Iceland", "Norway", "Sweden"],
}
FALLBACK_YEARS = (DEFAULT_START_YEAR, DEFAULT_START_YEAR)

VIEWS = {
    "total": "Total renewable generation (TWh)",
    "yoy": "Year-over-year growth (%)",
    "by_source": "Breakdown by source (one country)",
}

_df_cache = None


def get_df():
    """Load the clean dataset once and reuse it for every request."""
    global _df_cache
    if _df_cache is None:
        _df_cache = data.load_clean()
    return _df_cache


def parse_selection(args, countries_available, years):
    """Turn the query string into a dict of the user's choices.

    Use the defaults on a fresh visit to the home or results page.
    """
    first_year, last_year = years
    submitted = len(args) > 0

    def year_arg(name, default):
        try:
            value = int(args.get(name, default))
        except ValueError:
            value = default
        return min(max(value, first_year), last_year)

    start = year_arg("start", max(DEFAULT_START_YEAR, first_year))
    end = year_arg("end", last_year)
    if start > end:
        start, end = end, start

    if submitted:
        countries = list(
            dict.fromkeys(c for c in args.getlist("countries") if c in countries_available)
        )
        sources = args.getlist("sources")
    else:
        countries = [c for c in DEFAULT_COUNTRIES if c in countries_available]
        if not countries:
            countries = [c for c in countries_available if c != "World"][:1]
        sources = list(data.SOURCES)

    include_world = "World" in countries_available and (
        args.get("include_world") == "on" or "World" in countries
    )
    if include_world and "World" not in countries:
        countries = countries + ["World"]

    source_country = args.get("source_country")
    if source_country not in countries:
        source_country = countries[0] if countries else ""

    view = args.get("view", "total")
    if view not in VIEWS:
        view = "total"
    rank_metric = args.get("rank_metric", "abs_change")
    if rank_metric not in analysis.RANK_METRICS:
        rank_metric = "abs_change"

    return {
        "countries": countries,
        "sources": [s for s in sources if s in data.SOURCES],
        "start": start,
        "end": end,
        "view": view,
        "source_country": source_country,
        "rank_metric": rank_metric,
        "log_scale": args.get("log_scale") == "on",
        "include_world": include_world,
        "show_table": args.get("show_table", "on" if not submitted else "") == "on",
    }


def form_options():
    """Countries and year range for the form, or fallbacks + an error message."""
    try:
        df = get_df()
    except FileNotFoundError:
        return None, [], FALLBACK_YEARS, "Run python data.py to download and prepare the dataset."
    if not df.empty:
        return df, data.list_countries(df), data.year_bounds(df), None
    return None, [], FALLBACK_YEARS, "The dataset is empty. Run python data.py to rebuild it."


def selected_rows(df, sel):
    return data.filter_data(df, sel["countries"], sel["sources"], sel["start"], sel["end"])


@app.template_filter("num")
def format_number(value, digits=1):
    """Format a table value: thousands separators, fixed decimals, dash for missing."""
    if value is None or not math.isfinite(value):
        return "—"
    return f"{value:,.{digits}f}"


@app.route("/")
def index():
    """Home page: choose the countries, sources, years, and chart options."""
    _, countries, years, error = form_options()
    sel = parse_selection(request.args, countries, years)
    selected = set(sel["countries"])
    return render_template(
        "index.html",
        sel=sel,
        selected_countries=[c for c in sel["countries"] if c != "World"],
        other_countries=[c for c in countries if c != "World" and c not in selected],
        world_available="World" in countries,
        years=range(years[0], years[1] + 1),
        sources=data.SOURCE_LABELS,
        views=VIEWS,
        rank_metrics=analysis.RANK_METRICS,
        presets={name: [c for c in group if c in countries] for name, group in PRESETS.items()},
        error=error,
    )


@app.route("/results")
def results():
    """Results page: charts, summary table, and CSV download for the selection."""
    df, countries, years, error = form_options()
    sel = parse_selection(request.args, countries, years)
    table = None
    has_rows = False
    if df is not None:
        rows = selected_rows(df, sel)
        has_rows = not rows.empty
        if not sel["countries"] or not sel["sources"]:
            error = "Choose at least one country and one energy source."
        elif not has_rows:
            error = "There are no records for this selection."
        elif sel["show_table"]:
            try:
                wide = analysis.total_by_year(rows)
                table = analysis.rank(analysis.summary(wide), sel["rank_metric"])
            except NotImplementedError:
                error = "The analysis for this selection is still in progress."

    return render_template(
        "results.html",
        sel=sel,
        sources=data.SOURCE_LABELS,
        views=VIEWS,
        rank_metrics=analysis.RANK_METRICS,
        has_rows=has_rows,
        table=table,
        error=error,
        query=request.query_string.decode(),
    )


@app.route("/chart/<kind>.png")
def chart(kind):
    """Draw a chart for the current selection and send it as a PNG image."""
    if kind not in ("main", "ranking"):
        abort(404)

    df, countries, years, error = form_options()
    sel = parse_selection(request.args, countries, years)

    try:
        if error:
            png = charts.placeholder(error)
        elif not sel["countries"] or not sel["sources"]:
            png = charts.placeholder("Pick at least one country and one source.")
        else:
            rows = selected_rows(df, sel)
            if rows.empty:
                png = charts.placeholder("There are no records for this selection.")
            else:
                png = draw(kind, rows, sel)
    except NotImplementedError as e:
        png = charts.placeholder(f"Not implemented yet: {e}")

    return Response(png, mimetype="image/png")


def draw(kind, rows, sel):
    span = f"{sel['start']}–{sel['end']}"
    wide = analysis.total_by_year(rows)
    # Keep the user's country order so each country gets the same color everywhere.
    wide = wide[[c for c in sel["countries"] if c in wide.columns]]
    colors = charts.country_colors(sel["countries"])

    if kind == "ranking":
        metric = sel["rank_metric"]
        ranked = analysis.rank(analysis.summary(wide), metric)
        return charts.ranking_chart(ranked, metric, analysis.RANK_METRICS[metric], colors)

    if sel["view"] == "yoy":
        return charts.line_chart(
            analysis.yoy_growth(wide), f"Year-over-year renewable growth, {span}", "Growth (%)",
            colors=colors,
        )
    if sel["view"] == "by_source":
        country = sel["source_country"]
        return charts.stacked_source_chart(
            analysis.by_source(rows, country), country, sel["log_scale"]
        )
    return charts.line_chart(
        wide, f"Renewable electricity generation, {span}", "Generation (TWh)", sel["log_scale"],
        colors,
    )


@app.route("/download.csv")
def download():
    """Let the user download the rows behind the current chart."""
    df, countries, years, error = form_options()
    if error:
        abort(503, error)
    sel = parse_selection(request.args, countries, years)
    csv = selected_rows(df, sel).to_csv(index=False)
    return Response(
        csv,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=renewables_selection.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True)
