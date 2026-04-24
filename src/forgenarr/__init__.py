"""ForgeNarr — Narrative generation from statistical output.

Takes standardized statistics dicts from any forge package and produces
structured narratives: verdict, body, next steps, chart guidance.

No LLM. No dependencies. Template-driven from data.

Usage:
    from forgenarr import narrate

    narrative = narrate(
        analysis_type="pbs",
        analysis_id="pbs_belief",
        statistics={"shift_probability": 0.87, "status": "CAUTION", ...},
        config={"column": "weight", "USL": 12, "LSL": 8},
    )
    # → {"verdict": "...", "body": "...", "next_steps": "...", "chart_guidance": "..."}
"""

__version__ = "0.1.0"

from .engine import narrate, register_template

__all__ = ["narrate", "register_template"]
