"""
Bot 1: YES/NO Arbitrage Bot
Strategy: Buy both YES and NO tokens when YES_ask + NO_ask < 1.00 - fees.
Guaranteed profit = 1.00 - (YES_ask + NO_ask) - fees.
"""
import asyncio
import random
from datetime import datetime
from bots.base_bot import BaseBot, BotStatus
from database import record_opportunity, record_trade, update_bot_stats
from config import settings


class YesNoArbitrageBot(BaseBot):
    def __init__(self, broadcast_fn=None):
        super().__init__(
            bot_id="yes_no_bot",
            name="YES/NO Arbitrage",
            strategy="Binary Complementary Arbitrage",
            description="Buys YES + NO when combined ask price < $1.00 minus fees",
            scan_interval=settings.yes_no_scan_interval,
            broadcast_fn=broadcast_fn,
        )

    async def scan(self):
        markets = await self.client.get_binary_markets(limit=10)

        for market in markets:
            market_id = market["id"]
            prices = await self.client.get_token_prices(market_id)

            if "YES" not in prices or "NO" not in prices:
                continue

            yes_ask = prices["YES"]["best_ask"]
            no_ask = prices["NO"]["best_ask"]
            combined = round(yes_ask + no_ask, 4)

            # Net profit after fees (2 trades: buy YES + buy NO)
            fees = settings.fee_rate * 2
            net_profit_pct = round(1.0 - combined - fees, 4)

            if net_profit_pct > settings.min_profit_threshold:
                position_size = settings.max_position_size
                profit_usdc = round(position_size * net_profit_pct, 4)

                opp = {
                    "market_id": market_id,
                    "market_question": market.get("question", market_id),
                    "yes_price": yes_ask,
                    "no_price": no_ask,
                    "sum_price": combined,
                    "profit_pct": net_profit_pct,
                    "profit_usdc": profit_usdc,
                    "status": "detected",
                    "detected_at": datetime.utcnow().isoformat(),
                }

                self.status = BotStatus.OPPORTUNITY_FOUND
                self.current_opportunity = opp
                self.total_opportunities += 1

                opp_id = await record_opportunity(self.bot_id, self.strategy, opp)
                await self._emit_opportunity(opp)
                await self._emit_status()

                # Execute if enabled
                if settings.live_trading or self.client.is_demo:
                    await self._execute_arbitrage(opp, opp_id)
                return

        # No opportunity found this cycle
        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()

    async def _execute_arbitrage(self, opp: dict, opp_id: int):
        self.status = BotStatus.EXECUTING
        await self._emit_status()

        size = settings.max_position_size
        fee = size * settings.fee_rate

        # Buy YES
        yes_order = await self.client.post_order({
            "market_id": opp["market_id"],
            "side": "BUY",
            "outcome": "YES",
            "price": opp["yes_price"],
            "size": size,
        })
        # Buy NO
        no_order = await self.client.post_order({
            "market_id": opp["market_id"],
            "side": "BUY",
            "outcome": "NO",
            "price": opp["no_price"],
            "size": size,
        })

        pnl = opp["profit_usdc"]
        won = pnl > 0

        trade_data = {
            "opportunity_id": opp_id,
            "market_id": opp["market_id"],
            "market_question": opp["market_question"],
            "side": "BUY_BOTH",
            "price": opp["sum_price"],
            "size": size,
            "fee": fee * 2,
            "pnl": pnl,
            "status": "filled" if yes_order.get("success") and no_order.get("success") else "failed",
        }
        await record_trade(self.bot_id, trade_data)

        self.total_trades += 1
        if won:
            self.winning_trades += 1
        self._record_pnl(pnl)
        await update_bot_stats(self.bot_id, pnl, won)

        trade_event = {
            **trade_data,
            "bot_id": self.bot_id,
            "yes_order_id": yes_order.get("order_id"),
            "no_order_id": no_order.get("order_id"),
        }
        await self._emit_trade(trade_event)

        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()
