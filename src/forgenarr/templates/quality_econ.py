"""Quality economics narrative templates."""

from ..engine import register_template


def _fmt(val, decimals=2):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("quality_econ")
def quality_econ_default(stats, config):
    return {
        "verdict": "Quality economics analysis complete.",
        "body": "",
        "next_steps": "",
        "chart_guidance": "",
    }


@register_template("quality_econ", "taguchi_loss")
def taguchi(stats, config):
    loss = stats.get("expected_loss") or stats.get("loss")
    bias = stats.get("bias_component")
    var = stats.get("variance_component")

    verdict = f"Expected Taguchi loss = ${_fmt(loss)}." if loss else "Taguchi loss computed."
    body = "Taguchi loss function: quality degrades continuously as you move from target — not just at spec limits. "
    if bias is not None and var is not None:
        body += f"Loss decomposition: bias = ${_fmt(bias)}, variance = ${_fmt(var)}. "
        bigger = "bias (centering)" if (bias or 0) > (var or 0) else "variance (spread)"
        body += f"Reducing {bigger} has more impact."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Reduce the larger loss component first.",
        "chart_guidance": "",
    }


@register_template("quality_econ", "cost_of_quality")
def coq(stats, config):
    total = stats.get("total_coq", 0)
    pct = stats.get("coq_pct_revenue", 0)
    prevention = stats.get("prevention", 0)
    failure = (stats.get("internal_failure", 0) or 0) + (stats.get("external_failure", 0) or 0)

    if pct > 25:
        verdict = f"COQ is {_fmt(pct, 1)}% of revenue — critically high."
    elif pct > 15:
        verdict = f"COQ is {_fmt(pct, 1)}% of revenue — above industry benchmarks."
    else:
        verdict = f"COQ is {_fmt(pct, 1)}% of revenue."

    ratio = prevention / failure if failure > 0 else float("inf")
    if ratio < 0.3:
        next_steps = "Invest more in prevention — failure costs dominate. Every $1 in prevention typically saves $10 in failure."
    else:
        next_steps = "Good prevention-to-failure ratio. Focus on reducing the largest cost category."

    return {
        "verdict": verdict,
        "body": f"Total COQ = ${total:,.0f}. PAF model: Prevention + Appraisal + Failure. "
                f"External failures are the most expensive — they damage reputation beyond the direct cost.",
        "next_steps": next_steps,
        "chart_guidance": "Bar chart shows the four COQ categories. Healthy: prevention > failure.",
    }


@register_template("quality_econ", "process_decision")
def process_decision(stats, config):
    decision = stats.get("decision", "unknown")
    cost_inv = stats.get("expected_cost_investigate", 0)
    cost_ign = stats.get("expected_cost_ignore", 0)

    return {
        "verdict": f"Decision: {decision}. Investigate=${_fmt(cost_inv, 0)}, Ignore=${_fmt(cost_ign, 0)}.",
        "body": "Decision-theoretic process investigation. Compares expected cost of investigating "
                "(investigation cost + false alarm risk) vs ignoring (missed detection cost). "
                "Optimal decision minimizes expected total cost.",
        "next_steps": "",
        "chart_guidance": "",
    }
