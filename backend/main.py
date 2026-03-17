"""
Polymarket Arbitrage Bot - FastAPI Backend
Manages 4 concurrent arbitrage bots and broadcasts state via WebSocket.
"""
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from database import init_db
from services.bot_manager import BotManager
from routers import bots, data
from config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        logger.info(f"WebSocket connected. Total: {len(self.active)}")

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        logger.info(f"WebSocket disconnected. Total: {len(self.active)}")

    async def broadcast(self, message: dict):
        if not self.active:
            return
        data = json.dumps(message, default=str)
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


ws_manager = ConnectionManager()
bot_manager: BotManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot_manager
    logger.info("Initializing database...")
    await init_db()
    logger.info("Starting bot manager...")
    bot_manager = BotManager(ws_manager)
    asyncio.create_task(bot_manager.start())
    logger.info(f"Server started. Demo mode: {settings.demo_mode}")
    yield
    logger.info("Shutting down bots...")
    if bot_manager:
        await bot_manager.stop()


app = FastAPI(
    title="Polymarket Arbitrage Bot",
    description="4-bot arbitrage system for Polymarket prediction markets",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(bots.router)
app.include_router(data.router)


@app.get("/api/status")
async def get_status():
    if not bot_manager:
        return {"status": "starting"}
    state = bot_manager.get_state()
    return {
        "status": "running",
        "demo_mode": settings.demo_mode,
        "live_trading": settings.live_trading,
        "summary": state["summary"],
        "bots": [
            {
                "bot_id": s["bot_id"],
                "name": s["name"],
                "status": s["status"],
                "total_pnl": s["total_pnl"],
            }
            for s in state["bots"].values()
        ]
    }


@app.get("/api/bots/state")
async def get_bots_state():
    if not bot_manager:
        return []
    return bot_manager.get_bot_states()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        # Send full state on connect
        if bot_manager:
            state = bot_manager.get_state()
            await ws.send_text(json.dumps(state, default=str))
        while True:
            try:
                msg = await asyncio.wait_for(ws.receive_text(), timeout=30.0)
                data = json.loads(msg)
                # Handle client commands (e.g., pause/resume bot)
                if data.get("action") == "ping":
                    await ws.send_text(json.dumps({"type": "pong"}))
            except asyncio.TimeoutError:
                # Send heartbeat
                await ws.send_text(json.dumps({"type": "heartbeat"}))
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(ws)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level="info",
    )
