from fastapi import APIRouter, HTTPException
from database import get_bot_stats, get_pnl_history

router = APIRouter(prefix="/api/bots", tags=["bots"])


@router.get("/stats")
async def get_all_bot_stats():
    return await get_bot_stats()


@router.get("/{bot_id}/pnl")
async def get_bot_pnl_history(bot_id: str, limit: int = 100):
    history = await get_pnl_history(bot_id, limit)
    return {"bot_id": bot_id, "history": list(reversed(history))}


@router.get("/pnl/all")
async def get_all_pnl_history(limit: int = 100):
    history = await get_pnl_history(limit=limit)
    return {"history": list(reversed(history))}
