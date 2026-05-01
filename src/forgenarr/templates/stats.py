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


# ── Specific analysis templates ────────────────────────────────────────


@register_template("stats", "ttest")
@register_template("stats", "ttest2")
@register_template("stats", "paired_t")
def ttest_narrative(statistics, config):
    """t-test — compare means, interpret practical significance."""
    p = statistics.get("p_value")
    effect = statistics.get("effect_size")
    effect_label = statistics.get("effect_label", "Cohen's d")
    sig = statistics.get("significant", False)
    m1 = statistics.get("mean1")
    m2 = statistics.get("mean2")
    diff = statistics.get("mean_diff")
    ci_lo = statistics.get("ci_lower")
    ci_hi = statistics.get("ci_upper")

    if sig:
        verdict = f"Significant difference detected (p = {_fmt(p)})."
    else:
        verdict = f"No significant difference (p = {_fmt(p)})."

    body = f"Test statistic = {_fmt(statistics.get('statistic'))}. "
    if m1 is not None and m2 is not None:
        body += f"Group means: {_fmt(m1, 2)} vs {_fmt(m2, 2)}. "
    if diff is not None:
        body += f"Difference: {_fmt(diff, 3)}. "
    if effect is not None:
        magnitude = _effect_magnitude(effect)
        body += f"Effect size ({effect_label}): {_fmt(effect, 3)} ({magnitude}). "
    if ci_lo is not None and ci_hi is not None:
        body += f"95% CI: [{_fmt(ci_lo, 3)}, {_fmt(ci_hi, 3)}]."

    if sig and effect is not None:
        e = abs(float(effect))
        if e < 0.2:
            next_steps = "Statistically significant but trivial effect. Verify this difference matters operationally before acting."
        elif e < 0.5:
            next_steps = "Small-to-medium effect. Investigate root cause — is this shift from a specific lot, operator, or fixture?"
        else:
            next_steps = "Large effect. This is operationally meaningful — initiate containment and root cause analysis."
    elif sig:
        next_steps = "Significant difference detected. Check the box plot for distribution overlap and assess practical impact."
    else:
        next_steps = "No evidence of a difference at α = 0.05. If you suspect a real difference exists, consider increasing sample size."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The box plot shows group distributions. Look for overlap — less overlap suggests a more meaningful difference.",
    }


@register_template("stats", "anova")
@register_template("stats", "anova2")
@register_template("stats", "repeated_measures_anova")
@register_template("stats", "nested_anova")
def anova_narrative(statistics, config):
    """ANOVA — compare multiple groups."""
    p = statistics.get("p_value")
    sig = statistics.get("significant", False)
    effect = statistics.get("effect_size")
    group_means = statistics.get("group_means", {})

    if sig:
        verdict = f"Significant difference between groups (p = {_fmt(p)})."
    else:
        verdict = f"No significant difference between groups (p = {_fmt(p)})."

    body = f"F-statistic = {_fmt(statistics.get('statistic'))}. "
    if effect is not None:
        body += f"Effect size (η²): {_fmt(effect, 3)} — explains {_fmt(float(effect) * 100 if effect else 0, 1)}% of variance. "
    if group_means:
        means_str = ", ".join(f"{k}: {_fmt(v, 2)}" for k, v in group_means.items())
        body += f"Group means: {means_str}."

    if sig:
        next_steps = "At least one group differs. Run post-hoc comparisons (Tukey HSD) to identify which pairs differ. Check the box plot for the largest gaps."
    else:
        next_steps = "Groups appear equivalent. If you expected a difference, check for adequate sample size or high within-group variability."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The box plot shows each group's distribution. Look for non-overlapping boxes — those groups are likely different.",
    }


@register_template("stats", "mann_whitney")
@register_template("stats", "wilcoxon")
def nonparam_twosample_narrative(statistics, config):
    """Mann-Whitney U / Wilcoxon — nonparametric two-sample comparison."""
    p = statistics.get("p_value")
    sig = statistics.get("significant", False)
    effect = statistics.get("effect_size") or statistics.get("rank_biserial")
    n = statistics.get("n")

    test_name = "Mann-Whitney U" if statistics.get("test", "").startswith("mann") else "Wilcoxon signed-rank"

    if sig:
        verdict = f"Significant difference detected ({test_name}, p = {_fmt(p)})."
        if effect is not None and abs(float(effect)) > 0.5:
            next_steps = "Large rank-based effect. Investigate root cause — this difference is both statistically and practically significant."
        else:
            next_steps = "Statistically significant but check the effect size — small rank differences may not be operationally meaningful."
    else:
        verdict = f"No significant difference ({test_name}, p = {_fmt(p)})."
        next_steps = "No evidence of a difference in the distribution locations. If you suspect a real difference exists, consider increasing sample size."

    body = f"{test_name} test statistic = {_fmt(statistics.get('statistic'))}."
    if effect is not None:
        body += f" Rank-biserial correlation = {_fmt(effect, 3)} (effect size)."
    if n:
        body += f" n = {n}."
    body += f" This test compares distributions without assuming normality — robust to outliers and skewness."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The box plot compares the two distributions. Since this is a rank-based test, focus on median differences rather than mean differences.",
    }


