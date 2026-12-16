# Auction Scout Factory

The Auction Scout Factory is responsible for data processing, scraping, and automation tasks. It handles the collection and processing of auction data from various sources.

## Features

- Multi-source auction data scraping (eBay, Amazon, Facebook Marketplace, Craigslist)
- Asynchronous processing with concurrent scrapers
- Job scheduling and execution
- Data cleaning and normalization
- Logging and monitoring

## Directory Structure

```
factory/
├── main.py                 # Main factory entry point
├── config.py              # Configuration settings
├── bin/                   # Executable scripts
│   └── auction_factory.py # CLI entry point
├── jobs/                  # Job scheduling and execution
│   └── scheduler.py       # Job scheduler
├── utils/                 # Utility functions
│   └── scraper_utils.py   # Scraping utilities
├── tests/                 # Test files
└── requirements.txt       # Python dependencies
```

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Usage

### Running the factory

```bash
# Using Python directly
python main.py

# Using the CLI script
python bin/auction_factory.py
```

### Configuration

The factory uses environment variables and a config file. Default settings are in `config.py`.

## Development

To run tests:

```bash
python -m pytest tests/
```

## License

MIT License