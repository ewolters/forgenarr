"""Causal discovery narrative templates."""

from ..engine import register_template


@register_template("causal")
def causal_default(stats, config):
    n_edges = stats.get("n_edges", 0)
    n_vars = stats.get("n_variables", 0)
    algo = stats.get("algorithm", "")
    order = stats.get("causal_order", [])

    if n_edges == 0:
        verdict = f"No causal edges detected among {n_vars} variables."
        next_steps = "Increase sample size or relax significance threshold."
    else:
        verdict = f"{n_edges} causal edge{'s' if n_edges != 1 else ''} identified ({algo})."
        next_steps = "Validate edges with domain knowledge. Observational data cannot prove causation — consider interventional experiments."

    body = f"{algo} algorithm discovered {n_edges} edges among {n_vars} variables. "
    if order:
        body += f"Causal ordering: {' → '.join(order)}. "
    body += "These are candidate causal relationships — they need domain validation before acting on them."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Bar chart shows connection count per variable. Variables with more connections are more central to the causal structure.",
    }
