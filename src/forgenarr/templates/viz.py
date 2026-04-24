"""Visualization narrative templates."""

from ..engine import register_template


@register_template("viz")
def viz_default(stats, config):
    n = stats.get("n", 0)
    chart_type = stats.get("chart_type", "chart")

    return {
        "verdict": f"Chart rendered ({n} data points)." if n else "Chart rendered.",
        "body": "Visual inspection is the first step. Look for patterns, outliers, clusters, and trends "
                "before running formal statistical tests.",
        "next_steps": "Run a formal test to quantify what you see.",
        "chart_guidance": "",
    }
