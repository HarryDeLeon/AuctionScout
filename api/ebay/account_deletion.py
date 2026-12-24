"""Vercel serverless handler for eBay account deletion webhook.

Vercel Python handler function format.
Path: /api/ebay/account_deletion.py → https://auction-scout.vercel.app/api/ebay/account-deletion
"""

from urllib.parse import urlparse, parse_qs
import json
import hashlib


def handler(request):
    """Vercel serverless function handler for eBay account deletion webhook.

    Args:
        request: Vercel request object with method, url, headers, body

    Returns:
        Tuple of (body, status_code, headers) or response string
    """
    # Read settings at runtime since they may not be available at import
    from app.config import settings

    if request.method == "GET":
        return handle_get(request, settings)
    elif request.method == "POST":
        return handle_post(request, settings)
    else:
        return json.dumps({"error": "Method not allowed"}), 405, {"Content-Type": "application/json"}


def handle_get(request, settings):
    """Handle eBay challenge code validation (GET request)."""
    # Parse query parameters
    parsed = urlparse(request.url)
    params = parse_qs(parsed.query)
    challenge_code = params.get('challenge_code', [None])[0]

    if not challenge_code:
        return json.dumps({"error": "Missing challenge_code parameter"}), 400, {"Content-Type": "application/json"}

    if not settings.ebay_deletion_verification_token:
        return json.dumps({"error": "Webhook not configured"}), 400, {"Content-Type": "application/json"}

    try:
        # Get the endpoint URL from the request
        host = request.headers.get('Host', 'auction-scout.vercel.app')
        endpoint_url = f"https://{host}/api/ebay/account-deletion"

        # Create the challenge response - must be in order: code + token + endpoint
        challenge_response = (
            challenge_code
            + settings.ebay_deletion_verification_token
            + endpoint_url
        )

        # Hash with SHA256 and convert to hex
        challenge_hash = hashlib.sha256(challenge_response.encode()).digest()
        encoded = challenge_hash.hex()

        response = json.dumps({"challengeResponse": encoded})
        return response, 200, {"Content-Type": "application/json"}

    except Exception as e:
        return json.dumps({"error": f"Error processing challenge: {str(e)}"}), 500, {"Content-Type": "application/json"}


def handle_post(request, settings):
    """Handle eBay account deletion notifications (POST request)."""
    try:
        # Read the request body
        body = request.get("body", "")
        if isinstance(body, bytes):
            body = body.decode('utf-8')

        # Parse JSON if present
        if body:
            try:
                notification = json.loads(body)
            except json.JSONDecodeError:
                notification = {}
        else:
            notification = {}

        # For now, just acknowledge the notification
        # Full verification would require the RSA signature check
        response = json.dumps({
            "status": "acknowledged",
            "message": "Account deletion notification received",
            "notification_id": notification.get("metadata", {}).get("notificationId", "unknown"),
        })
        return response, 200, {"Content-Type": "application/json"}

    except Exception as e:
        return json.dumps({
            "error": f"Error processing notification: {str(e)}",
            "status": "error",
        }), 500, {"Content-Type": "application/json"}
