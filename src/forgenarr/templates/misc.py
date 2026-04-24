"""Narrative templates for smaller analysis types: simulation, drift, anytime, ishap, msa, d_type, siop."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


# ── Simulation ───────────────────────────────────────────────────────────

@register_template("simulation")
def simulation_default(stats, config):
    rss = stats.get("rss_sigma")
    mc_std = stats.get("mc_std")
    pct_out = stats.get("pct_out_of_spec")

    if rss:
        verdict = f"Stackup: RSS σ = {_fmt(rss)}, MC σ = {_fmt(mc_std)}."
        body = ("RSS (root sum of squares) assumes independent, normal components. "
                "Monte Carlo simulation accounts for non-normality and correlation. "
                f"{'Out-of-spec rate: ' + _fmt(pct_out, 1) + '%.' if pct_out is not None else ''}")
        next_steps = f"{'Reduce component variation — {_fmt(pct_out, 1)}% predicted out of spec.' if pct_out and pct_out > 1 else ''}"
    else:
        verdict = "Simulation complete."
        body = ""
        next_steps = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Histogram shows MC distribution. Red line = spec limit.",
    }


# ── Drift ────────────────────────────────────────────────────────────────

@register_template("drift")
def drift_default(stats, config):
    n_drifted = stats.get("n_drifted", 0)
    n_features = stats.get("n_features", 0)

    if n_drifted == 0:
        verdict = f"No drift detected across {n_features} features."
        next_steps = ""
    else:
        verdict = f"{n_drifted}/{n_features} features drifted (KS test, α=0.05)."
        next_steps = "Investigate drifted features — process change, measurement shift, or material variation?"

    return {
        "verdict": verdict,
        "body": "Kolmogorov-Smirnov test compares the distribution of each feature between "
                "baseline and test windows. Detects any distributional change (mean, variance, shape).",
        "next_steps": next_steps,
        "chart_guidance": "",
    }


# ── Anytime ──────────────────────────────────────────────────────────────

@register_template("anytime")
def anytime_default(stats, config):
    e_val = stats.get("e_value", 1)
    reject = stats.get("reject", False)

    return {
        "verdict": f"E = {_fmt(e_val, 1)} — {'reject H₀' if reject else 'do not reject'}.",
        "body": "Anytime-valid inference using e-values. Unlike p-values, you can check "
                "the result at any time without inflating type I error. No peeking penalty.",
        "next_steps": "Continue collecting data — the e-value will grow if the effect is real." if not reject else "",
        "chart_guidance": "",
    }


# ── iSHAP ────────────────────────────────────────────────────────────────

@register_template("ishap")
def ishap_default(stats, config):
    effects = stats.get("causal_effects", {})
    n = len(effects)

    if effects:
        top = sorted(effects.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
        top_str = ", ".join(f"{k} ({_fmt(v)})" for k, v in top)
        verdict = f"{n} causal effects identified. Strongest: {top_str}."
    else:
        verdict = "No significant causal effects found."

    return {
        "verdict": verdict,
        "body": "Interventional SHAP respects the causal structure — unlike standard SHAP, "
                "it measures the effect of actually intervening on a variable, not just observing it.",
        "next_steps": "Target the highest-effect variables for process improvement.",
        "chart_guidance": "",
    }


# ── Bayesian MSA ─────────────────────────────────────────────────────────

@register_template("bayes_msa")
def msa_default(stats, config):
    grr = stats.get("grr_percent")
    ndc = stats.get("ndc")
    assessment = stats.get("assessment", "")

    if grr is not None:
        if grr < 10:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Acceptable."
        elif grr < 30:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Marginal."
        else:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Unacceptable."
        body = (f"GRR = {_fmt(grr, 1)}% of total variation. NDC (number of distinct categories) = {ndc}. "
                f"AIAG guideline: <10% acceptable, 10-30% marginal, >30% unacceptable. NDC should be ≥5.")
    else:
        verdict = "MSA complete."
        body = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": f"{'Improve measurement system — gage variation is too large.' if grr and grr > 30 else ''}" if grr else "",
        "chart_guidance": "",
    }


# ── D-Type ───────────────────────────────────────────────────────────────

@register_template("d_type")
def d_type_default(stats, config):
    cpk = stats.get("cpk")
    p = stats.get("p_value")
    sig = stats.get("significant")

    if cpk is not None:
        verdict = f"D-Type Cpk = {_fmt(cpk)}."
    elif p is not None:
        verdict = f"D-Type significance: p = {_fmt(p, 4)}, {'significant' if sig else 'not significant'}."
    else:
        verdict = "D-Type analysis complete."

    return {
        "verdict": verdict,
        "body": "D-Type uses KL/JS divergence rather than classical test statistics. "
                "More sensitive to distributional differences beyond mean and variance.",
        "next_steps": "",
        "chart_guidance": "",
    }


# ── SIOP ─────────────────────────────────────────────────────────────────

@register_template("siop")
def siop_default(stats, config):
    # ABC classification
    a = stats.get("A")
    if a is not None:
        b = stats.get("B", 0)
        c = stats.get("C", 0)
        return {
            "verdict": f"ABC: {a} A-items (80% value), {b} B-items (15%), {c} C-items (5%).",
            "body": "Pareto-based classification. A items = vital few (high value, tight control). "
                    "C items = trivial many (low value, simplified control). Focus management attention on A items.",
            "next_steps": "Set different reorder policies by class: A=continuous review, B=periodic, C=simple min-max.",
            "chart_guidance": "",
        }

    return {
        "verdict": "SIOP analysis complete.",
        "body": "",
        "next_steps": "",
        "chart_guidance": "",
    }
