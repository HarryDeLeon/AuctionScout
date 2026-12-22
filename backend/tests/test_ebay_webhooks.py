"""Tests for eBay webhook endpoints."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest


def test_ebay_account_deletion_challenge_no_config(client):
    """Should return 400 if webhook is not configured."""
    response = client.get("/api/ebay/account-deletion?challenge_code=test123")
    assert response.status_code == 400
    assert "not configured" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_ebay_account_deletion_challenge_valid(monkeypatch):
    """Should return valid challenge response when configured."""
    from app.config import settings
    from app.api.ebay_webhooks import ebay_account_deletion_challenge

    monkeypatch.setattr(settings, "ebay_deletion_verification_token", "test-token-123")

    result = await ebay_account_deletion_challenge(challenge_code="test-code-456")

    # Should return a challenge response
    assert "challengeResponse" in result
    assert isinstance(result["challengeResponse"], str)
    # Challenge response should be base64-encoded
    assert len(result["challengeResponse"]) > 0


@pytest.mark.asyncio
async def test_ebay_account_deletion_notification_missing_signature(client, monkeypatch):
    """Should return 400 if signature header is missing."""
    from app.config import settings

    monkeypatch.setattr(settings, "ebay_deletion_verification_token", "token")
    monkeypatch.setattr(settings, "ebay_app_id", "app-id")
    monkeypatch.setattr(settings, "ebay_cert_id", "cert-id")

    notification = {"type": "ACCOUNT_DELETION", "data": {}}

    response = client.post(
        "/api/ebay/account-deletion",
        content=json.dumps(notification),
    )

    assert response.status_code == 400
    assert "signature" in response.json()["detail"].lower()


def test_parse_signature_header():
    """Should parse X-EBAY-SIGNATURE header correctly."""
    from app.api.ebay_webhooks import _parse_signature_header

    header = "algorithm=SHA256withRSA;certificateId=cert123;signature=sig456"
    sig = _parse_signature_header(header)

    assert sig is not None
    assert sig.algorithm == "SHA256WITHRSA"
    assert sig.certificate_id == "cert123"
    assert sig.signature == "sig456"


def test_parse_signature_header_invalid():
    """Should return None for invalid header."""
    from app.api.ebay_webhooks import _parse_signature_header

    sig = _parse_signature_header("")
    assert sig is None

    sig = _parse_signature_header("invalid")
    assert sig is None
