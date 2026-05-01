"""SPC narrative templates — control charts, capability, advanced."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


def _pct(val):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.1%}"
    except (ValueError, TypeError):
        return str(val)


# ── Type-level default ──────────────────────────────────────────────────


@register_template("spc")
def spc_default(statistics, config):
    """Type-level default — used for any SPC analysis without a specific template."""
    n_ooc = statistics.get("n_ooc", 0)
    n_viol = statistics.get("n_run_violations", 0)
    in_control = statistics.get("in_control", True)
    ucl = statistics.get("ucl")
    cl = statistics.get("cl")
    lcl = statistics.get("lcl")

    if in_control and n_viol == 0:
        verdict = "Process in control — no out-of-control points or run rule violations."
        next_steps = "Continue routine monitoring. Consider capability analysis if spec limits are defined."
    elif n_ooc > 0 and n_viol > 0:
        rules = statistics.get("run_violations", [])
        rules_hit = sorted(set(v.get("rule", 0) for v in rules if isinstance(v, dict)))
        verdict = f"{n_ooc} OOC point(s) and {n_viol} run rule violation(s) — Nelson rules {rules_hit}."
        next_steps = (
            f"Investigate the {n_ooc} OOC points for assignable causes. "
            f"Run rule violations (rules {rules_hit}) indicate non-random patterns — "
            f"check for trends, shifts, or stratification."
        )
    elif n_ooc > 0:
        verdict = f"{n_ooc} out-of-control point(s) detected."
        next_steps = f"Investigate the {n_ooc} OOC points. Common causes: material lot changes, operator changes, fixture wear, measurement drift."
    else:
        rules = statistics.get("run_violations", [])
        rules_hit = sorted(set(v.get("rule", 0) for v in rules if isinstance(v, dict)))
        verdict = f"No OOC points, but {n_viol} run rule violation(s) — Nelson rules {rules_hit}."
        next_steps = "Run rule violations indicate non-random behavior even without OOC points. Look for gradual trends or stratification."

    body = ""
    if ucl is not None and cl is not None and lcl is not None:
        body = f"Control limits: UCL = {_fmt(ucl, 4)}, CL = {_fmt(cl, 4)}, LCL = {_fmt(lcl, 4)}."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Points beyond the red dashed lines (UCL/LCL) are out of control. "
                         "Amber diamonds mark run rule violations (Nelson rules). "
                         "Green zones show the 1σ/2σ bands.",
    }


# ── Individuals / Moving Range (I-MR) ──────────────────────────────────


@register_template("spc", "imr")
def imr(statistics, config):
    """I-MR chart — individuals and moving range."""
    n_ooc = statistics.get("n_ooc", 0)
    n_viol = statistics.get("n_run_violations", 0)
    in_control = statistics.get("in_control", True)

    if in_control and n_viol == 0:
        verdict = "I-MR chart: Process in control."
    else:
        verdict = f"I-MR chart: {n_ooc} OOC point(s), {n_viol} run rule violation(s)."

    return {
        "verdict": verdict,
        "body": "The I-MR chart monitors individual measurements and the moving range between "
                "consecutive points. Best for continuous data with subgroup size 1 (single measurement per time period). "
                "The moving range chart detects changes in process variability.",
        "next_steps": _control_chart_next_steps(n_ooc, n_viol, statistics),
        "chart_guidance": "Top chart: individual values vs control limits. "
                         "Bottom chart: moving range — spikes indicate sudden variability changes. "
                         "If only the range chart flags, the process spread changed; if only individuals flag, the mean shifted.",
    }


# ── X-bar / R and X-bar / S ────────────────────────────────────────────


@register_template("spc", "xbar_r")
@register_template("spc", "xbar_s")
def xbar(statistics, config):
    """X-bar chart with range or sigma companion."""
    n_ooc = statistics.get("n_ooc", 0)
    n_viol = statistics.get("n_run_violations", 0)
    sg_size = config.get("subgroup_size", 5)

    if statistics.get("in_control", True) and n_viol == 0:
        verdict = f"X-bar chart: Process in control (subgroup size = {sg_size})."
    else:
        verdict = f"X-bar chart: {n_ooc} OOC point(s), {n_viol} run rule violation(s)."

    return {
        "verdict": verdict,
        "body": f"X-bar chart monitors subgroup means (n = {sg_size}). "
                f"Subgroup averaging makes the chart more sensitive to small shifts than I-MR. "
                f"The companion range/sigma chart monitors within-subgroup variability.",
        "next_steps": _control_chart_next_steps(n_ooc, n_viol, statistics),
        "chart_guidance": "Top: subgroup means — detects shifts in process center. "
                         "Bottom: subgroup range/sigma — detects changes in spread. "
                         "If both flag simultaneously, a fundamental process change occurred.",
    }


# ── Attribute charts (p, np, c, u) ─────────────────────────────────────


@register_template("spc", "p_chart")
@register_template("spc", "np_chart")
def p_chart(statistics, config):
    """p-chart / np-chart — proportion or count of defectives."""
    n_ooc = statistics.get("n_ooc", 0)
    in_control = statistics.get("in_control", True)

    if in_control:
        verdict = "Attribute chart: Defective rate in control."
    else:
        verdict = f"Attribute chart: {n_ooc} subgroup(s) with abnormal defective rates."

    return {
        "verdict": verdict,
        "body": "Monitors the proportion (p) or count (np) of defective units per subgroup. "
                "Based on the binomial distribution — each unit is either conforming or defective.",
        "next_steps": f"Investigate {n_ooc} flagged subgroups for common defect types. Use Pareto analysis on defect categories." if n_ooc else "Rate is stable. Consider reducing the baseline through process improvement.",
        "chart_guidance": "Each point is one subgroup's defective rate. Variable control limits reflect different sample sizes. "
                         "Points above UCL indicate a spike in defects — check that subgroup's production conditions.",
    }


@register_template("spc", "c_chart")
@register_template("spc", "u_chart")
@register_template("spc", "laney_u")
def c_chart(statistics, config):
    """c-chart / u-chart — count of defects per unit."""
    n_ooc = statistics.get("n_ooc", 0)
    in_control = statistics.get("in_control", True)

    if in_control:
        verdict = "Defect count chart: Process in control."
    else:
        verdict = f"Defect count chart: {n_ooc} subgroup(s) with unusual defect counts."

    return {
        "verdict": verdict,
        "body": "Monitors defect counts (opportunities for failure). Based on the Poisson distribution. "
                "A single unit can have multiple defects, unlike the p-chart which tracks defective/not.",
        "next_steps": f"Investigate {n_ooc} flagged subgroups. Classify defects by type and location." if n_ooc else "Count is stable. Target specific defect types for reduction.",
        "chart_guidance": "Each point is the defect count for one inspection unit or time period. "
                         "High points indicate more defects than expected.",
    }


@register_template("spc", "laney_p")
def laney_p(statistics, config):
    """Laney p' chart — accounts for overdispersion."""
    n_ooc = statistics.get("n_ooc", 0)
    in_control = statistics.get("in_control", True)

    if in_control:
        verdict = "Laney p' chart: Process in control (overdispersion-adjusted)."
    else:
        verdict = f"Laney p' chart: {n_ooc} OOC point(s) after overdispersion correction."

    return {
        "verdict": verdict,
        "body": "The Laney p' chart adjusts control limits for overdispersion — when observed "
                "variation exceeds what the binomial model predicts. Standard p-charts with large "
                "sample sizes often give false alarms; Laney's correction prevents this.",
        "next_steps": f"Investigate {n_ooc} flagged subgroups." if n_ooc else "Stable with overdispersion correction applied.",
        "chart_guidance": "Limits are wider than a standard p-chart due to the sigma-Z adjustment. "
                         "This is correct — it accounts for sources of variation beyond simple random sampling.",
    }


