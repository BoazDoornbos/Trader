"""Base class for all arbitrage bots."""
import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, Callable, Awaitable
from services.polymarket_client import PolymarketClient
from config import settings

logger = logging.getLogger(__name__)


class BotStatus:
    IDLE = "idle"
    SCANNING = "scanning"
    OPPORTUNITY_FOUND = "opportunity_found"
    EXECUTING = "executing"
    ERROR = "error"
    STOPPED = "stopped"


class BaseBot(ABC):
    def __init__(
        self,
        bot_id: str,
        name: str,
        strategy: str,
        description: str,
        scan_interval: float,
        broadcast_fn: Optional[Callable] = None,
    ):
        self.bot_id = bot_id
        self.name = name
        self.strategy = strategy
        self.description = description
        self.scan_interval = scan_interval
        self.broadcast = broadcast_fn

        self.client = PolymarketClient()
        self.status = BotStatus.IDLE
        self.running = False
        self._task: Optional[asyncio.Task] = None

        # Runtime stats (in-memory, also persisted to DB)
        self.total_pnl: float = 0.0
        self.total_trades: int = 0
        self.winning_trades: int = 0
        self.total_opportunities: int = 0
        self.current_opportunity: Optional[dict] = None
        self.last_error: Optional[str] = None
        self.started_at: Optional[str] = None
        self.last_scan: Optional[str] = None
        self.pnl_series: list[dict] = []  # [{time, pnl}]

    async def start(self):
        self.running = True
        self.started_at = datetime.utcnow().isoformat()
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"[{self.bot_id}] started")

    async def stop(self):
        self.running = False
        self.status = BotStatus.STOPPED
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self.client.close()
        logger.info(f"[{self.bot_id}] stopped")

    async def _run_loop(self):
        await asyncio.sleep(1.0)  # stagger start
        while self.running:
            try:
                self.status = BotStatus.SCANNING
                self.last_scan = datetime.utcnow().isoformat()
                await self._emit_status()
                await self.scan()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.status = BotStatus.ERROR
                self.last_error = str(e)
                logger.error(f"[{self.bot_id}] error: {e}")
                await self._emit_status()
                await asyncio.sleep(5)
                continue
            await asyncio.sleep(self.scan_interval)

    @abstractmethod
    async def scan(self):
        """Perform one scan cycle looking for arbitrage opportunities."""
        pass

    async def _emit_status(self, extra: Optional[dict] = None):
        if not self.broadcast:
            return
        payload = {"type": "bot_update", "bot": self.get_state()}
        if extra:
            payload.update(extra)
        await self.broadcast(payload)

    async def _emit_opportunity(self, opp: dict):
        if not self.broadcast:
            return
        await self.broadcast({"type": "new_opportunity", "bot_id": self.bot_id, "opportunity": opp})

    async def _emit_trade(self, trade: dict):
        if not self.broadcast:
            return
        await self.broadcast({"type": "new_trade", "bot_id": self.bot_id, "trade": trade})

    def _record_pnl(self, delta: float):
        self.total_pnl = round(self.total_pnl + delta, 4)
        self.pnl_series.append({
            "time": datetime.utcnow().isoformat(),
            "pnl": self.total_pnl
        })
        # Keep last 200 data points
        if len(self.pnl_series) > 200:
            self.pnl_series = self.pnl_series[-200:]

    def get_state(self) -> dict:
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        return {
            "bot_id": self.bot_id,
            "name": self.name,
            "strategy": self.strategy,
            "description": self.description,
            "status": self.status,
            "total_pnl": round(self.total_pnl, 4),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "win_rate": round(win_rate, 1),
            "total_opportunities": self.total_opportunities,
            "current_opportunity": self.current_opportunity,
            "last_error": self.last_error,
            "started_at": self.started_at,
            "last_scan": self.last_scan,
            "pnl_series": self.pnl_series[-50:],  # last 50 points
            "is_demo": self.client.is_demo,
        }
