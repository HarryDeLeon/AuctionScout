"""
Setup script for Auction Scout Factory
"""

import os
import sys
from pathlib import Path

def setup_factory():
    """Setup the factory environment"""
    
    # Create necessary directories
    directories = [
        "logs",
        "data",
        "temp"
    ]
    
    for directory in directories:
        path = Path(directory)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            print(f"Created directory: {path}")
    
    # Create a basic config file if it doesn't exist
    config_file = Path("config.ini")
    if not config_file.exists():
        with open(config_file, "w") as f:
            f.write("""[factory]
database_url = sqlite:///./auction_scout.db
log_level = INFO
""")
        print(f"Created default config: {config_file}")
    
    print("Factory setup completed successfully!")

if __name__ == "__main__":
    setup_factory()