# ── CUSUM / EWMA ───────────────────────────────────────────────────────


@register_template("spc", "cusum")
def cusum(statistics, config):
    """CUSUM chart — sensitive to small sustained shifts."""
    n_ooc = statistics.get("n_ooc", 0)

    if n_ooc == 0:
        verdict = "CUSUM: No sustained shift detected."
    else:
        verdict = f"CUSUM: Shift detected — {n_ooc} signal point(s)."

    return {
        "verdict": verdict,
        "body": "CUSUM (Cumulative Sum) accumulates deviations from target. Unlike Shewhart charts "
                "which look at each point independently, CUSUM detects small sustained shifts (0.5-2σ) "
                "much faster. Optimal for processes where gradual drift is the primary concern.",
        "next_steps": f"CUSUM detected a sustained shift. Investigate process drift — tool wear, material degradation, or calibration drift." if n_ooc else "No evidence of sustained drift. Process centered on target.",
        "chart_guidance": "V-mask or tabular CUSUM: the cumulative sum drifts away from zero when the process shifts. "
                         "A crossing of the decision boundary (h) confirms the shift.",
    }


@register_template("spc", "ewma")
def ewma(statistics, config):
    """EWMA chart — weighted moving average for shift detection."""
    n_ooc = statistics.get("n_ooc", 0)

    if n_ooc == 0:
        verdict = "EWMA: No shift detected."
    else:
        verdict = f"EWMA: {n_ooc} signal point(s) — process shift detected."

    return {
        "verdict": verdict,
        "body": "EWMA (Exponentially Weighted Moving Average) gives more weight to recent "
                "observations. Sensitive to small shifts like CUSUM, but the smoothing also makes "
                "it robust to non-normality. Good complement to Shewhart charts.",
        "next_steps": f"EWMA detected a shift. Check recent process changes." if n_ooc else "Stable. EWMA is particularly sensitive to small shifts — this is a strong signal of stability.",
        "chart_guidance": "The EWMA line smooths out noise. Points beyond limits indicate a sustained shift, "
                         "not just a single outlier. The smoothing parameter λ controls sensitivity.",
    }


