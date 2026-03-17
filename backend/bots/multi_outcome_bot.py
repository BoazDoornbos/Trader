"""
Bot 2: Multi-Outcome Arbitrage Bot
Strategy: In markets with 3+ outcomes, if sum of ALL best asks < 1.00,
buy one of each outcome. Exactly one will pay $1.00.
"""
from datetime import datetime
from bots.base_bot import BaseBot, BotStatus
from database import record_opportunity, record_trade, update_bot_stats
from config import settings


class MultiOutcomeArbitrageBot(BaseBot):
    def __init__(self, broadcast_fn=None):
        super().__init__(
            bot_id="multi_outcome_bot",
            name="Multi-Outcome Arb",
            strategy="Multi-Outcome Portfolio Arbitrage",
            description="Buys all outcomes in multi-option markets when total < $1.00",
            scan_interval=settings.multi_outcome_scan_interval,
            broadcast_fn=broadcast_fn,
        )

    async def scan(self):
        markets = await self.client.get_multi_outcome_markets(limit=10)

        for market in markets:
            market_id = market["id"]
            outcomes = market.get("outcomes", [])
            if len(outcomes) < 3:
                continue

            prices = await self.client.get_token_prices(market_id)
            if not prices or len(prices) < 3:
                continue

            # Sum of best asks across all outcomes
            asks = {outcome: prices[outcome]["best_ask"] for outcome in outcomes if outcome in prices}
            if len(asks) < len(outcomes):
                continue

            total_ask = round(sum(asks.values()), 4)
            fees = settings.fee_rate * len(asks)
            net_profit_pct = round(1.0 - total_ask - fees, 4)

            if net_profit_pct > settings.min_profit_threshold:
                position_size = settings.max_position_size / len(asks)
                profit_usdc = round(settings.max_position_size * net_profit_pct, 4)

                opp = {
                    "market_id": market_id,
                    "market_question": market.get("question", market_id),
                    "outcomes": list(asks.keys()),
                    "outcome_prices": asks,
                    "sum_price": total_ask,
                    "profit_pct": net_profit_pct,
                    "profit_usdc": profit_usdc,
                    "num_outcomes": len(asks),
                    "status": "detected",
                    "detected_at": datetime.utcnow().isoformat(),
                }

                self.status = BotStatus.OPPORTUNITY_FOUND
                self.current_opportunity = opp
                self.total_opportunities += 1

                opp_id = await record_opportunity(self.bot_id, self.strategy, {
                    **opp,
                    "yes_price": total_ask,  # store total as yes_price
                })
                await self._emit_opportunity(opp)
                await self._emit_status()

                if settings.live_trading or self.client.is_demo:
                    await self._execute_arbitrage(opp, opp_id, asks, position_size)
                return

        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()

    async def _execute_arbitrage(self, opp: dict, opp_id: int, asks: dict, size_per_outcome: float):
        self.status = BotStatus.EXECUTING
        await self._emit_status()

        total_fees = size_per_outcome * settings.fee_rate * len(asks)
        orders = []
        all_filled = True

        for outcome, price in asks.items():
            result = await self.client.post_order({
                "market_id": opp["market_id"],
                "side": "BUY",
                "outcome": outcome,
                "price": price,
                "size": size_per_outcome,
            })
            orders.append(result)
            if not result.get("success"):
                all_filled = False

        pnl = opp["profit_usdc"]
        won = pnl > 0

        trade_data = {
            "opportunity_id": opp_id,
            "market_id": opp["market_id"],
            "market_question": opp["market_question"],
            "side": f"BUY_ALL_{len(asks)}_OUTCOMES",
            "price": opp["sum_price"],
            "size": size_per_outcome * len(asks),
            "fee": total_fees,
            "pnl": pnl,
            "status": "filled" if all_filled else "partial",
        }
        await record_trade(self.bot_id, trade_data)

        self.total_trades += 1
        if won:
            self.winning_trades += 1
        self._record_pnl(pnl)
        await update_bot_stats(self.bot_id, pnl, won)
        await self._emit_trade({**trade_data, "bot_id": self.bot_id})

        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()
