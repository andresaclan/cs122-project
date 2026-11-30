"""Chart generation with Matplotlib — OWNER: Andres (Author #2).

Each function builds a chart and returns PNG bytes. app.py sends those bytes
straight to the browser, so charts are drawn on the fly for whatever the user
selected (no image files to clean up).

We use matplotlib.figure.Figure instead of pyplot because pyplot keeps global
state that can mix up charts when Flask handles more than one request.
The plotting calls are the same ones from Lecture 12-1 (ax.plot, ax.set_title,
ax.legend, ax.grid, ...) — just called on `ax` instead of `plt`.

Style rules used throughout:
  - Each country keeps ONE color across every chart (line and ranking), assigned
    in the order the user picked the countries. World is always neutral gray.
  - Thin lines, a light horizontal grid, no box around the plot.
  - A legend whenever there are 2+ series, plus direct labels at the line ends
    when there are only a few, so nobody has to match colors by eye.
"""

from io import BytesIO

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator, NullFormatter

import data

# Colors (a colorblind-checked categorical palette, used in this fixed order).
SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
WORLD_COLOR = "#8a8a8a"     # neutral reference line
OVERFLOW_COLOR = "#cfcfcf"  # 9th+ country: drawn, but de-emphasized
SOURCE_COLORS = {
    "hydro": "#257de0",
    "wind": "#00b894",
    "solar": "#f2a600",
    "bioenergy": "#008a17",
    "other_renewables": "#6a4ce2",
}
INK = "#191919"
INK_MUTED = "#666666"
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
SURFACE = "#ffffff"

WIDTH = 9.5           # inches; the page scales the image to fit
DPI = 110
LINE_WIDTH = 1.8      # points
MAX_DIRECT_LABELS = 5


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def to_png(fig):
    """Render a Figure to PNG bytes."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight", facecolor=SURFACE)
    return buf.getvalue()


def placeholder(message):
    """A blank chart with a message, shown when there is nothing to plot yet."""
    fig = Figure(figsize=(WIDTH, 4.5))
    ax = fig.subplots()
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=12, color=INK_MUTED, wrap=True)
    ax.set_axis_off()
    return to_png(fig)


def country_colors(countries):
    """Map each country to its color, in the order the user selected them."""
    colors = {}
    slot = 0
    for country in countries:
        if country == "World":
            colors[country] = WORLD_COLOR
        elif slot < len(SERIES_COLORS):
            colors[country] = SERIES_COLORS[slot]
            slot += 1
        else:
            colors[country] = OVERFLOW_COLOR
    return colors


def _new_chart(height=4.6):
    """Figure + axes with the shared, quiet styling."""
    fig = Figure(figsize=(WIDTH, height), facecolor=SURFACE)
    ax = fig.subplots()
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(BASELINE)
    ax.tick_params(colors=INK_MUTED, labelsize=9, length=0, pad=6)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def _title(ax, title, n_series=0):
    """Left-aligned title, lifted above the legend rows when there is a legend."""
    legend_rows = -(-n_series // 6) if n_series >= 2 else 0
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=12 + 17 * legend_rows)


def _legend(ax, handles, labels):
    """One row of legend entries above the plot (wraps when there are many)."""
    if len(handles) < 2:
        return
    ax.legend(
        handles, labels, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=min(len(labels), 6),
        frameon=False, fontsize=9, labelcolor=INK_MUTED, handlelength=1.4, columnspacing=1.4,
    )


def _spread(positions, min_gap):
    """Nudge sorted label positions (pixels) apart so labels don't overlap."""
    order = np.argsort(positions)
    spread = np.array(positions, dtype=float)
    for prev, cur in zip(order, order[1:]):
        if spread[cur] - spread[prev] < min_gap:
            spread[cur] = spread[prev] + min_gap
    return spread


