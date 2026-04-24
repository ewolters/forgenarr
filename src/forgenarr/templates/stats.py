"""Stats narrative templates — hypothesis tests, regression, descriptive."""

from ..engine import register_template


def _fmt(val, decimals=4):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("stats")
def stats_default(statistics, config):
    """Type-level default for stats analyses."""
    p = statistics.get("p_value") or statistics.get("p")
    effect = statistics.get("effect_size") or statistics.get("cohens_d") or statistics.get("r_squared")
    n = statistics.get("n") or statistics.get("sample_size")

    if p is not None:
        try:
            p = float(p)
            sig = p < 0.05
            verdict = f"{'Statistically significant' if sig else 'Not statistically significant'} (p = {_fmt(p)})."
            body = f"p-value = {_fmt(p)}. "
            if effect is not None:
                body += f"Effect size = {_fmt(effect, 3)}. "
            if n is not None:
                body += f"Sample size = {n}."
            next_steps = "Assess practical significance — statistical significance alone doesn't imply importance." if sig else "Consider increasing sample size or checking assumptions."
            return {
                "verdict": verdict,
                "body": body,
                "next_steps": next_steps,
                "chart_guidance": "",
            }
        except (ValueError, TypeError):
            pass

    return {
        "verdict": "Analysis complete.",
        "body": "",
        "next_steps": "",
        "chart_guidance": "",
    }