@register_template("stats", "kruskal")
@register_template("stats", "friedman")
@register_template("stats", "mood_median")
def nonparam_anova_narrative(statistics, config):
    """Nonparametric multi-group comparison."""
    p = statistics.get("p_value")
    sig = statistics.get("significant", False)

    if sig:
        verdict = f"Significant difference between groups (p = {_fmt(p)})."
        next_steps = "Groups differ. Run Dunn's post-hoc test to find which pairs. This test doesn't assume normality — appropriate for skewed or ordinal data."
    else:
        verdict = f"No significant difference between groups (p = {_fmt(p)})."
        next_steps = "No evidence of difference. The nonparametric test has less power than ANOVA — if data is approximately normal, consider the parametric version."

    return {
        "verdict": verdict,
        "body": f"Test statistic = {_fmt(statistics.get('statistic'))}.",
        "next_steps": next_steps,
        "chart_guidance": "The box plot shows each group. Compare medians (center lines) — the nonparametric test is based on ranks, not means.",
    }


@register_template("stats", "correlation")
@register_template("stats", "spearman")
def correlation_narrative(statistics, config):
    """Correlation — strength and direction of linear relationship."""
    p = statistics.get("p_value")
    r = statistics.get("statistic") or statistics.get("effect_size")
    sig = statistics.get("significant", False)

    if r is not None:
        r_val = float(r)
        direction = "positive" if r_val > 0 else "negative"
        strength = "weak" if abs(r_val) < 0.3 else "moderate" if abs(r_val) < 0.7 else "strong"
        verdict = f"{strength.title()} {direction} correlation (r = {_fmt(r, 3)}, p = {_fmt(p)})."
        body = f"r = {_fmt(r, 3)}, r² = {_fmt(r_val**2, 3)} — {_fmt(r_val**2 * 100, 1)}% of variance explained."
    else:
        verdict = f"Correlation: p = {_fmt(p)}."
        body = ""

    if sig:
        next_steps = "Correlation does not imply causation. If you suspect a causal link, design a controlled experiment. Check the scatter plot for outliers that may inflate or deflate the correlation."
    else:
        next_steps = "No significant linear relationship detected. Check the scatter plot — there may be a nonlinear pattern."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Each point is one observation. Look for clusters, outliers, or curvature — these can't be captured by a single correlation coefficient.",
    }


@register_template("stats", "regression")
@register_template("stats", "robust_regression")
@register_template("stats", "stepwise")
@register_template("stats", "best_subsets")
@register_template("stats", "glm")
def regression_narrative(statistics, config):
    """Regression — model fit and diagnostics."""
    p = statistics.get("p_value")
    r2 = statistics.get("r_squared")
    adj_r2 = statistics.get("adj_r_squared")
    sig = statistics.get("significant", False)

    if r2 is not None:
        r2_val = float(r2)
        if r2_val >= 0.9:
            fit_quality = "excellent"
        elif r2_val >= 0.7:
            fit_quality = "good"
        elif r2_val >= 0.5:
            fit_quality = "moderate"
        else:
            fit_quality = "weak"
        verdict = f"{fit_quality.title()} model fit (R² = {_fmt(r2, 3)}, p = {_fmt(p)})."
    else:
        verdict = f"Regression: p = {_fmt(p)}."

    body = ""
    if r2 is not None:
        body += f"R² = {_fmt(r2, 3)} — model explains {_fmt(float(r2) * 100, 1)}% of variance. "
    if adj_r2 is not None:
        body += f"Adjusted R² = {_fmt(adj_r2, 3)}. "
    coeffs = statistics.get("coefficients")
    if coeffs and isinstance(coeffs, (list, dict)):
        if isinstance(coeffs, dict):
            coeff_str = ", ".join(f"{k} = {_fmt(v, 3)}" for k, v in coeffs.items())
        else:
            coeff_str = ", ".join(f"β{i} = {_fmt(c, 3)}" for i, c in enumerate(coeffs))
        body += f"Coefficients: {coeff_str}."

    next_steps = "Check the four-in-one residual diagnostics: (1) Residuals vs fitted — look for patterns (fanning = heteroscedasticity). (2) Q-Q plot — points should follow the diagonal (departures = non-normality). (3) Residual histogram — should be roughly bell-shaped. (4) Residuals vs order — trends indicate time-dependent effects."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The scatter plot shows the relationship. The four residual diagnostic plots check whether the model assumptions hold — fix violations before trusting the model.",
    }


