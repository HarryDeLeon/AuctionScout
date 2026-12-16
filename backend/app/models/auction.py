from pydantic import BaseModel
from typing import Optional

class Auction(BaseModel):
    id: int
    title: str
    category: str
    price: float
    description: Optional[str] = None
    image_url: Optional[str] = None
    auction_date: Optional[str] = None