from __future__ import annotations

import asyncio
import logging
from functools import wraps
from typing import Any, Callable, TypeVar

from app.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T")

TRANSIENT_STATUS_CODES = {429, 503, 408, 502, 504}
PERMANENT_STATUS_CODES = {400, 401, 403, 404}


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, ValueError):
        return False

    if hasattr(exc, "response"):
        status = getattr(exc.response, "status_code", None)
        if status in PERMANENT_STATUS_CODES:
            return False
        if status in TRANSIENT_STATUS_CODES:
            return True

    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return True

    if isinstance(exc, ConnectionError):
        return True

    return False


def retry_with_backoff(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        max_attempts = settings.retry_max_attempts
        base_delay = settings.retry_base_delay_seconds
        last_exc: Exception | None = None

        for attempt in range(max_attempts):
            try:
                return await func(*args, **kwargs)
            except Exception as exc:
                last_exc = exc

                if not _is_retryable(exc):
                    logger.debug(
                        f"{func.__name__} failed with non-retryable error (attempt {attempt + 1}/{max_attempts}): {exc}"
                    )
                    raise

                if attempt < max_attempts - 1:
                    delay = base_delay * (2**attempt)
                    logger.debug(
                        f"{func.__name__} failed (attempt {attempt + 1}/{max_attempts}), "
                        f"retrying in {delay}s: {exc}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.warning(
                        f"{func.__name__} failed after {max_attempts} attempts: {exc}"
                    )

        if last_exc:
            raise last_exc
        raise RuntimeError(f"{func.__name__} failed for unknown reason")

    return wrapper
