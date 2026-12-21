from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.research.retry import retry_with_backoff


class TestRetryLogic:
    @pytest.mark.asyncio
    async def test_retry_success_first_attempt(self):
        """Verify successful call on first attempt returns immediately."""
        call_count = 0

        @retry_with_backoff
        async def success_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await success_func()
        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_success_after_transient_error(self):
        """Verify retry succeeds after transient error (429)."""
        call_count = 0

        @retry_with_backoff
        async def transient_error_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                exc = Exception("429 Too Many Requests")
                exc.response = MagicMock()
                exc.response.status_code = 429
                raise exc
            return "success"

        result = await transient_error_func()
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_skip_permanent_error_401(self):
        """Verify permanent error (401) is not retried."""
        call_count = 0

        @retry_with_backoff
        async def permanent_error_func():
            nonlocal call_count
            call_count += 1
            exc = Exception("401 Unauthorized")
            exc.response = MagicMock()
            exc.response.status_code = 401
            raise exc

        with pytest.raises(Exception):
            await permanent_error_func()
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_skip_permanent_error_403(self):
        """Verify permanent error (403) is not retried."""
        call_count = 0

        @retry_with_backoff
        async def permanent_error_func():
            nonlocal call_count
            call_count += 1
            exc = Exception("403 Forbidden")
            exc.response = MagicMock()
            exc.response.status_code = 403
            raise exc

        with pytest.raises(Exception):
            await permanent_error_func()
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_skip_value_error(self):
        """Verify ValueError is not retried."""
        call_count = 0

        @retry_with_backoff
        async def value_error_func():
            nonlocal call_count
            call_count += 1
            raise ValueError("Invalid input")

        with pytest.raises(ValueError):
            await value_error_func()
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_on_timeout(self):
        """Verify TimeoutError is retried."""
        call_count = 0

        @retry_with_backoff
        async def timeout_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise asyncio.TimeoutError("Request timeout")
            return "success"

        result = await timeout_func()
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_on_connection_error(self):
        """Verify ConnectionError is retried."""
        call_count = 0

        @retry_with_backoff
        async def connection_error_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Connection failed")
            return "success"

        result = await connection_error_func()
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_exponential_backoff(self, monkeypatch):
        """Verify exponential backoff delays increase: 1s, 2s, 4s."""
        call_count = 0
        sleep_calls = []

        async def mock_sleep(delay):
            sleep_calls.append(delay)

        @retry_with_backoff
        async def transient_error_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                exc = Exception("503 Service Unavailable")
                exc.response = MagicMock()
                exc.response.status_code = 503
                raise exc
            return "success"

        monkeypatch.setattr(asyncio, "sleep", mock_sleep)
        result = await transient_error_func()

        assert result == "success"
        assert call_count == 3
        assert len(sleep_calls) == 2
        assert sleep_calls[0] == 1.0
        assert sleep_calls[1] == 2.0

    @pytest.mark.asyncio
    async def test_retry_max_attempts_exceeded(self):
        """Verify max attempts limit is respected."""
        call_count = 0

        @retry_with_backoff
        async def always_fails():
            nonlocal call_count
            call_count += 1
            exc = Exception("503 Service Unavailable")
            exc.response = MagicMock()
            exc.response.status_code = 503
            raise exc

        with pytest.raises(Exception):
            await always_fails()
        assert call_count == 3  # Default max_attempts is 3

    @pytest.mark.asyncio
    async def test_retry_on_503_service_unavailable(self):
        """Verify 503 error is retried."""
        call_count = 0

        @retry_with_backoff
        async def service_unavailable_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                exc = Exception("503 Service Unavailable")
                exc.response = MagicMock()
                exc.response.status_code = 503
                raise exc
            return "success"

        result = await service_unavailable_func()
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_on_rate_limit_429(self):
        """Verify 429 rate limit error is retried."""
        call_count = 0

        @retry_with_backoff
        async def rate_limit_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                exc = Exception("429 Too Many Requests")
                exc.response = MagicMock()
                exc.response.status_code = 429
                raise exc
            return "success"

        result = await rate_limit_func()
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_on_connection_reset(self):
        """Verify ConnectionResetError is retried."""
        call_count = 0

        @retry_with_backoff
        async def connection_reset_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionResetError("Connection reset by peer")
            return "success"

        result = await connection_reset_func()
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_preserves_function_metadata(self):
        """Verify decorator preserves function name and docstring."""

        @retry_with_backoff
        async def documented_func():
            """Test function with docstring."""
            return "success"

        assert documented_func.__name__ == "documented_func"
        assert documented_func.__doc__ == "Test function with docstring."