def _end_labels(ax, points, dots=True):
    """Direct labels just right of the last year, nudged apart so none overlap.

    points: list of (text, x, y, color). With dots=True a colored dot marks the
    line's end and carries identity; the text itself stays in the ink color.
    """
    if not points:
        return
    ax.autoscale_view()
    to_px = ax.transData.transform
    pixel_y = [to_px((x, y))[1] for _, x, y, _ in points]
    nudged = _spread(pixel_y, min_gap=16)
    for (text, x, y, color), py, ny in zip(points, pixel_y, nudged):
        if dots:
            ax.plot([x], [y], "o", color=color, markersize=6, markeredgecolor=SURFACE,
                    markeredgewidth=1.5, zorder=5, clip_on=False)
        ax.annotate(
            text, xy=(x, y), xytext=(8, (ny - py) * 72 / DPI), textcoords="offset points",
            va="center", fontsize=9, color=INK, annotation_clip=False,
        )


def _twh(value):
    return f"{value:,.0f} TWh" if abs(value) >= 10 else f"{value:,.1f} TWh"


def _pct(value):
    """+12.3% — and for huge growth from a tiny base, the multiple too."""
    if value >= 1000:
        return f"{value:+,.0f}% ({value / 100 + 1:,.0f}×)"
    return f"{value:+,.1f}%"


def _compact(value):
    """Short tick labels: 1,500 / 25k / 1.5M."""
    size = abs(value)
    if size >= 1e6:
        return f"{value / 1e6:,.1f}M".replace(".0M", "M")
    if size >= 1e4:
        return f"{value / 1e3:,.0f}k"
    return f"{value:,.0f}"


def _log_tick(value, _pos=None):
    """Log-axis labels that keep small values readable: 0.01, 0.1, 1, 10."""
    if value <= 0:
        return ""
    decimals = max(0, -int(np.floor(np.log10(value))))
    return f"{value:,.{decimals}f}"


def _year_axis(ax):
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=8))
    ax.margins(x=0.01)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def line_chart(wide, title, ylabel, log_scale=False, colors=None):
    """Line chart: one line per column of `wide` (index = year on the x-axis).

    Used for both total TWh over time and year-over-year growth (%). A
    "%" in `ylabel` switches the value formatting to percent.
    """
    wide = wide.dropna(axis=1, how="all")
    if wide.empty:
        return placeholder("No data for this selection.")
    colors = colors or country_colors(list(wide.columns))
    is_percent = "%" in ylabel
    fmt = _pct if is_percent else _twh

    use_log = log_scale and not is_percent
    if use_log:
        wide = wide.where(wide > 0)  # log(0) is undefined: leave a gap, not a plunge

    fig, ax = _new_chart()
    handles = []
    # Draw de-emphasized lines first so the colored ones sit on top.
    order = sorted(wide.columns, key=lambda c: colors.get(c) == OVERFLOW_COLOR, reverse=True)
    for country in order:
        (line,) = ax.plot(
            wide.index, wide[country], color=colors.get(country, OVERFLOW_COLOR),
            linewidth=LINE_WIDTH, solid_capstyle="round", solid_joinstyle="round",
            label=country, zorder=2 if colors.get(country) == OVERFLOW_COLOR else 3,
        )
        handles.append(line)
    by_name = dict(zip(order, handles))
    _legend(ax, [by_name[c] for c in wide.columns], list(wide.columns))

    if use_log:
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(_log_tick))
        ax.yaxis.set_minor_formatter(NullFormatter())
    elif is_percent:
        ax.axhline(0, color=BASELINE, linewidth=1, zorder=1)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{_compact(v)}%"))
    else:
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _compact(v)))
    ax.set_ylabel(ylabel, color=INK_MUTED, fontsize=9)
    _year_axis(ax)
    _title(ax, title, len(wide.columns))

    # Direct labels only when they help: a few series, and not the spiky growth view.
    if not is_percent and len(wide.columns) <= MAX_DIRECT_LABELS:
        points = []
        for country in wide.columns:
            values = wide[country].dropna()
            if values.empty:
                continue
            x, y = values.index[-1], values.iloc[-1]
            points.append((f"{country}  {fmt(y)}", x, y, colors.get(country, OVERFLOW_COLOR)))
        _end_labels(ax, points)

    return to_png(fig)


