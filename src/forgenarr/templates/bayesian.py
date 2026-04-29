"""Bayesian analysis narrative templates."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


def _bf_interpret(bf10):
    """Interpret Bayes Factor on the Jeffreys scale."""
    if bf10 is None:
        return "N/A", "unknown"
    try:
        bf = float(bf10)
    except (ValueError, TypeError):
        return str(bf10), "unknown"
    if bf > 100:
        return f"BF₁₀ = {_fmt(bf, 1)}", "decisive"
    if bf > 30:
        return f"BF₁₀ = {_fmt(bf, 1)}", "very strong"
    if bf > 10:
        return f"BF₁₀ = {_fmt(bf, 1)}", "strong"
    if bf > 3:
        return f"BF₁₀ = {_fmt(bf, 1)}", "moderate"
    if bf > 1:
        return f"BF₁₀ = {_fmt(bf, 1)}", "anecdotal"
    if bf > 1 / 3:
        return f"BF₁₀ = {_fmt(bf, 2)}", "anecdotal for null"
    if bf > 1 / 10:
        return f"BF₁₀ = {_fmt(bf, 2)}", "moderate for null"
    return f"BF₁₀ = {_fmt(bf, 3)}", "strong for null"


# ── Type-level default ──────────────────────────────────────────────────


@register_template("bayesian")
def bayesian_default(stats, config):
    """Type-level default for Bayesian analyses."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)

    if bf10 is not None:
        bf = float(bf10)
        if bf > 10:
            verdict = f"Strong Bayesian evidence ({bf_str})."
            body = f"The data are {_fmt(bf, 1)}× more likely under the alternative than the null."
        elif bf > 3:
            verdict = f"Moderate evidence ({bf_str})."
            body = f"Suggestive but not conclusive ({strength}). More data would sharpen the inference."
        elif bf > 1:
            verdict = f"Weak evidence ({bf_str})."
            body = f"The data barely favor the alternative ({strength})."
        elif bf > 1 / 3:
            verdict = f"Inconclusive ({bf_str})."
            body = "Neither hypothesis is clearly supported. More data needed."
        else:
            verdict = f"Evidence favors the null ({bf_str})."
            body = f"The data support no effect ({strength})."
    else:
        verdict = "Bayesian analysis complete."
        body = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Compare with frequentist p-value for convergent evidence." if bf10 and float(bf10) > 3 else "",
        "chart_guidance": "Histogram shows the posterior distribution. Wider = more uncertainty. "
                         "The credible interval (shaded region) contains the most plausible parameter values.",
    }


# ── Bayesian t-test ─────────────────────────────────────────────────────


@register_template("bayesian", "bayes_ttest")
def bayes_ttest(stats, config):
    """Bayesian t-test — compare means with Bayes Factor."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)
    post_mean = stats.get("posterior_mean") or stats.get("mean_diff")
    hdi_lo = stats.get("hdi_lower") or stats.get("ci_lower")
    hdi_hi = stats.get("hdi_upper") or stats.get("ci_upper")

    if bf10 is not None:
        bf = float(bf10)
        if bf > 10:
            verdict = f"Strong evidence of difference ({bf_str})."
        elif bf > 3:
            verdict = f"Moderate evidence of difference ({bf_str})."
        elif bf < 1 / 3:
            verdict = f"Evidence supports no difference ({bf_str})."
        else:
            verdict = f"Inconclusive ({bf_str})."
    else:
        verdict = "Bayesian t-test complete."

    body = f"Bayesian t-test: {bf_str}. "
    if post_mean is not None:
        body += f"Posterior mean difference = {_fmt(post_mean)}. "
    if hdi_lo is not None and hdi_hi is not None:
        body += f"95% HDI: [{_fmt(hdi_lo)}, {_fmt(hdi_hi)}]. "
    body += "Unlike p-values, the Bayes Factor quantifies evidence for both hypotheses — it can support the null."

    if bf10 and float(bf10) > 10:
        next_steps = "Strong evidence of a real difference. Investigate the cause and assess practical significance."
    elif bf10 and float(bf10) < 1 / 3:
        next_steps = "Evidence supports equivalence. If this is a quality decision, the Bayes Factor provides direct probability — no need for a separate equivalence test."
    else:
        next_steps = "Collect more data to sharpen the Bayes Factor. Bayesian updating allows sequential testing without alpha inflation."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Posterior distribution of the mean difference. "
                         "If the credible interval excludes zero, there is a meaningful difference. "
                         "Width reflects remaining uncertainty.",
    }


# ── Bayesian A/B test ───────────────────────────────────────────────────


@register_template("bayesian", "bayes_ab")
def bayes_ab(stats, config):
    """Bayesian A/B test — Beta-Binomial comparison."""
    bf10 = stats.get("bf10")
    p_better = stats.get("p_b_better") or stats.get("probability_b_better")

    if p_better is not None:
        pb = float(p_better)
        if pb > 0.95:
            verdict = f"B wins — {_fmt(pb * 100, 1)}% probability of being better."
        elif pb < 0.05:
            verdict = f"A wins — {_fmt((1 - pb) * 100, 1)}% probability of being better."
        else:
            verdict = f"No clear winner (P(B better) = {_fmt(pb * 100, 1)}%)."
    else:
        verdict = "Bayesian A/B test complete."

    return {
        "verdict": verdict,
        "body": "Beta-Binomial model with conjugate prior. No fixed sample size needed — "
                "the posterior updates continuously. Unlike frequentist A/B testing, "
                "you can check results at any time without p-value inflation.",
        "next_steps": "Collect more data if inconclusive. Decision threshold is typically 95%." if not p_better or 0.05 < float(p_better) < 0.95 else "Decision reached. Implement the winning variant.",
        "chart_guidance": "Posterior distributions for each variant's conversion rate. "
                         "Less overlap = more confidence in the winner.",
    }


# ── Bayesian ANOVA ──────────────────────────────────────────────────────


@register_template("bayesian", "bayes_anova")
def bayes_anova(stats, config):
    """Bayesian ANOVA — group comparison with inclusion Bayes Factors."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)

    if bf10 and float(bf10) > 10:
        verdict = f"Strong evidence that groups differ ({bf_str})."
        next_steps = "The factor matters. Examine posterior group means to identify which groups drive the difference."
    elif bf10 and float(bf10) > 3:
        verdict = f"Moderate evidence of group differences ({bf_str})."
        next_steps = "Suggestive result. Consider increasing sample size per group for sharper inference."
    else:
        verdict = f"No strong evidence of group differences ({bf_str})."
        next_steps = "Groups may be equivalent. The Bayes Factor directly supports this conclusion — no need for a separate equivalence test."

    return {
        "verdict": verdict,
        "body": f"Bayesian one-way ANOVA: {bf_str} ({strength}). "
                f"Compares a model with group effects to a null model with a single grand mean.",
        "next_steps": next_steps,
        "chart_guidance": "Posterior distributions per group. Overlapping distributions suggest similar groups.",
    }


