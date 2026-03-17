"""
Polymarket API client with demo mode fallback.
In demo mode: returns realistic simulated market data.
In live mode: connects to the actual Polymarket CLOB API.
"""
import random
import asyncio
import httpx
from typing import Optional
from config import settings

CLOB_BASE = "https://clob.polymarket.com"
GAMMA_BASE = "https://gamma-api.polymarket.com"

DEMO_MARKETS = [
    {"id": "demo_1", "question": "Will Bitcoin exceed $100k by end of 2025?", "outcomes": ["YES", "NO"]},
    {"id": "demo_2", "question": "Will the Fed cut rates in Q1 2026?", "outcomes": ["YES", "NO"]},
    {"id": "demo_3", "question": "Will Ethereum reach $5k in 2025?", "outcomes": ["YES", "NO"]},
    {"id": "demo_4", "question": "US Recession in 2025?", "outcomes": ["YES", "NO"]},
    {"id": "demo_5", "question": "Who wins 2026 World Cup?", "outcomes": ["Brazil", "France", "Germany", "Other"]},
    {"id": "demo_6", "question": "2026 NBA Champion?", "outcomes": ["Lakers", "Celtics", "Warriors", "Other"]},
    {"id": "demo_7", "question": "Will OpenAI release GPT-5 in 2025?", "outcomes": ["YES", "NO"]},
    {"id": "demo_8", "question": "Will SpaceX reach Mars by 2030?", "outcomes": ["YES", "NO"]},
    {"id": "demo_9", "question": "Will Trump win 2028 election?", "outcomes": ["YES", "NO"]},
    {"id": "demo_10", "question": "Apple market cap > $5T in 2025?", "outcomes": ["YES", "NO"]},
]


def _simulate_orderbook(bias: float = 0.5, spread: float = 0.03) -> dict:
    """Generate a simulated orderbook around a given price."""
    mid = max(0.05, min(0.95, bias + random.uniform(-0.05, 0.05)))
    best_bid = round(mid - spread / 2, 3)
    best_ask = round(mid + spread / 2, 3)
    return {"best_bid": best_bid, "best_ask": best_ask, "mid": mid}


class PolymarketClient:
    def __init__(self):
        self.demo_mode = settings.demo_mode or not settings.polymarket_private_key
        self._http = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        await self._http.aclose()

    async def get_markets(self, limit: int = 20) -> list[dict]:
        if self.demo_mode:
            return DEMO_MARKETS[:limit]
        try:
            resp = await self._http.get(f"{GAMMA_BASE}/markets", params={"limit": limit, "active": True})
            resp.raise_for_status()
            return resp.json().get("data", [])
        except Exception:
            return DEMO_MARKETS[:limit]

    async def get_binary_markets(self, limit: int = 30) -> list[dict]:
        markets = await self.get_markets(limit)
        return [m for m in markets if len(m.get("outcomes", [])) == 2]

    async def get_multi_outcome_markets(self, limit: int = 20) -> list[dict]:
        markets = await self.get_markets(limit)
        return [m for m in markets if len(m.get("outcomes", [])) > 2]

    async def get_token_prices(self, market_id: str) -> dict[str, dict]:
        """Returns prices per outcome: {outcome_name: {best_bid, best_ask, mid}}"""
        if self.demo_mode:
            market = next((m for m in DEMO_MARKETS if m["id"] == market_id), None)
            if not market:
                return {}

            outcomes = market["outcomes"]
            if len(outcomes) == 2:
                yes_bias = random.uniform(0.3, 0.7)
                no_bias = 1.0 - yes_bias
                # Occasionally introduce arbitrage (sum < 1.0)
                if random.random() < 0.15:
                    yes_bias += random.uniform(0.01, 0.04)
                    no_bias += random.uniform(0.01, 0.04)
                return {
                    "YES": _simulate_orderbook(yes_bias, random.uniform(0.01, 0.04)),
                    "NO": _simulate_orderbook(no_bias, random.uniform(0.01, 0.04)),
                }
            else:
                # Multi-outcome: distribute probability
                n = len(outcomes)
                probs = [random.random() for _ in range(n)]
                total = sum(probs)
                probs = [p / total for p in probs]
                # Occasionally introduce arbitrage
                if random.random() < 0.12:
                    probs = [p * random.uniform(0.96, 0.99) for p in probs]
                return {
                    outcome: _simulate_orderbook(prob, random.uniform(0.01, 0.03))
                    for outcome, prob in zip(outcomes, probs)
                }
        try:
            # Live mode: get actual orderbook
            prices = {}
            resp = await self._http.get(f"{CLOB_BASE}/book", params={"token_id": market_id})
            resp.raise_for_status()
            book = resp.json()
            bids = book.get("bids", [])
            asks = book.get("asks", [])
            best_bid = float(bids[0]["price"]) if bids else 0
            best_ask = float(asks[0]["price"]) if asks else 1
            prices["token"] = {
                "best_bid": best_bid,
                "best_ask": best_ask,
                "mid": (best_bid + best_ask) / 2
            }
            return prices
        except Exception:
            return {}

    async def get_orderbook_spread(self, token_id: str) -> dict:
        if self.demo_mode:
            spread = random.uniform(0.01, 0.08)
            mid = random.uniform(0.3, 0.7)
            return {
                "token_id": token_id,
                "best_bid": round(mid - spread / 2, 3),
                "best_ask": round(mid + spread / 2, 3),
                "spread": round(spread, 4),
                "mid": round(mid, 3),
            }
        try:
            resp = await self._http.get(f"{CLOB_BASE}/spread", params={"token_id": token_id})
            resp.raise_for_status()
            return resp.json()
        except Exception:
            return {}

    async def post_order(self, order: dict) -> dict:
        if self.demo_mode:
            return {
                "success": True,
                "order_id": f"demo_{random.randint(10000, 99999)}",
                "status": "filled",
                "demo": True
            }
        # Live trading via py-clob-client
        return {"success": False, "error": "Live trading not yet configured"}

    @property
    def is_demo(self) -> bool:
        return self.demo_mode
