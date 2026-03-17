"""
Bot 3: Cross-Market Arbitrage Bot
Strategy: Find logically dependent markets where prices are inconsistent.
Example: "X wins championship" price should be <= "X wins semifinal" price.
Also detects when the same event is priced differently in related markets.
"""
import random
from datetime import datetime
from bots.base_bot import BaseBot, BotStatus
from database import record_opportunity, record_trade, update_bot_stats
from config import settings

# Pairs of logically related markets (demo mode)
RELATED_MARKET_PAIRS = [
    {
        "market_a": {"id": "demo_1", "question": "Will Bitcoin exceed $100k by end of 2025?"},
        "market_b": {"id": "demo_7", "question": "Will OpenAI release GPT-5 in 2025?"},
        "relationship": "independent_correlated",
        "expected_correlation": 0.3,
    },
    {
        "market_a": {"id": "demo_2", "question": "Will the Fed cut rates in Q1 2026?"},
        "market_b": {"id": "demo_4", "question": "US Recession in 2025?"},
        "relationship": "negative_correlation",
        "expected_correlation": -0.4,
    },
    {
        "market_a": {"id": "demo_3", "question": "Will Ethereum reach $5k in 2025?"},
        "market_b": {"id": "demo_1", "question": "Will Bitcoin exceed $100k by end of 2025?"},
        "relationship": "positive_correlation",
        "expected_correlation": 0.7,
    },
]


class CrossMarketArbitrageBot(BaseBot):
    def __init__(self, broadcast_fn=None):
        super().__init__(
            bot_id="cross_market_bot",
            name="Cross-Market Scanner",
            strategy="Cross-Market Correlation Arbitrage",
            description="Detects pricing inconsistencies across logically related markets",
            scan_interval=settings.cross_market_scan_interval,
            broadcast_fn=broadcast_fn,
        )
        self._scan_count = 0

    async def scan(self):
        self._scan_count += 1

        if self.client.is_demo:
            await self._demo_scan()
        else:
            await self._live_scan()

    async def _demo_scan(self):
        pair = random.choice(RELATED_MARKET_PAIRS)

        prices_a = await self.client.get_token_prices(pair["market_a"]["id"])
        prices_b = await self.client.get_token_prices(pair["market_b"]["id"])

        if not prices_a or not prices_b:
            self.status = BotStatus.IDLE
            return

        yes_a = prices_a.get("YES", {}).get("best_ask", 0.5)
        yes_b = prices_b.get("YES", {}).get("best_ask", 0.5)

        # Check for mispricing based on expected relationship
        relationship = pair["relationship"]
        spread = abs(yes_a - yes_b)
        mispricing = False
        direction = None

        if relationship == "positive_correlation" and spread > 0.12:
            # Highly correlated assets trading too far apart
            mispricing = True
            direction = "BUY_A_SELL_B" if yes_a < yes_b else "BUY_B_SELL_A"
        elif relationship == "negative_correlation" and (yes_a + yes_b) < 0.85:
            # Negatively correlated assets both too cheap
            mispricing = True
            direction = "BUY_BOTH"
        elif relationship == "independent_correlated" and spread > 0.15:
            mispricing = True
            direction = "BUY_A" if yes_a < 0.4 else "BUY_B"

        if mispricing and random.random() < 0.35:  # Demo: 35% chance to flag
            profit_pct = round(spread * 0.4 - settings.fee_rate * 2, 4)
            if profit_pct > settings.min_profit_threshold:
                profit_usdc = round(settings.max_position_size * profit_pct, 4)
                opp = {
                    "market_id": f"{pair['market_a']['id']}_vs_{pair['market_b']['id']}",
                    "market_question": f"{pair['market_a']['question']} vs {pair['market_b']['question']}",
                    "market_a": pair["market_a"]["question"],
                    "market_b": pair["market_b"]["question"],
                    "price_a": yes_a,
                    "price_b": yes_b,
                    "spread": round(spread, 4),
                    "relationship": relationship,
                    "direction": direction,
                    "profit_pct": profit_pct,
                    "profit_usdc": profit_usdc,
                    "sum_price": round(yes_a + yes_b, 4),
                    "status": "detected",
                    "detected_at": datetime.utcnow().isoformat(),
                }

                self.status = BotStatus.OPPORTUNITY_FOUND
                self.current_opportunity = opp
                self.total_opportunities += 1

                opp_id = await record_opportunity(self.bot_id, self.strategy, {
                    **opp,
                    "yes_price": yes_a,
                    "no_price": yes_b,
                })
                await self._emit_opportunity(opp)
                await self._emit_status()

                if settings.live_trading or self.client.is_demo:
                    await self._execute_trade(opp, opp_id, direction, yes_a, yes_b)
                return

        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()

    async def _live_scan(self):
        # Placeholder for live cross-market scanning
        self.status = BotStatus.IDLE
        await self._emit_status()

    async def _execute_trade(self, opp: dict, opp_id: int, direction: str, price_a: float, price_b: float):
        self.status = BotStatus.EXECUTING
        await self._emit_status()

        size = settings.max_position_size / 2

        if direction == "BUY_A_SELL_B":
            r1 = await self.client.post_order({"market_id": opp["market_id"], "side": "BUY", "price": price_a, "size": size})
            r2 = await self.client.post_order({"market_id": opp["market_id"], "side": "SELL", "price": price_b, "size": size})
        elif direction == "BUY_B_SELL_A":
            r1 = await self.client.post_order({"market_id": opp["market_id"], "side": "BUY", "price": price_b, "size": size})
            r2 = await self.client.post_order({"market_id": opp["market_id"], "side": "SELL", "price": price_a, "size": size})
        else:
            r1 = await self.client.post_order({"market_id": opp["market_id"], "side": "BUY", "price": price_a, "size": size})
            r2 = {"success": True, "order_id": "demo_skip"}

        pnl = opp["profit_usdc"]
        won = pnl > 0
        fee = size * settings.fee_rate * 2

        trade_data = {
            "opportunity_id": opp_id,
            "market_id": opp["market_id"],
            "market_question": opp["market_question"],
            "side": direction,
            "price": opp.get("spread", 0),
            "size": size * 2,
            "fee": fee,
            "pnl": pnl,
            "status": "filled" if (r1.get("success") and r2.get("success")) else "failed",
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