# ── Bayesian regression ─────────────────────────────────────────────────


@register_template("bayesian", "bayes_regression")
def bayes_regression(stats, config):
    """Bayesian regression — posterior on coefficients."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)
    r2 = stats.get("r_squared") or stats.get("bayes_r_squared")

    body = f"Bayesian regression: {bf_str} ({strength}). "
    if r2 is not None:
        body += f"Bayesian R² = {_fmt(r2)} — accounts for model complexity via the prior. "
    body += "Posterior distributions on coefficients show both the estimate and its uncertainty."

    return {
        "verdict": f"Bayesian regression: {bf_str} ({strength})." if bf10 else "Bayesian regression complete.",
        "body": body,
        "next_steps": "Check posterior predictive checks for model adequacy. "
                     "Bayesian credible intervals on coefficients are directly interpretable as probability statements.",
        "chart_guidance": "Coefficient posteriors show plausible values. "
                         "If a coefficient's HDI excludes zero, that predictor has a credible effect.",
    }


# ── Bayesian proportion ─────────────────────────────────────────────────


@register_template("bayesian", "bayes_proportion")
def bayes_proportion(stats, config):
    """Bayesian proportion test — Beta posterior."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)
    post_mean = stats.get("posterior_mean")
    hdi_lo = stats.get("hdi_lower")
    hdi_hi = stats.get("hdi_upper")

    body = f"Beta posterior on proportion. {bf_str} ({strength}). "
    if post_mean is not None:
        body += f"Posterior mean = {_fmt(post_mean)}. "
    if hdi_lo is not None and hdi_hi is not None:
        body += f"95% HDI: [{_fmt(hdi_lo)}, {_fmt(hdi_hi)}]."

    return {
        "verdict": f"Bayesian proportion: {bf_str} ({strength})." if bf10 else "Bayesian proportion complete.",
        "body": body,
        "next_steps": "The HDI directly tells you the plausible range for the true proportion.",
        "chart_guidance": "Beta posterior distribution. Narrower = more certainty about the true proportion.",
    }


# ── Bayesian correlation ────────────────────────────────────────────────