@register_template("stats", "descriptive")
@register_template("stats", "graphical_summary")
@register_template("stats", "auto_profile")
@register_template("stats", "data_profile")
def descriptive_narrative(statistics, config):
    """Descriptive statistics — summarize distribution shape."""
    mean = statistics.get("mean")
    std = statistics.get("std") or statistics.get("stdev")
    median = statistics.get("median")
    skew = statistics.get("skewness") or statistics.get("skew")
    kurt = statistics.get("kurtosis")
    n = statistics.get("n") or statistics.get("count")

    parts = []
    if n is not None:
        parts.append(f"n = {n}")
    if mean is not None:
        parts.append(f"mean = {_fmt(mean, 3)}")
    if std is not None:
        parts.append(f"σ = {_fmt(std, 3)}")
    if median is not None:
        parts.append(f"median = {_fmt(median, 3)}")

    verdict = f"Summary: {', '.join(parts)}." if parts else "Descriptive analysis complete."

    body = ""
    if skew is not None:
        s = float(skew)
        if abs(s) < 0.5:
            body += "Distribution is approximately symmetric. "
        elif s > 0:
            body += f"Right-skewed (skewness = {_fmt(skew, 3)}) — tail extends toward higher values. "
        else:
            body += f"Left-skewed (skewness = {_fmt(skew, 3)}) — tail extends toward lower values. "
    if kurt is not None:
        k = float(kurt)
        if k > 1:
            body += f"Heavy-tailed (kurtosis = {_fmt(kurt, 3)}) — more outlier-prone than normal. "
        elif k < -1:
            body += f"Light-tailed (kurtosis = {_fmt(kurt, 3)}) — fewer extreme values than normal. "

    if mean is not None and std is not None and float(std) > 0:
        cv = abs(float(std) / float(mean)) * 100 if float(mean) != 0 else 0
        if cv > 30:
            body += f"High variability (CV = {_fmt(cv, 1)}%). "

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Check the histogram for unexpected modes (peaks), gaps, or outliers. If the distribution is non-normal, consider a Box-Cox or Johnson transform before running parametric tests.",
        "chart_guidance": "The histogram shows the data distribution with a normal overlay. Departures from the bell curve suggest non-normality.",
    }


@register_template("stats", "normality")
def normality_narrative(statistics, config):
    """Normality test — assess distribution shape."""
    p = statistics.get("p_value")
    sig = statistics.get("significant", False)
    test_name = statistics.get("test", "Shapiro-Wilk")
    n = statistics.get("n")
    skew = statistics.get("skewness")
    kurt = statistics.get("kurtosis")
    col = config.get("column", "data")

    if sig:
        verdict = f"Data is NOT normally distributed (p = {_fmt(p)})."
        next_steps = "Non-normality detected. Options: (1) Use nonparametric tests (Mann-Whitney, Kruskal-Wallis). (2) Transform the data (Box-Cox, Johnson). (3) For large samples (n > 30), parametric tests are often robust to mild non-normality."
    else:
        verdict = f"No evidence against normality (p = {_fmt(p)})."
        next_steps = "Data is consistent with a normal distribution. Parametric tests (t-test, ANOVA, regression) are appropriate."

    body = f"{test_name} test statistic = {_fmt(statistics.get('statistic'))}."
    if n:
        body += f" Sample size n = {n}."
    if skew is not None:
        body += f" Skewness = {_fmt(skew, 2)} ({'right-skewed' if skew > 0.5 else 'left-skewed' if skew < -0.5 else 'approximately symmetric'})."
    if kurt is not None:
        body += f" Kurtosis = {_fmt(kurt, 2)} ({'heavy-tailed' if kurt > 3.5 else 'light-tailed' if kurt < 2.5 else 'normal-like tails'})."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The Q-Q plot is the key visual — points should follow the diagonal. S-shaped departures indicate skewness; bowed departures indicate heavy or light tails.",
    }