# ── Multivariate ────────────────────────────────────────────────────────


@register_template("spc", "mewma")
@register_template("spc", "generalized_variance")
def multivariate(statistics, config):
    """MEWMA / Generalized Variance — multivariate monitoring."""
    n_ooc = statistics.get("n_ooc", 0)

    if n_ooc == 0:
        verdict = "Multivariate chart: Process in control across all variables."
    else:
        verdict = f"Multivariate chart: {n_ooc} signal point(s) — at least one variable shifted."

    return {
        "verdict": verdict,
        "body": "Multivariate charts monitor several correlated variables simultaneously. "
                "A signal means the combined process state is unusual — individual variables may each "
                "appear normal, but their joint behavior is abnormal.",
        "next_steps": f"Decompose the {n_ooc} signals: which variable(s) contribute most? Run individual charts per variable to isolate the source." if n_ooc else "All variables stable in combination.",
        "chart_guidance": "Each point summarizes the multivariate state. A signal means the combination "
                         "of variables is unusual — check individual charts to find which variable moved.",
    }


# ── Capability ──────────────────────────────────────────────────────────


@register_template("spc", "capability")
@register_template("spc", "nonnormal_capability")
@register_template("spc", "between_within")
@register_template("spc", "capability_sixpack")
def capability(statistics, config):
    """Capability analysis — Cp, Cpk, Pp, Ppk."""
    cpk = statistics.get("cpk")
    ppk = statistics.get("ppk")
    cp = statistics.get("cp")
    pct_out = statistics.get("percent_out")

    idx = cpk or ppk
    if idx is not None:
        idx_val = float(idx)
        idx_name = "Cpk" if cpk is not None else "Ppk"
        if idx_val >= 1.33:
            verdict = f"Process CAPABLE — {idx_name} = {_fmt(idx_val)}."
            rating = "capable"
        elif idx_val >= 1.0:
            verdict = f"Process MARGINAL — {idx_name} = {_fmt(idx_val)}, below 1.33 target."
            rating = "marginal"
        else:
            verdict = f"Process NOT CAPABLE — {idx_name} = {_fmt(idx_val)}, below 1.0 minimum."
            rating = "not_capable"
    else:
        verdict = "Capability analysis complete."
        rating = "unknown"

    body_parts = []
    if cp is not None:
        body_parts.append(f"Cp = {_fmt(cp)} (potential capability — ignores centering)")
    if cpk is not None:
        body_parts.append(f"Cpk = {_fmt(cpk)} (actual capability — accounts for centering)")
    if ppk is not None:
        body_parts.append(f"Ppk = {_fmt(ppk)} (overall performance — includes all variation)")
    if pct_out is not None:
        body_parts.append(f"Estimated {_fmt(pct_out, 2)}% out of spec")
    if cp is not None and cpk is not None:
        gap = float(cp) - float(cpk)
        if gap > 0.2:
            body_parts.append(f"Cp-Cpk gap = {_fmt(gap)} — process is off-center. Re-centering would improve capability without reducing variation")

    if rating == "not_capable":
        next_steps = "Process improvement required before production qualification. Focus on the dominant source of variation (within-subgroup vs between-subgroup). A process study can identify whether centering or spread is the primary issue."
    elif rating == "marginal":
        next_steps = "Conditionally acceptable. Prioritize centering (if Cp >> Cpk) or variation reduction (if Cp ≈ Cpk). Run control charts to verify stability before interpreting capability indices."
    else:
        if idx and float(idx) > 2.0:
            next_steps = "Excellent capability. Monitor for degradation with control charts. Consider whether tolerances can be tightened to capture value, or shift focus to other process steps."
        elif idx and float(idx) > 1.67:
            next_steps = "Strong capability. Continue routine monitoring. This process is a good candidate for reduced inspection frequency."
        else:
            next_steps = "Process meets minimum capability (Cpk ≥ 1.33). Monitor for degradation — any mean shift will push Cpk below the threshold. Consider targeting Cpk > 1.67 for additional margin."

    return {
        "verdict": verdict,
        "body": ". ".join(body_parts) + "." if body_parts else "",
        "next_steps": next_steps,
        "chart_guidance": "Histogram shows the data distribution relative to spec limits (red dashed lines). "
                         "The fitted normal curve shows expected performance. "
                         "Data outside spec limits = nonconforming product.",
    }


