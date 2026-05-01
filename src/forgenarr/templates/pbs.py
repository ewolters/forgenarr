"""PBS narrative templates — Process Belief System analyses."""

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


@register_template("pbs", "pbs_belief")
def belief(stats, config):
    sp = stats.get("shift_probability", 0)
    status = stats.get("status", "UNKNOWN")
    n = stats.get("n_observations", 0)
    col = config.get("column", "measurement")

    if sp >= 0.95:
        verdict = f"ALARM — P(shift) = {_fmt(sp)} on '{col}'. Investigate immediately."
        next_steps = "Identify the assignable cause. Check recent material lots, operator changes, or equipment events."
    elif sp >= 0.5:
        verdict = f"CAUTION — P(shift) = {_fmt(sp)} on '{col}'. Elevated shift probability."
        next_steps = "Monitor closely. Run PBS Full Dashboard for multi-stream assessment."
    else:
        verdict = f"Process stable — P(shift) = {_fmt(sp)} on '{col}'."
        next_steps = ""

    return {
        "verdict": verdict,
        "body": f"The belief chart tracks the Bayesian posterior probability that the process "
                f"mean has shifted from its baseline. After {n} observations of '{col}', "
                f"the current shift probability is {_fmt(sp)}. "
                f"{'The BOCPD algorithm has detected a regime change.' if sp >= 0.95 else ''}"
                f"{'Shift probability is elevated but not confirmed.' if 0.5 <= sp < 0.95 else ''}"
                f"{'No evidence of process shift.' if sp < 0.5 else ''}",
        "next_steps": next_steps,
        "chart_guidance": "Red line shows P(shift) at each observation. "
                         "Dashed line at 0.95 = alarm threshold. Dotted at 0.50 = watch threshold. "
                         "Red markers indicate alarm points.",
    }


@register_template("pbs", "pbs_edetector")
def edetector(stats, config):
    alarm = stats.get("alarm_detected", False)
    peak = stats.get("peak_log_E", 0)
    peak_obs = stats.get("peak_observation", 0)
    threshold = stats.get("threshold", 0)
    n_alarms = stats.get("n_alarms", 0)

    if alarm:
        verdict = f"Changepoint detected — {n_alarms} alarm(s). Peak evidence at observation {peak_obs}."
        next_steps = "Run Belief Chart for Bayesian shift probability. Investigate assignable cause at the changepoint."
    else:
        verdict = f"No changepoint detected. Peak log(E) = {_fmt(peak, 1)} vs threshold {_fmt(threshold, 1)}."
        next_steps = ""

    return {
        "verdict": verdict,
        "body": f"The e-detector is distribution-free — no normality or parametric assumptions. "
                f"It maintains two-sided CUSUM e-processes with adaptive betting fractions. "
                f"Peak evidence log(E) = {_fmt(peak, 1)} occurred at observation {peak_obs}. "
                f"Alarm threshold = log(1/α) = {_fmt(threshold, 1)}."
                f"{f' {n_alarms} threshold crossing(s) detected.' if alarm else ''}",
        "next_steps": next_steps,
        "chart_guidance": "Green line = cumulative e-value evidence. "
                         "Red dashed line = alarm threshold (1/α). "
                         "Square markers indicate alarm points where evidence exceeded threshold.",
    }


@register_template("pbs", "pbs_adaptive")
def adaptive(stats, config):
    n_ooc = stats.get("n_ooc", 0)
    cl = stats.get("final_cl", 0)
    ucl = stats.get("final_ucl", 0)
    lcl = stats.get("final_lcl", 0)
    ooc_rate = stats.get("ooc_rate", 0)

    if n_ooc > 0:
        verdict = f"{n_ooc} out-of-control points detected ({_pct(ooc_rate)} OOC rate)."
    else:
        verdict = "Process in control — no points beyond adaptive limits."

    return {
        "verdict": verdict,
        "body": f"Bayesian adaptive control limits use the posterior predictive distribution "
                f"to set limits that tighten as evidence accumulates. Unlike fixed Shewhart limits, "
                f"these reflect actual process knowledge. "
                f"Final limits: LCL = {_fmt(lcl)}, CL = {_fmt(cl)}, UCL = {_fmt(ucl)}.",
        "next_steps": f"Investigate the {n_ooc} OOC points for assignable causes." if n_ooc else "",
        "chart_guidance": "Limits visibly narrow over time as the posterior becomes more precise. "
                         "Early limits are wider (less data). "
                         "Points beyond limits at any time are OOC under the posterior at that moment.",
    }


