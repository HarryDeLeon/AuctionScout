from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Comparable
from app.schemas import ComparableDecisionRequest, ComparableOut

router = APIRouter(prefix="/api/comparables", tags=["comparables"])


@router.post("/{comparable_id}/decision", response_model=ComparableOut)
async def set_comparable_decision(
    comparable_id: int,
    payload: ComparableDecisionRequest,
    db: AsyncSession = Depends(get_db),
) -> ComparableOut:
    comparable = await db.get(Comparable, comparable_id)
    if not comparable:
        raise HTTPException(status_code=404, detail="Comparable not found")

    comparable.user_decision = payload.decision
    comparable.user_decision_note = payload.note.strip() if payload.note else None
    comparable.user_decision_at = datetime.now(timezone.utc).isoformat()

    await db.commit()
    await db.refresh(comparable)

    return ComparableOut(
        id=comparable.id,
        source=comparable.source,
        title=comparable.title,
        price=comparable.price,
        currency=comparable.currency,
        condition=comparable.condition,
        url=comparable.url,
        image_url=comparable.image_url,
        listing_type=comparable.listing_type,
        similarity=comparable.similarity,
        price_type=comparable.price_type,
        original_price=comparable.original_price,
        original_currency=comparable.original_currency,
        normalized_price_cad=comparable.normalized_price_cad,
        fx_rate=comparable.fx_rate,
        fx_rate_source=comparable.fx_rate_source,
        fx_rate_timestamp=comparable.fx_rate_timestamp,
        match_score=comparable.match_score,
        match_decision=comparable.match_decision,
        match_reasons=list(comparable.match_reasons or []),
        conflict_reasons=list(comparable.conflict_reasons or []),
        user_decision=comparable.user_decision,
        user_decision_note=comparable.user_decision_note,
        user_decision_at=comparable.user_decision_at,
    )
