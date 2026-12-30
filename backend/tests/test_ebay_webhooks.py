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


def test_ebay_account_deletion_notification_acknowledged(client, monkeypatch):
    """Should acknowledge the notification even without a signature header.

    eBay disables a webhook that does not return 2xx, so the handler
    acknowledges first and stores the payload for review. Signature
    verification is not yet enforced (see _verify_signature).
    """
    stored: list[tuple[str, dict]] = []

    async def fake_store(notification_id: str, notification: dict) -> bool:
        stored.append((notification_id, notification))
        return True

    monkeypatch.setattr("app.api.ebay_webhooks._store_notification", fake_store)

    notification = {
        "metadata": {"notificationId": "note-123"},
        "type": "MARKETPLACE_ACCOUNT_DELETION",
        "data": {},
    }

    response = client.post(
        "/api/ebay/account-deletion",
        content=json.dumps(notification),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "acknowledged"
    assert response.json()["notification_id"] == "note-123"
    assert stored and stored[0][0] == "note-123"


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