@register_template("stats", "chi2")
@register_template("stats", "fisher_exact")
def chi2_narrative(statistics, config):
    """Chi-square / Fisher exact — association between categorical variables."""
    p = statistics.get("p_value")
    sig = statistics.get("significant", False)
    cramers = statistics.get("cramers_v")
    n = statistics.get("n")
    df = statistics.get("df")

    if sig:
        verdict = f"Significant association between variables (p = {_fmt(p)})."
        next_steps = "The variables are not independent. Examine the mosaic plot to see which cells deviate from expected — larger tiles indicate more observations."
    else:
        verdict = f"No significant association (p = {_fmt(p)})."
        next_steps = "Variables appear independent. If you expected an association, check for adequate sample size — expected cell counts below 5 can reduce test power."

    body = f"χ² = {_fmt(statistics.get('statistic'))}, df = {df if df is not None else 'N/A'}."
    if n:
        body += f" Total observations: {n}."
    if cramers is not None:
        if cramers < 0.1:
            strength = "negligible"
        elif cramers < 0.3:
            strength = "weak"
        elif cramers < 0.5:
            strength = "moderate"
        else:
            strength = "strong"
        body += f" Cramér's V = {_fmt(cramers, 3)} ({strength} association)."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The mosaic plot shows each cell's proportion. Departures from a uniform grid indicate association — look for unexpectedly large or small cells.",
    }


@register_template("stats", "gage_rr")
@register_template("stats", "gage_rr_nested")
@register_template("stats", "gage_rr_expanded")
def gage_rr_narrative(statistics, config):
    """Gage R&R — measurement system analysis."""
    grr = statistics.get("gage_rr_pct") or statistics.get("total_gage_rr")
    repeat = statistics.get("repeatability_pct") or statistics.get("repeatability")
    reprod = statistics.get("reproducibility_pct") or statistics.get("reproducibility")
    ndc = statistics.get("ndc") or statistics.get("number_distinct_categories")

    if grr is not None:
        grr_val = float(grr)
        if grr_val < 10:
            verdict = f"Measurement system ACCEPTABLE (Gage R&R = {_fmt(grr, 1)}%)."
            rating = "acceptable"
        elif grr_val < 30:
            verdict = f"Measurement system MARGINAL (Gage R&R = {_fmt(grr, 1)}%)."
            rating = "marginal"
        else:
            verdict = f"Measurement system UNACCEPTABLE (Gage R&R = {_fmt(grr, 1)}%)."
            rating = "unacceptable"
    else:
        verdict = "Gage R&R analysis complete."
        rating = "unknown"

    body = ""
    if repeat is not None:
        body += f"Repeatability: {_fmt(repeat, 1)}%. "
    if reprod is not None:
        body += f"Reproducibility: {_fmt(reprod, 1)}%. "
    if ndc is not None:
        body += f"Number of distinct categories: {ndc}. "
        if isinstance(ndc, (int, float)) and ndc < 5:
            body += "NDC < 5 — measurement system cannot adequately distinguish parts. "

    if rating == "unacceptable":
        if repeat and reprod and float(repeat) > float(reprod):
            next_steps = "Repeatability is the dominant source — focus on gage maintenance, calibration, or replacement."
        elif repeat and reprod:
            next_steps = "Reproducibility is the dominant source — focus on operator training, standardized work, or fixture consistency."
        else:
            next_steps = "Gage R&R exceeds 30%. This measurement system is not capable for production decisions. Fix before using data for SPC or capability studies."
    elif rating == "marginal":
        next_steps = "Conditionally acceptable. May be adequate depending on application criticality. Consider improvement actions."
    else:
        next_steps = "Measurement system is adequate. Proceed with process capability studies."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "The component chart shows variance breakdown. The 30% line is the rejection threshold; 10% is the target. Check which component (repeatability vs reproducibility) dominates.",
    }


def _effect_magnitude(effect):
    """Interpret Cohen's d magnitude."""
    if effect is None:
        return "unknown"
    try:
        e = abs(float(effect))
        if e < 0.2:
            return "trivial"
        if e < 0.5:
            return "small"
        if e < 0.8:
            return "medium"
        return "large"
    except (ValueError, TypeError):
        return "unknown"
