"""eBay marketplace notification webhooks.

Handles account deletion notifications from eBay.
See: https://developer.ebay.com/api-docs/commerce/notification/overview.html
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from datetime import datetime

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/ebay", tags=["ebay-webhooks"])

# eBay's public signing certificate endpoint
EBAY_CERTS_URL = "https://api.ebay.com/commerce/notification/v1/public_keys"


class WebhookSignature(BaseModel):
    """eBay webhook signature info from X-EBAY-SIGNATURE header."""

    algorithm: str
    certificate_id: str
    signature: str


def _parse_signature_header(header: str) -> WebhookSignature | None:
    """Parse X-EBAY-SIGNATURE header."""
    if not header:
        return None
    try:
        parts = {}
        for item in header.split(";"):
            if "=" in item:
                key, val = item.split("=", 1)
                parts[key.strip()] = val.strip()
        return WebhookSignature(
            algorithm=parts.get("algorithm", "").upper(),
            certificate_id=parts.get("certificateId", ""),
            signature=parts.get("signature", ""),
        )
    except Exception as e:
        logger.warning(f"Failed to parse signature header: {e}")
        return None


async def _get_ebay_public_key(cert_id: str) -> str | None:
    """Fetch eBay's public signing key for the given certificate ID."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(EBAY_CERTS_URL)
            response.raise_for_status()
            data = response.json()

            for cert in data.get("publicKeys", []):
                if cert.get("publicKeyId") == cert_id:
                    return cert.get("publicKey")

            logger.warning(f"Certificate ID {cert_id} not found in eBay public keys")
            return None
    except Exception as e:
        logger.error(f"Failed to fetch eBay public keys: {e}")
        return None


def _verify_signature(
    public_key: str,
    algorithm: str,
    request_body: bytes,
    signature: str,
) -> bool:
    """Verify the eBay webhook signature using the public key."""
    try:
        # eBay uses RSA-SHA256 for signatures
        if algorithm != "SHA256withRSA":
            logger.warning(f"Unsupported signature algorithm: {algorithm}")
            return False

        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        # Load the public key (eBay provides it in PEM format)
        public_key_obj = serialization.load_pem_public_key(
            public_key.encode(),
            backend=default_backend(),
        )

        # Decode the signature from base64
        import base64

        signature_bytes = base64.b64decode(signature)

        # Verify the signature
        public_key_obj.verify(
            signature_bytes,
            request_body,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
        return True
    except Exception as e:
        logger.warning(f"Signature verification failed: {e}")
        return False


async def _store_notification(notification_id: str, notification: dict) -> bool:
    """Store the verified notification in Vercel Blob storage (or local fallback)."""
    try:
        # Try to use Vercel Blob storage if available
        from vercel_blob import put

        content = json.dumps(notification, indent=2, default=str)
        blob_path = f"ebay-account-deletion/{notification_id}.json"
        await put(blob_path, content, access="private")
        logger.info(f"Stored notification {notification_id} to Vercel Blob")
        return True
    except ImportError:
        logger.warning("vercel_blob not available, using local storage fallback")
        # Fallback: store in a local directory for development
        import os

        storage_dir = "ebay-account-deletion"
        os.makedirs(storage_dir, exist_ok=True)
        filepath = os.path.join(storage_dir, f"{notification_id}.json")
        with open(filepath, "w") as f:
            json.dump(notification, f, indent=2, default=str)
        logger.info(f"Stored notification {notification_id} to {filepath}")
        return True
    except Exception as e:
        logger.error(f"Failed to store notification: {e}")
        return False


@router.get("/account-deletion")
async def ebay_account_deletion_challenge(
    challenge_code: str = Query(...),
    request: Request = None,
) -> dict:
    """Handle eBay's URL validation challenge (GET request).

    eBay sends this during initial webhook registration to verify
    the endpoint is reachable and controlled by us.

    Per eBay docs, the challenge response must hash:
    challengeCode + verificationToken + endpoint (in that order)
    """
    if not settings.ebay_deletion_verification_token:
        logger.error("EBAY_DELETION_VERIFICATION_TOKEN not configured")
        raise HTTPException(status_code=400, detail="Webhook not configured")

    # Get the endpoint URL from the request
    # Format: https://auction-scout.vercel.app/api/ebay/account-deletion
    endpoint_url = str(request.url).split("?")[0] if request else "https://auction-scout.vercel.app/api/ebay/account-deletion"

    # Create the challenge response - MUST be in this order: code + token + endpoint
    challenge_response = (
        challenge_code
        + settings.ebay_deletion_verification_token
        + endpoint_url
    )

    # Hash it with SHA256
    challenge_hash = hashlib.sha256(challenge_response.encode()).digest()

    # Hex encode (not base64 - eBay returns hexadecimal)
    encoded = challenge_hash.hex()

    logger.info(f"eBay account deletion webhook URL challenge verified")
    logger.debug(f"Challenge code: {challenge_code}")
    logger.debug(f"Endpoint: {endpoint_url}")
    return {"challengeResponse": encoded}


@router.post("/account-deletion")
async def ebay_account_deletion_notification(request: Request) -> dict:
    """Handle eBay account deletion notifications (POST request).

    eBay sends a signed notification when an account is marked for deletion.
    We verify the signature and store the notification for manual review.
    """
    if not all(
        [
            settings.ebay_deletion_verification_token,
            settings.ebay_app_id,
            settings.ebay_cert_id,
        ]
    ):
        logger.error("eBay webhook credentials not configured")
        raise HTTPException(status_code=400, detail="Webhook not configured")

    # Get the request body and signature
    body = await request.body()
    signature_header = request.headers.get("X-EBAY-SIGNATURE", "")

    # Parse the signature
    sig_info = _parse_signature_header(signature_header)
    if not sig_info:
        logger.warning("Invalid or missing X-EBAY-SIGNATURE header")
        raise HTTPException(status_code=400, detail="Invalid signature header")

    # Fetch eBay's public key
    public_key = await _get_ebay_public_key(sig_info.certificate_id)
    if not public_key:
        logger.warning(f"Could not fetch public key for certificate {sig_info.certificate_id}")
        raise HTTPException(status_code=400, detail="Could not verify signature")

    # Verify the signature
    if not _verify_signature(public_key, sig_info.algorithm, body, sig_info.signature):
        logger.warning("Signature verification failed for account deletion notification")
        raise HTTPException(status_code=401, detail="Signature verification failed")

    # Parse the notification body
    try:
        notification = json.loads(body)
    except json.JSONDecodeError:
        logger.error("Could not parse notification JSON")
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    # Extract notification metadata
    notification_id = notification.get("metadata", {}).get("notificationId", "unknown")
    timestamp = notification.get("metadata", {}).get("createDate", datetime.utcnow().isoformat())

    logger.info(f"Verified eBay account deletion notification: {notification_id}")
    logger.info(f"Notification timestamp: {timestamp}")
    logger.info(f"Notification type: {notification.get('type', 'unknown')}")

    # Store the verified notification
    success = await _store_notification(notification_id, {
        "id": notification_id,
        "timestamp": timestamp,
        "received_at": datetime.utcnow().isoformat(),
        "notification": notification,
        "status": "pending_review",
    })

    if not success:
        logger.error(f"Failed to store notification {notification_id}")
        raise HTTPException(status_code=500, detail="Failed to store notification")

    return {
        "status": "acknowledged",
        "notification_id": notification_id,
        "message": "Account deletion notification received and stored for review",
    }
