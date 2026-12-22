"""Debug utilities for tracing Google Lens integration and pipeline filtering."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)


class LensTracer:
    """Traces Google Lens image search through the entire pipeline."""

    def __init__(self, lot_title: str):
        self.lot_title = lot_title
        self.events: list[dict[str, Any]] = []
        self.enabled = os.getenv("DEBUG_LENS_TRACE", "").lower() in {"1", "true", "yes"}

    def trace(self, stage: str, **details) -> None:
        """Log an event at a named stage."""
        if not self.enabled:
            return
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "stage": stage,
            "lot": self.lot_title,
            **details,
        }
        self.events.append(event)
        logger.info(f"[LENS_TRACE] {stage}: {json.dumps(details)}")

    def dump(self, filepath: str = None) -> str:
        """Write events to file and return the file path."""
        if not self.enabled or not self.events:
            return ""

        filepath = filepath or f"backend/logs/lens-trace-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.json"
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(
                {
                    "lot": self.lot_title,
                    "exported_at": datetime.utcnow().isoformat(),
                    "events": self.events,
                },
                f,
                indent=2,
            )
        logger.info(f"[LENS_TRACE] Dumped to {filepath}")
        return filepath

    def summary(self) -> dict[str, Any]:
        """Return a summary of the trace."""
        if not self.events:
            return {}

        provider_stage = next(
            (e for e in self.events if e["stage"] == "provider_response"),
            None,
        )
        extraction_stage = [e for e in self.events if e["stage"] == "extraction_stage"]
        scoring_stage = [e for e in self.events if e["stage"] == "scoring_stage"]
        final_stage = next(
            (e for e in self.events if e["stage"] == "final_selection"),
            None,
        )

        return {
            "provider_returned": provider_stage.get("count", 0) if provider_stage else 0,
            "extracted_prices": len(extraction_stage),
            "scored_results": len(scoring_stage),
            "final_shown": final_stage.get("count", 0) if final_stage else 0,
            "first_drop": self._find_first_drop(),
        }

    def _find_first_drop(self) -> str | None:
        """Identify the first stage where listings were filtered out."""
        for stage_name, next_stage_name in [
            ("provider_response", "extraction_stage"),
            ("extraction_stage", "scoring_stage"),
            ("scoring_stage", "final_selection"),
        ]:
            current = next(
                (e for e in self.events if e["stage"] == stage_name),
                None,
            )
            next_stage = next(
                (e for e in self.events if e["stage"] == next_stage_name),
                None,
            )
            if current and next_stage:
                current_count = current.get("count", 0)
                next_count = next_stage.get("count", 0) if isinstance(
                    next_stage.get("count"), int
                ) else len(
                    [e for e in self.events if e["stage"] == next_stage_name]
                )
                if current_count > next_count:
                    return f"{stage_name}_to_{next_stage_name} ({current_count} → {next_count})"
        return None


def format_trace_summary(tracer: LensTracer) -> str:
    """Format a trace summary as human-readable text."""
    summary = tracer.summary()
    if not summary:
        return "[No trace data]"

    lines = [
        f"Provider: {summary['provider_returned']} results",
        f"Extracted prices: {summary['extracted_prices']}",
        f"After scoring: {summary['scored_results']}",
        f"Final shown: {summary['final_shown']}",
    ]
    if summary["first_drop"]:
        lines.append(f"⚠️  First drop: {summary['first_drop']}")

    return "\n  ".join(lines)
