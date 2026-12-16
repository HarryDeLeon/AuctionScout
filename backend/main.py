from fastapi import FastAPI
from app.api import router as api_router

app = FastAPI(
    title="Auction Scout API",
    description="API for auction data collection and analysis",
    version="0.1.0"
)

# Include routers
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "Welcome to Auction Scout API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}