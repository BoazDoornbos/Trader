import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "trader.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                strategy TEXT NOT NULL,
                market_id TEXT,
                market_question TEXT,
                yes_price REAL,
                no_price REAL,
                sum_price REAL,
                profit_pct REAL NOT NULL,
                profit_usdc REAL,
                status TEXT DEFAULT 'detected',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                executed_at TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                opportunity_id INTEGER,
                market_id TEXT,
                market_question TEXT,
                side TEXT NOT NULL,
                token_id TEXT,
                price REAL NOT NULL,
                size REAL NOT NULL,
                fee REAL DEFAULT 0,
                pnl REAL DEFAULT 0,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (opportunity_id) REFERENCES opportunities(id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL UNIQUE,
                total_pnl REAL DEFAULT 0,
                total_trades INTEGER DEFAULT 0,
                winning_trades INTEGER DEFAULT 0,
                total_opportunities INTEGER DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS pnl_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                pnl REAL NOT NULL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def get_db():
    return aiosqlite.connect(DB_PATH)


async def record_opportunity(bot_id: str, strategy: str, data: dict) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO opportunities (bot_id, strategy, market_id, market_question,
                yes_price, no_price, sum_price, profit_pct, profit_usdc, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bot_id, strategy,
            data.get("market_id"), data.get("market_question"),
            data.get("yes_price"), data.get("no_price"),
            data.get("sum_price"), data.get("profit_pct"),
            data.get("profit_usdc"), data.get("status", "detected")
        ))
        await db.commit()
        return cursor.lastrowid


async def record_trade(bot_id: str, data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO trades (bot_id, opportunity_id, market_id, market_question,
                side, token_id, price, size, fee, pnl, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bot_id, data.get("opportunity_id"), data.get("market_id"),
            data.get("market_question"), data.get("side"), data.get("token_id"),
            data.get("price"), data.get("size"), data.get("fee", 0),
            data.get("pnl", 0), data.get("status", "filled")
        ))
        await db.commit()


async def update_bot_stats(bot_id: str, pnl_delta: float, won: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO bot_stats (bot_id, total_pnl, total_trades, winning_trades, total_opportunities)
            VALUES (?, ?, 1, ?, 1)
            ON CONFLICT(bot_id) DO UPDATE SET
                total_pnl = total_pnl + ?,
                total_trades = total_trades + 1,
                winning_trades = winning_trades + ?,
                total_opportunities = total_opportunities + 1,
                last_updated = CURRENT_TIMESTAMP
        """, (bot_id, pnl_delta, 1 if won else 0, pnl_delta, 1 if won else 0))
        await db.execute("""
            INSERT INTO pnl_history (bot_id, pnl)
            VALUES (?, (SELECT COALESCE(total_pnl, 0) FROM bot_stats WHERE bot_id = ?))
        """, (bot_id, bot_id))
        await db.commit()


async def get_recent_opportunities(limit: int = 50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM opportunities ORDER BY created_at DESC LIMIT ?
        """, (limit,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_recent_trades(limit: int = 50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM trades ORDER BY created_at DESC LIMIT ?
        """, (limit,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_bot_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM bot_stats")
        rows = await cursor.fetchall()
        return {r["bot_id"]: dict(r) for r in rows}


async def get_pnl_history(bot_id: str = None, limit: int = 100):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if bot_id:
            cursor = await db.execute("""
                SELECT * FROM pnl_history WHERE bot_id = ?
                ORDER BY recorded_at DESC LIMIT ?
            """, (bot_id, limit))
        else:
            cursor = await db.execute("""
                SELECT * FROM pnl_history ORDER BY recorded_at DESC LIMIT ?
            """, (limit,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
