"""Vercel serverless entrypoint for FastAPI."""

from app.main import app

# Export the FastAPI app for Vercel
__all__ = ["app"]
