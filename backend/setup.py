from setuptools import setup, find_packages

setup(
    name="auction_scout_backend",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "fastapi==0.162.0",
        "uvicorn[standard]==0.54.0",
        "pydantic==2.14.2",
        "python-dotenv==1.2.4",
        "beautifulsoup4==4.15.0",
        "httpx==0.28.1",
        "sqlalchemy==2.1.6",
    ],
    python_requires=">=3.8",
)