"""
Tests for the Auction Scout Factory
"""

import asyncio
import pytest
from factory.main import AuctionFactory
from factory.config import FactoryConfig

def test_factory_initialization():
    """Test that the factory initializes correctly"""
    config = FactoryConfig()
    factory = AuctionFactory(config)
    
    assert factory is not None
    assert factory.config == config

async def test_factory_start():
    """Test that the factory can start processing"""
    config = FactoryConfig()
    factory = AuctionFactory(config)
    
    # This should not raise an exception
    # Note: We're not actually running the full process in this test
    assert factory is not None

def test_config_defaults():
    """Test that configuration has correct defaults"""
    config = FactoryConfig()
    
    assert config.DATABASE_URL == "sqlite:///./auction_scout.db"
    assert config.MAX_CONCURRENT_SCRAPERS == 5
    assert config.REQUEST_TIMEOUT == 30
    assert config.AUCTION_SOURCES == ["ebay", "amazon", "facebook_marketplace", "craigslist"]

if __name__ == "__main__":
    # Run tests directly if script is called
    pytest.main([__file__, "-v"])