"""Reliability and survival analysis narrative templates."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("reliability")
def reliability_default(stats, config):
    shape = stats.get("shape")
    scale = stats.get("scale")
    mttf = stats.get("mttf")

    if shape is not None:
        if shape < 1:
            failure_mode = "infant mortality (decreasing hazard)"
        elif abs(shape - 1) < 0.1:
            failure_mode = "random failures (constant hazard)"
        else:
            failure_mode = "wear-out (increasing hazard)"

        verdict = f"Weibull β = {_fmt(shape)}, η = {_fmt(scale)} — {failure_mode}."
        body = (f"Shape parameter β = {_fmt(shape)} indicates {failure_mode}. "
                f"Scale η = {_fmt(scale)} is the characteristic life (63.2% failure point). "
                f"{'MTTF = ' + _fmt(mttf, 1) + '.' if mttf else ''}")
        next_steps = ("Investigate early-life screening." if shape < 1
                      else "Plan preventive maintenance before characteristic life." if shape > 1
                      else "")
    else:
        median = stats.get("median_survival")
        verdict = f"Survival analysis complete{' — median = ' + _fmt(median, 1) if median else ''}."
        body = ""
        next_steps = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Probability plot: points close to the line = good fit. Steeper line = tighter distribution.",
    }


@register_template("reliability", "kaplan_meier")
def kaplan_meier(stats, config):
    median = stats.get("median_survival")
    return {
        "verdict": f"Kaplan-Meier: median survival = {_fmt(median, 1)}." if median else "Kaplan-Meier survival curve.",
        "body": "Non-parametric survival estimate. Handles censoring (units that haven't failed yet). "
                "Each step down = an observed failure. Flat sections = censored observations.",
        "next_steps": "Compare groups with log-rank test. Fit parametric model for extrapolation.",
        "chart_guidance": "Y-axis = survival probability. Steeper drop = faster failure rate.",
    }
