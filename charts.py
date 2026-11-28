"""Chart generation with Matplotlib — OWNER: Andres (Author #2).

Each function builds a chart and returns PNG bytes. app.py sends those bytes
straight to the browser, so charts are drawn on the fly for whatever the user
selected (no image files to clean up).

We use matplotlib.figure.Figure instead of pyplot because pyplot keeps global
state that can mix up charts when Flask handles more than one request.
The plotting calls are the same ones from Lecture 12-1 (ax.plot, ax.set_title,
ax.legend, ax.grid, ...) — just called on `ax` instead of `plt`.
"""

from io import BytesIO

from matplotlib.figure import Figure


def to_png(fig):
    """Render a Figure to PNG bytes. (Done — use this at the end of each chart.)"""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    return buf.getvalue()


def placeholder(message):
    """A blank chart with a message, shown when there is nothing to plot yet."""
    fig = Figure(figsize=(9, 4.5))
    ax = fig.subplots()
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=12, wrap=True)
    ax.set_axis_off()
    return to_png(fig)


# ---------------------------------------------------------------------------
# TODO (Andres): implement the functions below.
# ---------------------------------------------------------------------------

def line_chart(wide, title, ylabel, log_scale=False):
    """Line chart: one line per column of `wide` (index = year on the x-axis).

    Used for both total TWh over time and YoY growth over time.
    Remember axis labels with units, a legend, and a light grid.

    fig = Figure(figsize=(9, 4.5)); ax = fig.subplots(); ... return to_png(fig)
    """
    raise NotImplementedError("charts.line_chart")


def stacked_source_chart(by_source_df, country, log_scale=False):
    """Stacked area chart of each renewable source for one country.

    Hint: ax.stackplot(years, *columns, labels=...)
    """
    raise NotImplementedError("charts.stacked_source_chart")


def ranking_chart(summary_df, metric, metric_label):
    """Horizontal bar chart ranking countries by `metric` (largest at top)."""
    raise NotImplementedError("charts.ranking_chart")
