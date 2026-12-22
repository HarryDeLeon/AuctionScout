"""Debug endpoints for investigating research pipeline and image search."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.research.debug import LensTracer, format_trace_summary
from app.research.pipeline import ResearchPipeline

router = APIRouter(prefix="/api/debug", tags=["debug"])
pipeline = ResearchPipeline()


class RunPipelineRequest(BaseModel):
    """Test parameters for the research pipeline."""

    title: str
    description: str | None = None
    query: str | None = None
    image_url: str | None = None
    use_image: bool = False


class PipelineResult(BaseModel):
    """Result from a pipeline run."""

    query: str
    comparables_count: int
    warnings: str | None
    trace_summary: dict | None = None


@router.post("/run-pipeline", response_model=PipelineResult)
async def run_pipeline_debug(
    payload: RunPipelineRequest,
    db: AsyncSession = Depends(get_db),
) -> PipelineResult:
    """
    Run the research pipeline with debugging instrumentation.

    This endpoint is intended for investigation and testing only.
    Set environment variable DEBUG_LENS_TRACE=1 to enable detailed logging.

    Returns:
        - query: The normalized research query used
        - comparables_count: Number of comparables found
        - warnings: Any warnings from the pipeline
        - trace_summary: If DEBUG_LENS_TRACE is enabled, a summary of pipeline stages
    """
    tracer: LensTracer | None = None
    if payload.use_image:
        tracer = LensTracer(payload.title)

    query, comparables, aggregate, warning = await pipeline.run(
        title=payload.title,
        description=payload.description,
        query=payload.query,
        use_image=payload.use_image,
        image_url=payload.image_url,
        db=db,
        include_sold_items=False,
    )

    trace_summary = None
    if tracer:
        trace_summary = tracer.summary()

    return PipelineResult(
        query=query,
        comparables_count=len(comparables),
        warnings=warning,
        trace_summary=trace_summary,
    )
