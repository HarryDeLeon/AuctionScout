"""
Utility functions for auction scraping and data processing
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional
from urllib.parse import urljoin, urlparse
import httpx

logger = logging.getLogger(__name__)

class ScraperUtils:
    """Utility class for scraping operations"""
    
    @staticmethod
    async def fetch_page(url: str, session: httpx.AsyncClient, 
                        headers: Optional[Dict[str, str]] = None,
                        timeout: int = 30) -> Optional[str]:
        """
        Fetch a web page with error handling and retries
        
        Args:
            url: URL to fetch
            session: HTTP client session
            headers: Request headers
            timeout: Request timeout in seconds
            
        Returns:
            Page content or None if failed
        """
        max_retries = 3
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                logger.debug(f"Fetching {url} (attempt {attempt + 1})")
                
                response = await session.get(url, headers=headers, timeout=timeout)
                response.raise_for_status()
                
                logger.debug(f"Successfully fetched {url}")
                return response.text
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
                
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"All attempts failed for {url}: {str(e)}")
                    return None
    
    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean and normalize text data
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace and normalize
        cleaned = " ".join(text.split())
        return cleaned.strip()
    
    @staticmethod
    def extract_domain(url: str) -> str:
        """
        Extract domain from URL
        
        Args:
            url: URL to extract domain from
            
        Returns:
            Domain name
        """
        try:
            parsed_url = urlparse(url)
            return parsed_url.netloc
        except Exception:
            return ""
    
    @staticmethod
    def format_price(price_str: str) -> float:
        """
        Convert price string to float
        
        Args:
            price_str: Price as string
            
        Returns:
            Price as float
        """
        if not price_str:
            return 0.0
            
        # Remove currency symbols and commas
        cleaned = "".join(c for c in price_str if c.isdigit() or c == '.')
        
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0

# Global session for reuse
async def get_http_client() -> httpx.AsyncClient:
    """Get a reusable HTTP client"""
    return httpx.AsyncClient(
        follow_redirects=True,
        timeout=30,
        headers={
            "User-Agent": "AuctionScout/1.0 (+https://auctionscout.example.com)"
        }
    )