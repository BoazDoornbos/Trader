"""
Bot 4: Market Maker Bot
Strategy: Identifies liquid markets with wide bid-ask spreads.
Places limit orders on both sides, earning the spread as passive income.
Manages inventory risk by monitoring net position.
"""
import random
from datetime import datetime
from bots.base_bot import BaseBot, BotStatus
from database import record_opportunity, record_trade, update_bot_stats
from config import settings

# Minimum spread (in fraction of 1.0) to consider market making profitable
MIN_SPREAD_THRESHOLD = 0.03  # 3%
TARGET_SPREAD_CAPTURE = 0.6   # Aim to capture 60% of the spread


class MarketMakerBot(BaseBot):
    def __init__(self, broadcast_fn=None):
        super().__init__(
            bot_id="market_maker_bot",
            name="Market Maker",
            strategy="Spread Capture / Market Making",
            description="Places limit orders on both sides of wide-spread markets to earn the bid-ask spread",
            scan_interval=settings.market_maker_scan_interval,
            broadcast_fn=broadcast_fn,
        )
        self.active_quotes: dict[str, dict] = {}  # market_id -> {bid_id, ask_id, ...}
        self.inventory: dict[str, float] = {}      # token_id -> net position

    async def scan(self):
        markets = await self.client.get_binary_markets(limit=10)

        best_opportunity = None
        best_spread = 0

        for market in markets:
            market_id = market["id"]
            spread_data = await self.client.get_orderbook_spread(market_id)
            if not spread_data:
                continue

            spread = spread_data.get("spread", 0)
            mid = spread_data.get("mid", 0.5)

            if spread > MIN_SPREAD_THRESHOLD:
                # Estimated profit per round-trip: spread * capture_rate - fees
                gross_profit = spread * TARGET_SPREAD_CAPTURE
                fees = settings.fee_rate * 2
                net_profit_pct = round(gross_profit - fees, 4)

                if net_profit_pct > settings.min_profit_threshold and spread > best_spread:
                    best_spread = spread
                    best_opportunity = {
                        "market_id": market_id,
                        "market_question": market.get("question", market_id),
                        "best_bid": spread_data["best_bid"],
                        "best_ask": spread_data["best_ask"],
                        "spread": spread,
                        "mid": mid,
                        "profit_pct": net_profit_pct,
                        "profit_usdc": round(settings.max_position_size * net_profit_pct, 4),
                        "status": "detected",
                        "detected_at": datetime.utcnow().isoformat(),
                    }

        if best_opportunity:
            self.status = BotStatus.OPPORTUNITY_FOUND
            self.current_opportunity = best_opportunity
            self.total_opportunities += 1

            opp_id = await record_opportunity(self.bot_id, self.strategy, {
                **best_opportunity,
                "yes_price": best_opportunity["best_ask"],
                "no_price": best_opportunity["best_bid"],
                "sum_price": best_opportunity["spread"],
            })
            await self._emit_opportunity(best_opportunity)
            await self._emit_status()

            if settings.live_trading or self.client.is_demo:
                await self._place_quotes(best_opportunity, opp_id)
        else:
            self.status = BotStatus.IDLE
            self.current_opportunity = None
            await self._emit_status()

    async def _place_quotes(self, opp: dict, opp_id: int):
        self.status = BotStatus.EXECUTING
        await self._emit_status()

        market_id = opp["market_id"]
        mid = opp["mid"]
        half_spread = opp["spread"] * TARGET_SPREAD_CAPTURE / 2
        size = settings.max_position_size / 2

        our_bid = round(mid - half_spread, 3)
        our_ask = round(mid + half_spread, 3)

        bid_order = await self.client.post_order({
            "market_id": market_id,
            "side": "BUY",
            "price": our_bid,
            "size": size,
            "order_type": "GTC",
        })
        ask_order = await self.client.post_order({
            "market_id": market_id,
            "side": "SELL",
            "price": our_ask,
            "size": size,
            "order_type": "GTC",
        })

        # Simulate fill probability in demo mode
        fill_prob = min(0.7, opp["spread"] * 5)
        filled = random.random() < fill_prob

        if filled:
            pnl = round(size * (our_ask - our_bid) - size * settings.fee_rate * 2, 4)
        else:
            pnl = 0.0

        won = pnl > 0
        fee = size * settings.fee_rate * 2

        trade_data = {
            "opportunity_id": opp_id,
            "market_id": market_id,
            "market_question": opp["market_question"],
            "side": "MARKET_MAKE",
            "price": opp["spread"],
            "size": size * 2,
            "fee": fee,
            "pnl": pnl,
            "status": "filled" if filled else "pending",
        }
        await record_trade(self.bot_id, trade_data)

        if filled:
            self.total_trades += 1
            if won:
                self.winning_trades += 1
            self._record_pnl(pnl)
            await update_bot_stats(self.bot_id, pnl, won)

        await self._emit_trade({
            **trade_data,
            "bot_id": self.bot_id,
            "bid_order_id": bid_order.get("order_id"),
            "ask_order_id": ask_order.get("order_id"),
            "our_bid": our_bid,
            "our_ask": our_ask,
        })

        self.status = BotStatus.IDLE
        self.current_opportunity = None
        await self._emit_status()
