#!/usr/bin/env python3
"""
CLI entry point for the Auction Scout Factory
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the factory directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from factory.main import main as factory_main

async def cli():
    """Command line interface for the factory"""
    print("Starting Auction Scout Factory...")
    
    try:
        await factory_main()
        print("Factory completed successfully")
    except KeyboardInterrupt:
        print("\nFactory interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Factory error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(cli())