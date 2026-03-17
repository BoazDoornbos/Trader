from fastapi import APIRouter
from database import get_recent_opportunities, get_recent_trades

router = APIRouter(prefix="/api", tags=["data"])


@router.get("/opportunities")
async def get_opportunities(limit: int = 50):
    return await get_recent_opportunities(limit)


@router.get("/trades")
async def get_trades(limit: int = 50):
    return await get_recent_trades(limit)