# ── Advanced / Special ──────────────────────────────────────────────────


@register_template("spc", "degradation_capability")
def degradation(statistics, config):
    """Degradation capability — Cpk trend over time."""
    return {
        "verdict": "Capability degradation analysis complete.",
        "body": "Tracks Cpk in rolling windows over time. A declining trend indicates "
                "process degradation — tool wear, material aging, or calibration drift.",
        "next_steps": "If Cpk is trending below 1.33, initiate preventive action before capability is lost.",
        "chart_guidance": "Green line = rolling Cpk. Dashed lines at 1.33 (target) and 1.0 (minimum). "
                         "A downward slope means the process is getting worse.",
    }


@register_template("spc", "conformal_control")
@register_template("spc", "conformal_monitor")
def conformal(statistics, config):
    """Conformal control — distribution-free adaptive limits."""
    n_ooc = statistics.get("n_ooc", 0)

    return {
        "verdict": f"Conformal chart: {n_ooc} OOC point(s)." if n_ooc else "Conformal chart: Process in control.",
        "body": "Distribution-free control limits based on conformal prediction. "
                "No normality assumption — limits adapt to any data distribution. "
                "Particularly useful for non-normal or skewed processes.",
        "next_steps": f"Investigate {n_ooc} points beyond conformal limits." if n_ooc else "Stable under distribution-free monitoring.",
        "chart_guidance": "Limits are derived from the data's own empirical distribution, "
                         "not from a parametric model. They are valid for any shape.",
    }


