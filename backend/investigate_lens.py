#!/usr/bin/env python
"""
Google Lens Investigation Tool

Helps systematically test and compare AuctionScout's image search results against
Chrome's Google Lens to identify where comparable listings are lost in the pipeline.

Usage:
    python investigate_lens.py --title "Item Title" --image-url "https://..." --query "search query"

Before running:
    1. Set DEBUG_LENS_TRACE=1 environment variable
    2. Backend should be running (python -m uvicorn app.main:app --port 8000)
    3. Have a valid image URL ready to test

Output:
    - Console: Summary of results with filter breakdown
    - File: backend/logs/lens-trace-*.json with detailed pipeline trace
    - File: investigation-results-YYYYMMDD.json with structured evidence
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import httpx

# Configuration
API_BASE = "http://127.0.0.1:8002"
LOG_DIR = Path("backend/logs")


@dataclass
class InvestigationInput:
    """Test lot parameters."""

    title: str
    image_url: str
    query: str | None = None


async def run_app_image_search(input_data: InvestigationInput) -> dict:
    """Trigger image search in AuctionScout and collect results."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        payload = {
            "title": input_data.title,
            "description": "",
            "query": input_data.query or input_data.title,
            "use_image": True,
            "image_url": input_data.image_url,
        }

        try:
            response = await client.post(f"{API_BASE}/api/debug/run-pipeline", json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            return {"error": str(e), "status": getattr(e.response, "status_code", None)}


def find_latest_trace() -> Path | None:
    """Find the most recent lens-trace file."""
    if not LOG_DIR.exists():
        return None
    traces = sorted(LOG_DIR.glob("lens-trace-*.json"), reverse=True)
    return traces[0] if traces else None


def analyze_trace(trace_path: Path) -> dict:
    """Analyze a lens trace file and extract key metrics."""
    with open(trace_path) as f:
        trace = json.load(f)

    events = trace.get("events", [])
    summary = {
        "provider_returned": 0,
        "extracted": 0,
        "scored": 0,
        "final_shown": 0,
        "stages": {},
    }

    for event in events:
        stage = event.get("stage", "")
        if stage == "provider_response":
            summary["provider_returned"] = event.get("count", 0)
        elif stage == "extraction_stage":
            summary["extracted"] += 1
        elif stage == "scoring_stage":
            summary["scored"] += 1
        elif stage == "final_selection":
            summary["final_shown"] = event.get("count", 0)

        summary["stages"][stage] = summary["stages"].get(stage, 0) + 1

    return summary


async def main():
    """Run an investigation cycle."""
    import argparse
    import os

    parser = argparse.ArgumentParser(description="Investigate Google Lens results")
    parser.add_argument("--title", required=True, help="Lot title")
    parser.add_argument("--image-url", required=True, help="Image URL to test")
    parser.add_argument("--query", help="Search query (defaults to title)")
    args = parser.parse_args()

    input_data = InvestigationInput(
        title=args.title,
        image_url=args.image_url,
        query=args.query,
    )

    # Check environment
    debug_enabled = os.getenv("DEBUG_LENS_TRACE", "").lower() in {"1", "true"}
    if debug_enabled:
        print("✓ DEBUG_LENS_TRACE is enabled")
    else:
        print("⚠️  DEBUG_LENS_TRACE not enabled. Tracing will be limited.")
        print('   Set: export DEBUG_LENS_TRACE=1')

    print(f"\n📸 Testing: {input_data.title}")
    print(f"🔗 Image URL: {input_data.image_url}")
    print(f"🔍 Query: {input_data.query or input_data.title}")

    print("\n⏳ Running image search through AuctionScout...")
    result = await run_app_image_search(input_data)

    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return

    # Extract summary
    comparables_count = result.get("comparables_count", 0)
    print(f"\n✅ Results: {comparables_count} comparables found")
    if result.get("warnings"):
        print(f"⚠️  Warnings: {result['warnings']}")

    # Look for trace summary in result
    trace_summary = result.get("trace_summary")
    if trace_summary:
        print("\n📈 Pipeline breakdown:")
        print(f"  Provider returned:  {trace_summary.get('provider_returned', 0)} results")
        print(f"  Extracted:          {trace_summary.get('extracted_prices', 0)} with prices")
        print(f"  Scored:             {trace_summary.get('scored_results', 0)} results")
        print(f"  Final shown:        {trace_summary.get('final_shown', 0)} results")

        if trace_summary.get("first_drop"):
            print(f"⚠️  First drop: {trace_summary['first_drop']}")

        # Look for trace file for detailed analysis
        trace_path = find_latest_trace()
        if trace_path:
            print(f"📊 Detailed trace: {trace_path}")
    else:
        print("💡 Tip: Set DEBUG_LENS_TRACE=1 to enable detailed pipeline tracing")

    # Save structured result
    output_file = Path(f"investigation-results-{datetime.now():%Y%m%d-%H%M%S}.json")
    output_data = {
        "timestamp": datetime.now().isoformat(),
        "input": asdict(input_data),
        "app_result": result,
        "comparables_count": comparables_count,
        "trace_summary": trace_summary,
    }

    with open(output_file, "w") as f:
        json.dump(output_data, f, indent=2)

    print(f"\n💾 Results saved to {output_file}")


if __name__ == "__main__":
    asyncio.run(main())
