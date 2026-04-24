"""SPC narrative templates — control charts, capability."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


@register_template("spc")
def spc_default(statistics, config):
    """Type-level default for SPC analyses."""
    n_ooc = statistics.get("n_ooc") or statistics.get("out_of_control_count", 0)
    cpk = statistics.get("cpk") or statistics.get("Cpk")
    ppk = statistics.get("ppk") or statistics.get("Ppk")

    parts = []
    if n_ooc is not None:
        parts.append(f"{n_ooc} out-of-control point{'s' if n_ooc != 1 else ''}" if n_ooc else "Process in control")
    if cpk is not None:
        parts.append(f"Cpk = {_fmt(cpk)}")
    if ppk is not None:
        parts.append(f"Ppk = {_fmt(ppk)}")

    verdict = ". ".join(parts) + "." if parts else "SPC analysis complete."

    return {
        "verdict": verdict,
        "body": "",
        "next_steps": f"Investigate {n_ooc} OOC points." if n_ooc else "",
        "chart_guidance": "",
    }
