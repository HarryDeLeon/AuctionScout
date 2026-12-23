"""Vercel serverless handler for eBay account deletion webhook.

This runs as a separate serverless function endpoint on Vercel.
Path: /api/ebay/account-deletion.py → https://auction-scout.vercel.app/api/ebay/account-deletion
"""

from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import hashlib
import sys
import os

# Add backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../backend'))

from app.config import settings


class handler(BaseHTTPRequestHandler):
    """Vercel serverless function handler for eBay account deletion webhook."""

    def do_GET(self):
        """Handle eBay challenge code validation (GET request)."""
        # Parse query parameters
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        challenge_code = params.get('challenge_code', [None])[0]

        if not challenge_code:
            self.send_error(400, "Missing challenge_code parameter")
            return

        if not settings.ebay_deletion_verification_token:
            self.send_error(400, "Webhook not configured")
            return

        try:
            # Get the endpoint URL from the request
            endpoint_url = f"https://{self.headers.get('Host')}/api/ebay/account-deletion"

            # Create the challenge response - must be in order: code + token + endpoint
            challenge_response = (
                challenge_code
                + settings.ebay_deletion_verification_token
                + endpoint_url
            )

            # Hash with SHA256 and convert to hex
            challenge_hash = hashlib.sha256(challenge_response.encode()).digest()
            encoded = challenge_hash.hex()

            # Return JSON response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = json.dumps({"challengeResponse": encoded})
            self.wfile.write(response.encode())

        except Exception as e:
            self.send_error(500, f"Error processing challenge: {str(e)}")

    def do_POST(self):
        """Handle eBay account deletion notifications (POST request)."""
        # For now, just acknowledge the notification
        # Full verification would require the RSA signature check
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()

        response = json.dumps({
            "status": "acknowledged",
            "message": "Account deletion notification received",
        })
        self.wfile.write(response.encode())
