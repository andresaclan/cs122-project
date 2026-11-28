"""Flask web app — SHARED by both authors.

Run it:
    python app.py
then open http://127.0.0.1:5000

How a request flows (same pattern as the Lecture 11 Flask examples):
    index.html form (GET) --> "/" reads request.args --> data.filter_data()
    --> analysis.*() --> template shows the summary table and <img> tags
    --> each <img> hits "/chart/<kind>.png" --> charts.*() returns a PNG

Until data.py / analysis.py / charts.py are implemented the page still
loads; it just shows which pieces are missing.
"""

from flask import Flask, Response, abort, render_template, request

import analysis
import charts
import data

app = Flask(__name__)

# What the home page shows before the user picks anything.
DEFAULT_COUNTRIES = ["United States", "China", "Germany", "India", "Brazil"]
DEFAULT_START_YEAR = 2000
FALLBACK_YEARS = (1985, 2025)  # used only until data.year_bounds() works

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

    If the form has never been submitted (no query string), use the defaults
    so the home page shows a chart right away.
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
        countries = args.getlist("countries")
        sources = args.getlist("sources")
    else:
        countries = [c for c in DEFAULT_COUNTRIES if c in countries_available] or DEFAULT_COUNTRIES
        sources = list(data.SOURCES)

    include_world = args.get("include_world") == "on"
    if include_world and "World" not in countries:
        countries = countries + ["World"]

    source_country = args.get("source_country") or (countries[0] if countries else "")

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
        return df, data.list_countries(df), data.year_bounds(df), None
    except (NotImplementedError, FileNotFoundError) as e:
        return None, [], FALLBACK_YEARS, f"Data not ready yet ({e}). Run `python data.py` once data.py is done."


def selected_rows(df, sel):
    return data.filter_data(df, sel["countries"], sel["sources"], sel["start"], sel["end"])


@app.route("/")
def index():
    df, countries, years, error = form_options()
    sel = parse_selection(request.args, countries, years)

    table = None
    if df is not None and sel["countries"] and sel["sources"]:
        try:
            wide = analysis.total_by_year(selected_rows(df, sel))
            table = analysis.rank(analysis.summary(wide), sel["rank_metric"])
        except NotImplementedError as e:
            error = f"Analysis not implemented yet ({e})."

    return render_template(
        "index.html",
        sel=sel,
        countries=countries,
        years=list(range(years[0], years[1] + 1)),
        sources=data.SOURCE_LABELS,
        views=VIEWS,
        rank_metrics=analysis.RANK_METRICS,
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
            png = draw(kind, rows, sel)
    except NotImplementedError as e:
        png = charts.placeholder(f"Not implemented yet: {e}")

    return Response(png, mimetype="image/png")


def draw(kind, rows, sel):
    span = f"{sel['start']}–{sel['end']}"
    wide = analysis.total_by_year(rows)

    if kind == "ranking":
        metric = sel["rank_metric"]
        ranked = analysis.rank(analysis.summary(wide), metric)
        return charts.ranking_chart(ranked, metric, analysis.RANK_METRICS[metric])

    if sel["view"] == "yoy":
        return charts.line_chart(
            analysis.yoy_growth(wide), f"Year-over-year renewable growth, {span}", "Growth (%)"
        )
    if sel["view"] == "by_source":
        country = sel["source_country"]
        return charts.stacked_source_chart(
            analysis.by_source(rows, country), country, sel["log_scale"]
        )
    return charts.line_chart(
        wide, f"Renewable electricity generation, {span}", "Generation (TWh)", sel["log_scale"]
    )


@app.route("/download.csv")
def download():
    """Let the user download the rows behind the current chart."""
    df, countries, years, error = form_options()
    if error:
        abort(503, error)
    sel = parse_selection(request.args, countries, years)
    try:
        csv = selected_rows(df, sel).to_csv(index=False)
    except NotImplementedError as e:
        abort(503, f"Not implemented yet: {e}")
    return Response(
        csv,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=renewables_selection.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True)
