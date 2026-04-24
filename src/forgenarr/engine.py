"""Narrative engine — routes (type, id) to template, renders from statistics.

Templates are callables: f(statistics, config) → NarrativeDict.
Register with register_template(). Built-in templates loaded from templates/.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)

NarrativeDict = dict[str, str]  # {verdict, body, next_steps, chart_guidance}

# (analysis_type, analysis_id) → template callable
_REGISTRY: dict[tuple[str, str], Callable] = {}

# analysis_type → default template (when no specific id match)
_TYPE_DEFAULTS: dict[str, Callable] = {}


def register_template(
    analysis_type: str,
    analysis_id: str | None = None,
    template: Callable[[dict, dict], NarrativeDict] | None = None,
):
    """Register a narrative template.

    Args:
        analysis_type: e.g. "pbs", "stats", "spc"
        analysis_id: specific analysis or None for type-level default
        template: f(statistics, config) → NarrativeDict
    """
    if template is None:
        # Decorator usage
        def decorator(fn):
            if analysis_id:
                _REGISTRY[(analysis_type, analysis_id)] = fn
            else:
                _TYPE_DEFAULTS[analysis_type] = fn
            return fn
        return decorator

    if analysis_id:
        _REGISTRY[(analysis_type, analysis_id)] = template
    else:
        _TYPE_DEFAULTS[analysis_type] = template


def narrate(
    analysis_type: str,
    analysis_id: str,
    statistics: dict[str, Any],
    config: dict[str, Any] | None = None,
    summary: str = "",
) -> NarrativeDict:
    """Generate narrative from statistics.

    Looks up template by (type, id), falls back to type default,
    falls back to generic template.

    Args:
        analysis_type: e.g. "pbs", "stats"
        analysis_id: e.g. "pbs_belief", "ttest"
        statistics: result statistics dict from the analysis handler
        config: user config (column names, spec limits, etc.)
        summary: optional summary string for fallback

    Returns:
        {verdict, body, next_steps, chart_guidance}
    """
    config = config or {}

    # Specific template
    tmpl = _REGISTRY.get((analysis_type, analysis_id))
    if tmpl:
        try:
            return _validate(tmpl(statistics, config))
        except Exception:
            logger.exception("Narrative template failed: %s/%s", analysis_type, analysis_id)

    # Type default
    tmpl = _TYPE_DEFAULTS.get(analysis_type)
    if tmpl:
        try:
            return _validate(tmpl(statistics, config))
        except Exception:
            logger.exception("Type default narrative failed: %s", analysis_type)

    # Generic fallback
    return _generic(statistics, config, summary)


def _validate(narr: NarrativeDict) -> NarrativeDict:
    """Ensure all four keys exist."""
    return {
        "verdict": narr.get("verdict", ""),
        "body": narr.get("body", ""),
        "next_steps": narr.get("next_steps", ""),
        "chart_guidance": narr.get("chart_guidance", ""),
    }


def _generic(statistics: dict, config: dict, summary: str) -> NarrativeDict:
    """Fallback narrative when no template matches."""
    verdict = summary.split(".")[0] + "." if summary and "." in summary else summary or "Analysis complete."

    # Try to extract p-value for a generic verdict
    p = statistics.get("p_value") or statistics.get("p")
    if p is not None:
        try:
            p = float(p)
            verdict = f"Result is {'statistically significant' if p < 0.05 else 'not statistically significant'} (p = {p:.4f})."
        except (ValueError, TypeError):
            pass

    return {
        "verdict": verdict,
        "body": summary,
        "next_steps": "",
        "chart_guidance": "",
    }


# ── Load built-in templates on import ────────────────────────────────────
def _load_builtins():
    """Import all template modules to trigger registration."""
    from . import templates  # noqa: F401


_load_builtins()
