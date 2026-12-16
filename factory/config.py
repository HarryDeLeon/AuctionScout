"""
Factory configuration settings
"""

import os
from typing import Optional

class FactoryConfig:
    # Database settings
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./auction_scout.db")
    
    # Auction sources
    AUCTION_SOURCES: list = [
        "ebay",
        "amazon",
        "facebook_marketplace",
        "craigslist"
    ]
    
    # Scraping settings
    MAX_CONCURRENT_SCRAPERS: int = 5
    REQUEST_TIMEOUT: int = 30
    RETRY_ATTEMPTS: int = 3
    
    # Data processing settings
    BATCH_SIZE: int = 100
    PROCESSING_THREADS: int = 4
    
    # Logging settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/factory.log")
    
    # API settings
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")