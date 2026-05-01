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
    drifted_names = stats.get("drifted_features", [])

    if n_drifted == 0:
        verdict = f"No drift detected across {n_features} features."
        next_steps = ""
    else:
        verdict = f"{n_drifted}/{n_features} features drifted (KS test, α=0.05)."
        next_steps = "Investigate drifted features — process change, measurement shift, or material variation?"

    body = (f"Kolmogorov-Smirnov test compares the distribution of each feature between "
            f"baseline and test windows. Detects any distributional change (mean, variance, shape). "
            f"{n_drifted} of {n_features} features rejected H₀ at α=0.05.")
    if drifted_names:
        body += f" Drifted: {', '.join(drifted_names[:5])}{'...' if len(drifted_names) > 5 else ''}."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Each feature's KS statistic is shown as a bar. Red bars exceed the critical value — "
                         "these features have significantly different distributions between baseline and test windows.",
    }


# ── Anytime ──────────────────────────────────────────────────────────────

@register_template("anytime")
def anytime_default(stats, config):
    e_val = stats.get("e_value") or stats.get("cumulative_e", 1)
    threshold = stats.get("threshold", 20)
    reject = stats.get("reject") or stats.get("above_threshold", False)
    n = stats.get("n", 0)

    if reject:
        verdict = f"E = {_fmt(e_val, 1)} ≥ {_fmt(threshold, 0)} — reject H₀. Evidence is conclusive."
    else:
        verdict = f"E = {_fmt(e_val, 1)} < {_fmt(threshold, 0)} — do not reject. Evidence is inconclusive."

    body = (f"Anytime-valid inference using e-values. Unlike p-values, you can check "
            f"the result at any time without inflating type I error. No peeking penalty. "
            f"After {n} observations, cumulative evidence E = {_fmt(e_val, 1)} "
            f"(threshold = {_fmt(threshold, 0)}).")

    if not reject:
        next_steps = "Continue collecting data — the e-value will grow if the effect is real. No correction needed for repeated looks."
    else:
        next_steps = "Evidence threshold crossed. The effect is confirmed with anytime-valid guarantees."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The line chart shows cumulative e-value over observations. "
                         "Red dashed line = decision threshold. Once the line crosses, H₀ is rejected.",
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
                "it measures the effect of actually intervening on a variable, not just observing it. "
                f"{n} variables analyzed for causal contribution to the outcome.",
        "next_steps": "Target the highest-effect variables for process improvement." if effects else "",
        "chart_guidance": "Bars show the causal effect magnitude of each variable. Longer bars = larger impact when "
                         "intervened upon. Unlike correlation-based SHAP, these effects are directional and actionable.",
    }


# ── Bayesian MSA ─────────────────────────────────────────────────────────

@register_template("bayes_msa")
def msa_default(stats, config):
    grr = stats.get("grr_percent")
    ndc = stats.get("ndc")
    repeat = stats.get("repeatability_pct")
    reprod = stats.get("reproducibility_pct")

    if grr is not None:
        if grr < 10:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Acceptable."
        elif grr < 30:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Marginal."
        else:
            verdict = f"Gage R&R = {_fmt(grr, 1)}% — Unacceptable."
        body = (f"GRR = {_fmt(grr, 1)}% of total variation. NDC (number of distinct categories) = {ndc}. "
                f"AIAG guideline: <10% acceptable, 10-30% marginal, >30% unacceptable. NDC should be ≥5.")
        if repeat is not None and reprod is not None:
            dominant = "repeatability (equipment variation)" if repeat > reprod else "reproducibility (operator variation)"
            body += f" Dominant source: {dominant}."
    else:
        verdict = "MSA complete."
        body = ""

    if grr and grr > 30:
        next_steps = "Measurement system unacceptable. Improve the dominant source — recalibrate the gage (repeatability) or standardize method (reproducibility)."
    elif grr and grr > 10:
        next_steps = "Conditionally acceptable. Consider improvement if process capability is marginal."
    else:
        next_steps = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Variance components chart shows the relative contribution of repeatability, reproducibility, "
                         "and part-to-part variation. Measurement system is acceptable when part-to-part dominates.",
    }


# ── D-Type ───────────────────────────────────────────────────────────────

@register_template("d_type")
def d_type_default(stats, config):
    cpk = stats.get("cpk")
    p = stats.get("p_value")
    sig = stats.get("significant")
    divergence = stats.get("divergence") or stats.get("kl_divergence")

    if cpk is not None:
        verdict = f"D-Type Cpk = {_fmt(cpk)}."
    elif p is not None:
        verdict = f"D-Type significance: p = {_fmt(p, 4)}, {'significant' if sig else 'not significant'}."
    else:
        verdict = "D-Type analysis complete."

    body = ("D-Type uses KL/JS divergence rather than classical test statistics. "
            "More sensitive to distributional differences beyond mean and variance.")
    if divergence is not None:
        body += f" Measured divergence = {_fmt(divergence, 4)}."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Distribution has shifted — investigate the source of the change." if sig else "",
        "chart_guidance": "Overlay shows baseline vs current distributions. The shaded area between curves "
                         "represents the divergence — larger area = more change.",
    }


# ── SIOP ─────────────────────────────────────────────────────────────────

@register_template("siop")
def siop_default(stats, config):
    # ABC classification
    a = stats.get("A")
    if a is not None:
        b = stats.get("B", 0)
        c = stats.get("C", 0)
        total = a + b + c
        return {
            "verdict": f"ABC: {a} A-items (80% value), {b} B-items (15%), {c} C-items (5%).",
            "body": f"Pareto-based classification of {total} SKUs. A items = vital few (high value, tight control). "
                    f"C items = trivial many (low value, simplified control). Focus management attention on A items.",
            "next_steps": "Set different reorder policies by class: A=continuous review, B=periodic, C=simple min-max.",
            "chart_guidance": "The Pareto curve shows cumulative value percentage. The knee of the curve separates "
                             "A from B items. Vertical dashed lines mark the 80/95% thresholds.",
        }

    return {
        "verdict": "SIOP analysis complete.",
        "body": "",
        "next_steps": "",
        "chart_guidance": "The chart shows the classification result. Items are sorted by contribution to total value.",
    }
