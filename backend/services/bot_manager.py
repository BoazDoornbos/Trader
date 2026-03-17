"""Manages all 4 bots: starts, stops, and broadcasts state."""
import asyncio
import json
import logging
from typing import Callable, Awaitable
from bots.yes_no_bot import YesNoArbitrageBot
from bots.multi_outcome_bot import MultiOutcomeArbitrageBot
from bots.cross_market_bot import CrossMarketArbitrageBot
from bots.market_maker_bot import MarketMakerBot
from database import get_recent_opportunities, get_recent_trades, get_bot_stats

logger = logging.getLogger(__name__)


class BotManager:
    def __init__(self, connection_manager):
        self.cm = connection_manager

        self.bots = {
            "yes_no_bot": YesNoArbitrageBot(broadcast_fn=self._broadcast),
            "multi_outcome_bot": MultiOutcomeArbitrageBot(broadcast_fn=self._broadcast),
            "cross_market_bot": CrossMarketArbitrageBot(broadcast_fn=self._broadcast),
            "market_maker_bot": MarketMakerBot(broadcast_fn=self._broadcast),
        }

    async def _broadcast(self, message: dict):
        await self.cm.broadcast(message)

    async def start(self):
        logger.info("Starting all bots...")
        # Stagger bot starts by 2 seconds each to avoid thundering herd
        for i, (bot_id, bot) in enumerate(self.bots.items()):
            await asyncio.sleep(i * 2)
            await bot.start()
        logger.info("All bots started")

    async def stop(self):
        logger.info("Stopping all bots...")
        for bot in self.bots.values():
            await bot.stop()

    def get_state(self) -> dict:
        """Returns the full dashboard state for initial WebSocket connection."""
        bots_state = {bot_id: bot.get_state() for bot_id, bot in self.bots.items()}
        total_pnl = sum(b["total_pnl"] for b in bots_state.values())
        total_trades = sum(b["total_trades"] for b in bots_state.values())
        total_opps = sum(b["total_opportunities"] for b in bots_state.values())
        active_bots = sum(1 for b in bots_state.values() if b["status"] != "stopped")

        return {
            "type": "full_state",
            "bots": bots_state,
            "summary": {
                "total_pnl": round(total_pnl, 4),
                "total_trades": total_trades,
                "total_opportunities": total_opps,
                "active_bots": active_bots,
                "is_demo": any(b["is_demo"] for b in bots_state.values()),
            }
        }

    async def get_bot(self, bot_id: str):
        return self.bots.get(bot_id)

    def get_bot_states(self) -> list[dict]:
        return [bot.get_state() for bot in self.bots.values()]
