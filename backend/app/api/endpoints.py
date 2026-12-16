from fastapi import APIRouter, HTTPException
from typing import List
from app.models.auction import Auction

router = APIRouter()

# Sample data - in a real application this would come from a database
sample_auctions = [
    Auction(id=1, title="Vintage Camera", category="Collectibles", price=250.0),
    Auction(id=2, title="Antique Chair", category="Furniture", price=120.0),
    Auction(id=3, title="Designer Handbag", category="Fashion", price=85.0),
]

@router.get("/auctions", response_model=List[Auction])
async def get_auctions():
    return sample_auctions

@router.get("/auctions/{auction_id}", response_model=Auction)
async def get_auction(auction_id: int):
    for auction in sample_auctions:
        if auction.id == auction_id:
            return auction
    raise HTTPException(status_code=404, detail="Auction not found")