def stacked_source_chart(by_source_df, country, log_scale=False):
    """Stacked area chart of each renewable source for one country.

    log_scale is ignored here: stacked areas on a log axis misrepresent how
    big each layer is.
    """
    df = by_source_df.dropna(how="all")
    if df.empty:
        return placeholder(f"No source data for {country} in this selection.")
    df = df.fillna(0)
    sources = list(df.columns)
    labels = [data.SOURCE_LABELS.get(s, s) for s in sources]

    fig, ax = _new_chart()
    layers = ax.stackplot(
        df.index, *[df[s] for s in sources], labels=labels,
        colors=[SOURCE_COLORS.get(s, OVERFLOW_COLOR) for s in sources],
        edgecolor=SURFACE, linewidth=0.8,  # thin surface-colored gap between layers
    )
    _legend(ax, layers, labels)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylabel("Generation (TWh)", color=INK_MUTED, fontsize=9)
    _year_axis(ax)
    _title(ax, f"Renewable generation by source, {country}, {int(df.index[0])}–{int(df.index[-1])}",
           len(sources))

    # Label the larger layers (4%+ of the last year) at the right edge, mid-band.
    last = df.iloc[-1]
    total = last.sum()
    tops = last.cumsum()
    points = [
        (f"{label}  {_twh(last[s])}", df.index[-1], tops[s] - last[s] / 2, None)
        for s, label in zip(sources, labels)
        if total > 0 and last[s] / total >= 0.04
    ]
    _end_labels(ax, points, dots=False)
    return to_png(fig)


def ranking_chart(summary_df, metric, metric_label, colors=None):
    """Horizontal bar chart ranking countries by `metric` (largest at top)."""
    ranked = summary_df[metric].dropna()
    missing = [c for c in summary_df.index if c not in ranked.index]
    if ranked.empty:
        return placeholder("Not enough data to rank these countries for this metric.")
    colors = colors or country_colors(list(summary_df.index))
    is_percent = metric != "abs_change"
    fmt = _pct if is_percent else (lambda v: f"{v:+,.1f} TWh")

    ranked = ranked.iloc[::-1]  # barh draws bottom-up; put the largest on top
    fig, ax = _new_chart(height=0.42 * len(ranked) + 1.3)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.spines["bottom"].set_visible(False)
    ax.barh(
        ranked.index, ranked.values, height=0.5,
        color=[colors.get(c, OVERFLOW_COLOR) for c in ranked.index],
    )
    ax.axvline(0, color=BASELINE, linewidth=1)

    # Value labels just past the end of each bar, with room on both sides.
    low, high = min(ranked.min(), 0), max(ranked.max(), 0)
    pad = (high - low) * 0.18 or 1
    ax.set_xlim(low - (pad if low < 0 else 0), high + pad)
    for i, value in enumerate(ranked.values):
        ax.annotate(
            fmt(value), xy=(value, i), xytext=(5 if value >= 0 else -5, 0),
            textcoords="offset points", ha="left" if value >= 0 else "right",
            va="center", fontsize=9, color=INK,
        )
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda v, _: f"{_compact(v)}%" if is_percent else _compact(v))
    )
    ax.tick_params(axis="y", labelsize=9.5, labelcolor=INK)
    _title(ax, f"Countries ranked by {metric_label[0].lower() + metric_label[1:]}")
    if missing:
        fig.text(0.01, -0.02, "Not ranked — started from 0 TWh, so % growth is undefined: "
                 + ", ".join(missing),
                 fontsize=8, color=INK_MUTED, ha="left", va="top")
    return to_png(fig)