@register_template("spc", "entropy_spc")
def entropy(statistics, config):
    """Entropy-based SPC — information-theoretic anomaly detection."""
    n_ooc = statistics.get("n_ooc", 0)

    return {
        "verdict": f"Entropy SPC: {n_ooc} anomaly point(s) detected." if n_ooc else "Entropy SPC: No anomalies.",
        "body": "Monitors Shannon entropy of the process distribution over sliding windows. "
                "Entropy increases indicate the process is becoming more unpredictable. "
                "Sensitive to distributional changes that may not affect the mean or variance.",
        "next_steps": f"Investigate {n_ooc} entropy anomalies — the process distribution shape changed." if n_ooc else "Distribution shape is stable.",
        "chart_guidance": "Entropy values above the threshold indicate the process became more disordered or unpredictable.",
    }


@register_template("spc", "zone_chart")
def zone(statistics, config):
    """Zone chart — weighted scoring based on zone location."""
    n_ooc = statistics.get("n_ooc", 0)
    n_viol = statistics.get("n_run_violations", 0)

    if statistics.get("in_control", True) and n_viol == 0:
        verdict = "Zone chart: Process in control."
    else:
        verdict = f"Zone chart: {n_ooc} OOC point(s), {n_viol} zone rule violation(s)."

    return {
        "verdict": verdict,
        "body": "Zone chart assigns scores based on which sigma zone each point falls in. "
                "Points near limits score higher. Cumulative scores exceeding the threshold "
                "signal a process shift — even when no single point crosses the control limit.",
        "next_steps": _control_chart_next_steps(n_ooc, n_viol, statistics),
        "chart_guidance": "Zones A (3σ), B (2σ), C (1σ) are colored. Points in outer zones score higher. "
                         "A run of points in Zone B or C can trigger before any point reaches UCL/LCL.",
    }


@register_template("spc", "moving_average")
def moving_average(statistics, config):
    """Moving average chart — smoothed individuals."""
    n_ooc = statistics.get("n_ooc", 0)

    return {
        "verdict": f"Moving average: {n_ooc} OOC point(s)." if n_ooc else "Moving average: Process in control.",
        "body": "Smooths individual values by averaging a window of consecutive points. "
                "Reduces noise and makes trends more visible. Good for processes with "
                "high point-to-point variation.",
        "next_steps": f"Investigate {n_ooc} signals in the smoothed data — these represent sustained shifts, not noise." if n_ooc else "Smoothed process is stable.",
        "chart_guidance": "The smoothed line filters out random noise. Signals in this chart "
                         "represent real process changes, not single-point outliers.",
    }


# ── Helpers ─────────────────────────────────────────────────────────────


def _control_chart_next_steps(n_ooc, n_viol, statistics):
    """Build actionable next steps for control chart signals."""
    parts = []
    if n_ooc > 0:
        ooc_list = statistics.get("out_of_control", [])
        if ooc_list:
            first_few = ooc_list[:5]
            parts.append(f"Investigate OOC at observations {first_few}. Check 5M1E: Man, Machine, Material, Method, Measurement, Environment.")
        else:
            parts.append(f"Investigate {n_ooc} OOC points. Check 5M1E: Man, Machine, Material, Method, Measurement, Environment.")

    if n_viol > 0:
        violations = statistics.get("run_violations", [])
        rules_hit = sorted(set(v.get("rule", 0) for v in violations if isinstance(v, dict)))
        rule_guidance = {
            2: "Rule 2 (9 points same side): sustained shift — check for a step change in the process.",
            3: "Rule 3 (6 points trending): gradual drift — check tool wear, calibration, or material aging.",
            4: "Rule 4 (14 alternating): over-adjustment or two alternating streams mixed.",
            5: "Rule 5 (2/3 in Zone A): increased variability or a shift.",
            6: "Rule 6 (4/5 in Zone B+): subtle shift — the mean has moved.",
            7: "Rule 7 (15 in Zone C): reduced variability or measurement resolution issue — recalculate limits.",
            8: "Rule 8 (8 beyond Zone C): mixture of two distributions or sampling from different streams.",
        }
        for r in rules_hit:
            if r in rule_guidance:
                parts.append(rule_guidance[r])

    if not parts:
        parts.append("Continue routine monitoring.")

    return " ".join(parts)