@register_template("bayesian", "bayes_correlation")
def bayes_correlation(stats, config):
    """Bayesian correlation — posterior on rho."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)
    post_rho = stats.get("posterior_rho") or stats.get("posterior_mean")

    body = f"Posterior on correlation coefficient. {bf_str} ({strength}). "
    if post_rho is not None:
        body += f"Posterior ρ = {_fmt(post_rho)}. "
    body += "Unlike frequentist correlation, the posterior gives a full distribution — not just a point estimate and p-value."

    return {
        "verdict": f"Bayesian correlation: {bf_str} ({strength})." if bf10 else "Bayesian correlation complete.",
        "body": body,
        "next_steps": "If the HDI on ρ excludes zero, there is a credible linear relationship.",
        "chart_guidance": "Posterior distribution of ρ. If it's concentrated near zero, no relationship exists.",
    }


# ── Bayesian changepoint ────────────────────────────────────────────────


@register_template("bayesian", "bayes_changepoint")
def bayes_changepoint(stats, config):
    """Bayesian changepoint detection — posterior on change location."""
    n_changes = stats.get("n_changepoints", 0)
    locations = stats.get("changepoint_locations", [])

    if n_changes > 0:
        verdict = f"{n_changes} changepoint(s) detected at observation(s) {locations[:5]}."
        next_steps = f"Investigate what changed at observation(s) {locations[:5]}. Common causes: material lot change, operator shift, equipment maintenance."
    else:
        verdict = "No changepoints detected — process is stable."
        next_steps = ""

    return {
        "verdict": verdict,
        "body": f"Bayesian changepoint analysis detects structural breaks in the process. "
                f"{'Posterior probability concentrated at specific locations indicates high confidence.' if n_changes else 'No evidence of structural breaks.'}",
        "next_steps": next_steps,
        "chart_guidance": "Vertical lines mark detected changepoints. The posterior probability at each point "
                         "reflects confidence that a change occurred there.",
    }


# ── Bayesian capability ─────────────────────────────────────────────────


@register_template("bayesian", "bayes_capability_prediction")
def bayes_capability(stats, config):
    """Bayesian capability prediction — posterior Cpk with uncertainty."""
    cpk_mean = stats.get("cpk_mean") or stats.get("posterior_cpk")
    p_above_133 = stats.get("p_above_133")

    if cpk_mean is not None:
        cpk = float(cpk_mean)
        if cpk >= 1.33:
            verdict = f"Bayesian Cpk = {_fmt(cpk)} — process capable."
        elif cpk >= 1.0:
            verdict = f"Bayesian Cpk = {_fmt(cpk)} — marginal capability."
        else:
            verdict = f"Bayesian Cpk = {_fmt(cpk)} — not capable."
    else:
        verdict = "Bayesian capability prediction complete."

    body = "Full posterior distribution on Cpk — not just a point estimate. "
    if p_above_133 is not None:
        body += f"P(Cpk ≥ 1.33) = {_fmt(float(p_above_133) * 100, 1)}%. "
    body += "The posterior width reflects sample size — more data narrows uncertainty."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Use the posterior probability directly for process qualification decisions." if cpk_mean else "",
        "chart_guidance": "Histogram shows the posterior Cpk distribution. The green line at 1.33 is the target.",
    }


# ── Bayesian equivalence ────────────────────────────────────────────────


@register_template("bayesian", "bayes_equivalence")
def bayes_equivalence(stats, config):
    """Bayesian equivalence — ROPE-based decision."""
    bf10 = stats.get("bf10")
    p_rope = stats.get("p_in_rope") or stats.get("probability_in_rope")

    if p_rope is not None:
        p = float(p_rope)
        if p > 0.95:
            verdict = f"Practically equivalent — {_fmt(p * 100, 1)}% of posterior in ROPE."
        elif p > 0.5:
            verdict = f"Inconclusive — {_fmt(p * 100, 1)}% of posterior in ROPE."
        else:
            verdict = f"Not equivalent — only {_fmt(p * 100, 1)}% of posterior in ROPE."
    else:
        verdict = "Bayesian equivalence test complete."

    return {
        "verdict": verdict,
        "body": "ROPE (Region of Practical Equivalence) analysis. "
                "If > 95% of the posterior falls within the ROPE, the difference is practically negligible. "
                "This directly answers 'are they the same?' — unlike a non-significant p-value which only says 'we can't prove they differ.'",
        "next_steps": "If equivalent, no further action needed. If not, the posterior shows the magnitude of the difference.",
        "chart_guidance": "Posterior distribution with ROPE region shaded. More posterior mass inside the ROPE = stronger equivalence.",
    }


# ── Bayesian chi-square ─────────────────────────────────────────────────


@register_template("bayesian", "bayes_chi2")
def bayes_chi2(stats, config):
    """Bayesian contingency test — Dirichlet-Multinomial model."""
    bf10 = stats.get("bf10")
    bf_str, strength = _bf_interpret(bf10)

    return {
        "verdict": f"Bayesian association test: {bf_str} ({strength})." if bf10 else "Bayesian association test complete.",
        "body": f"Dirichlet-Multinomial model for categorical data. {bf_str}. "
                f"Compares a model with association to one with independence.",
        "next_steps": "If BF₁₀ > 10, the association is credible. Examine which cells drive the deviation from independence.",
        "chart_guidance": "Posterior on the association parameter. Wider distributions = less certainty.",
    }
