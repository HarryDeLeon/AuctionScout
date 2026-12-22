from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from fastapi import APIRouter, Query, HTTPException, status
from jose import JWTError, jwt
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.events import event_bus

router = APIRouter(prefix="/api/events", tags=["events"])


def _verify_token_param(token: str) -> bool:
    try:
        jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return True
    except JWTError:
        return False


@router.get("/{search_id}")
async def stream_events(search_id: int, token: str = Query(...)) -> EventSourceResponse:
    if not _verify_token_param(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    queue = event_bus.subscribe(search_id)

    async def event_generator() -> AsyncGenerator[dict, None]:
        try:
            while True:
                message = await queue.get()
                yield {"event": message.get("type", "message"), "data": str(message)}
        except asyncio.CancelledError:
            raise
        finally:
            event_bus.unsubscribe(search_id, queue)

    return EventSourceResponse(event_generator())