@register_template("pbs", "pbs_cpk")
def cpk(stats, config):
    mean = stats.get("cpk_mean", 0)
    ci_lo = stats.get("cpk_ci_lower", 0)
    ci_hi = stats.get("cpk_ci_upper", 0)
    p133 = stats.get("p_above_133", 0)
    p1 = stats.get("p_above_1", 0)

    if p133 >= 0.95:
        verdict = f"Capable — Bayesian Cpk = {_fmt(mean)}, P(Cpk ≥ 1.33) = {_pct(p133)}."
        next_steps = ""
    elif p1 >= 0.95:
        verdict = f"Marginally capable — Cpk = {_fmt(mean)}, meets 1.0 but not 1.33 target."
        next_steps = "Reduce variation to move Cpk above 1.33. Consider DOE to identify key factors."
    else:
        verdict = f"Not capable — Bayesian Cpk = {_fmt(mean)}, P(Cpk ≥ 1.0) = {_pct(p1)}."
        next_steps = "Process improvement needed. Investigate major sources of variation."

    return {
        "verdict": verdict,
        "body": f"Bayesian Cpk gives a full posterior distribution, not just a point estimate. "
                f"95% credible interval: [{_fmt(ci_lo)}, {_fmt(ci_hi)}]. "
                f"P(Cpk ≥ 1.33) = {_pct(p133)}. P(Cpk ≥ 1.0) = {_pct(p1)}. "
                f"{'With more data, the credible interval will narrow.' if ci_hi - ci_lo > 0.5 else ''}",
        "next_steps": next_steps,
        "chart_guidance": "Histogram shows the posterior Cpk distribution from ancestral sampling. "
                         "Green dashed line = 1.33 target. "
                         "The annotation shows probability of meeting target.",
    }


@register_template("pbs", "pbs_cpk_traj")
def cpk_traj(stats, config):
    final = stats.get("final_cpk", 0)
    ci_init = stats.get("ci_width_initial", 0)
    ci_final = stats.get("ci_width_final", 0)

    narrowing = (1 - ci_final / ci_init) * 100 if ci_init > 0 else 0

    return {
        "verdict": f"Cpk trajectory: {_fmt(final)} (CI narrowed {narrowing:.0f}%).",
        "body": f"Cpk trajectory shows how capability evolves as data accumulates. "
                f"Initial CI width = {_fmt(ci_init)}, final = {_fmt(ci_final)} — "
                f"a {narrowing:.0f}% reduction in uncertainty. "
                f"{'Posterior has stabilized.' if ci_final < 0.2 else 'More data would further narrow the estimate.'}",
        "next_steps": "Continue monitoring for sustained capability." if final >= 1.33 else "Improve process to raise Cpk.",
        "chart_guidance": "Green line = Cpk mean over time. Dotted lines = 95% CI bounds. "
                         "Yellow dashed = 1.33 target. CI narrows as evidence accumulates.",
    }


@register_template("pbs", "pbs_predictive")
def predictive(stats, config):
    exceeds = stats.get("prediction_exceeds_spec", False)

    return {
        "verdict": f"Prediction bounds {'EXCEED spec limits' if exceeds else 'within spec limits'}.",
        "body": "Posterior predictive intervals project where future observations may fall, "
                "accounting for both process variation and parameter uncertainty. "
                f"{'Warning: prediction bounds cross specification limits — risk of nonconformance.' if exceeds else 'Prediction bounds stay within specs.'}",
        "next_steps": "Address predicted spec exceedance — reduce variation or shift the mean." if exceeds else "",
        "chart_guidance": "Green line = historical data. Yellow dashed = predicted mean. "
                         "Red dotted = 90% prediction bounds. Red dashed = spec limits.",
    }


