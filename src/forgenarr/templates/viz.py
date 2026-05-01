"""Visualization narrative templates."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("viz")
def viz_default(stats, config):
    n = stats.get("n", 0)
    chart_type = stats.get("chart_type", "chart")
    col = config.get("column", "")
    mean = stats.get("mean")
    std = stats.get("std")

    col_ref = f" of '{col}'" if col else ""
    verdict = f"Chart rendered{col_ref} ({n} data points)." if n else f"Chart rendered{col_ref}."

    body_parts = ["Visual inspection is the first step. Look for patterns, outliers, clusters, and trends "
                  "before running formal statistical tests."]
    if mean is not None and std is not None:
        body_parts.append(f"Summary: mean = {_fmt(mean, 2)}, σ = {_fmt(std, 2)}, n = {n}.")

    return {
        "verdict": verdict,
        "body": " ".join(body_parts),
        "next_steps": "Run a formal test to quantify what you see.",
        "chart_guidance": _viz_chart_guidance(chart_type),
    }


def _viz_chart_guidance(chart_type):
    """Return chart-type-specific guidance."""
    guidance = {
        "histogram": "Bars show frequency in each bin. Look for skewness (asymmetry), multimodality (multiple peaks), and outliers (isolated bars).",
        "boxplot": "Box = IQR (25th-75th percentile). Line = median. Whiskers extend to 1.5×IQR. Dots beyond = outliers.",
        "scatter": "Each point is one observation. Look for linear/nonlinear trends, clusters, and outliers away from the main cloud.",
        "heatmap": "Color intensity shows correlation strength. Dark = strong relationship. Look for blocks of correlated variables.",
        "timeseries": "X-axis = time. Look for trends (steady rise/fall), seasonality (repeating patterns), and level shifts (sudden jumps).",
        "pareto": "Bars sorted by frequency/impact. The 80/20 rule: focus on the vital few categories on the left.",
        "bubble": "Position shows two variables, size shows a third. Look for clusters and size patterns.",
    }
    return guidance.get(chart_type, "Examine the chart for patterns, clusters, outliers, and trends before running formal tests.")
