from fastapi import APIRouter
from app.api import endpoints

router = APIRouter()

# Include all endpoint routes
router.include_router(endpoints.router, prefix="/auctions", tags=["auctions"])