@register_template("pbs", "pbs_evidence")
def evidence(stats, config):
    peak_e = stats.get("peak_e_value") or stats.get("cumulative_evidence", 1)
    threshold = stats.get("threshold", 20)
    above = stats.get("above_threshold", False)
    n = stats.get("n_observations") or stats.get("n", 0)

    # Derive level from value if not explicit
    level = stats.get("evidence_level")
    if level is None:
        if above or peak_e >= threshold:
            level = "strong"
        elif peak_e >= 3:
            level = "moderate"
        else:
            level = "weak"

    verdict = f"Evidence level: {level} (E = {_fmt(peak_e, 1)} vs threshold {_fmt(threshold, 0)})."

    body = (f"Evidence accumulation tracks cumulative e-values against the null hypothesis "
            f"of no process shift. Cumulative E = {_fmt(peak_e, 1)} after {n} observations. "
            f"{'Strong evidence of shift (E ≥ threshold).' if level == 'strong' else ''}"
            f"{'Moderate evidence (3 ≤ E < threshold) — trending toward detection.' if level == 'moderate' else ''}"
            f"{'Weak evidence (E < 3) — no meaningful shift detected.' if level == 'weak' else ''}")

    if level == "strong":
        next_steps = "Evidence threshold crossed — shift is confirmed. Investigate the assignable cause and initiate corrective action."
    elif level == "moderate":
        next_steps = "Evidence is accumulating but not yet conclusive. Continue monitoring — the e-value will grow if the shift is real."
    else:
        next_steps = ""

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Blue line = cumulative log(E-value). "
                         "Green dashed = strong evidence threshold (20:1). "
                         "Yellow dotted = moderate threshold (3:1).",
    }


@register_template("pbs", "pbs_health")
def health(stats, config):
    score = stats.get("overall_health", 0.5)
    spc_h = stats.get("spc_health", 0.5)
    edet_h = stats.get("edetector_health", 0.5)
    cpk_h = stats.get("cpk_health", 0.5)

    worst = min(spc_h, edet_h, cpk_h)
    worst_name = {spc_h: "SPC", edet_h: "E-Detector", cpk_h: "Capability"}[worst]

    if score >= 0.8:
        verdict = f"Process healthy — overall score {_pct(score)}."
    elif score >= 0.5:
        verdict = f"Process degraded — overall {_pct(score)}. Weakest: {worst_name} ({_pct(worst)})."
    else:
        verdict = f"Process unhealthy — overall {_pct(score)}. {worst_name} is critical ({_pct(worst)})."

    return {
        "verdict": verdict,
        "body": f"Multi-stream health fuses SPC ({_pct(spc_h)}), e-detector ({_pct(edet_h)}), "
                f"and capability ({_pct(cpk_h)}) via log-linear opinion pooling. "
                f"A single failing stream pulls the score down quickly. "
                f"Overall health = {_pct(score)}.",
        "next_steps": f"Address {worst_name} stream — it's the weakest link." if score < 0.8 else "",
        "chart_guidance": "Bar chart shows per-stream health. Yellow dashed = watch threshold at 50%.",
    }


@register_template("pbs", "pbs_full")
def full(stats, config):
    sp = stats.get("belief_shift_probability", 0)
    status = stats.get("belief_status", "UNKNOWN")
    col = config.get("column", "measurement")

    if sp >= 0.95:
        verdict = f"ALARM on '{col}' — P(shift) = {_fmt(sp)}. Full PBS assessment follows."
    elif sp >= 0.5:
        verdict = f"CAUTION on '{col}' — P(shift) = {_fmt(sp)}. Review all streams below."
    else:
        verdict = f"Process stable on '{col}' — P(shift) = {_fmt(sp)}. Full PBS dashboard."

    return {
        "verdict": verdict,
        "body": f"Comprehensive PBS assessment combining belief chart, e-detector, "
                f"adaptive control limits, Bayesian capability, predictive intervals, and evidence accumulation. "
                f"Each chart reads from the same Normal-Gamma posterior updated with all {stats.get('belief_n_observations', '?')} observations.",
        "next_steps": "Focus on the chart showing the strongest signal." if sp >= 0.5 else "Continue routine monitoring.",
        "chart_guidance": "Charts are vertically composed: belief → e-detector → adaptive limits → "
                         "capability → Cpk trajectory → predictive → evidence. All share the same x-axis (observation index).",
    }
