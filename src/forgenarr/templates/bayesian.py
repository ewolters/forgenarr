"""Bayesian analysis narrative templates."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("bayesian")
def bayesian_default(stats, config):
    bf10 = stats.get("bf10")
    bf_label = stats.get("bf_label", "")

    if bf10 is not None:
        verdict = f"BF₁₀ = {_fmt(bf10, 1)} ({bf_label})."
        if bf10 > 10:
            body = f"Strong Bayesian evidence (BF₁₀ = {_fmt(bf10, 1)}). The data are {_fmt(bf10, 1)}× more likely under the alternative than the null."
        elif bf10 > 3:
            body = f"Moderate evidence (BF₁₀ = {_fmt(bf10, 1)}). Suggestive but not conclusive — more data would sharpen the inference."
        elif bf10 > 1:
            body = f"Weak evidence (BF₁₀ = {_fmt(bf10, 1)}). The data barely favor the alternative."
        else:
            body = f"Evidence favors the null (BF₁₀ = {_fmt(bf10, 1)} < 1). The data support no effect."
    else:
        verdict = "Bayesian analysis complete."
        body = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Compare with frequentist p-value for convergent evidence." if bf10 and bf10 > 3 else "",
        "chart_guidance": "Histogram shows the posterior distribution. Wider = more uncertainty.",
    }


@register_template("bayesian", "bayes_ttest")
def bayes_ttest(stats, config):
    bf10 = stats.get("bf10")
    bf_label = stats.get("bf_label", "")
    post_mean = stats.get("posterior_mean") or stats.get("mean_diff")

    if bf10 and bf10 > 10:
        verdict = f"Strong evidence of difference (BF₁₀ = {_fmt(bf10, 1)})."
    elif bf10 and bf10 > 3:
        verdict = f"Moderate evidence (BF₁₀ = {_fmt(bf10, 1)})."
    elif bf10 and bf10 < 1/3:
        verdict = f"Evidence supports no difference (BF₁₀ = {_fmt(bf10, 2)})."
    else:
        verdict = f"Inconclusive (BF₁₀ = {_fmt(bf10, 1) if bf10 else 'N/A'})."

    return {
        "verdict": verdict,
        "body": f"Bayesian t-test with BF₁₀ = {_fmt(bf10, 1)}. "
                f"{'Posterior mean difference = ' + _fmt(post_mean) + '.' if post_mean else ''} "
                f"Unlike p-values, the Bayes Factor quantifies evidence for both hypotheses.",
        "next_steps": "",
        "chart_guidance": "Posterior distribution of the mean difference. Credible interval shows plausible values.",
    }


@register_template("bayesian", "bayes_ab")
def bayes_ab(stats, config):
    bf10 = stats.get("bf10")
    p_better = stats.get("p_b_better") or stats.get("probability_b_better")

    if p_better and p_better > 0.95:
        verdict = f"B wins — {_fmt(p_better, 1)}% probability of being better."
    elif p_better and p_better < 0.05:
        verdict = f"A wins — {_fmt(1-p_better, 1)}% probability of being better."
    else:
        verdict = f"No clear winner yet (P(B better) = {_fmt(p_better, 1) if p_better else 'N/A'}%)."

    return {
        "verdict": verdict,
        "body": "Bayesian A/B test with Beta-Binomial model. No fixed sample size needed — "
                "the posterior updates continuously. Check back when the probability crosses 95%.",
        "next_steps": "Collect more data if inconclusive." if not p_better or 0.05 < p_better < 0.95 else "",
        "chart_guidance": "Posterior distributions for each variant's conversion rate.",
    }
