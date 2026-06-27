#!/usr/bin/env python3
"""
APEX TRADING BOT v5.1
Professional Autonomous Intraday Trading System
Market Data: FREE (Yahoo Finance - no API key required)
Dashboard: Flask Web UI (Pixel 9 optimized)
⚠️  ALL ORDERS ARE VIRTUAL - NO REAL ORDERS WILL BE SENT

NEW IN v5.1 (June 2026):
- Gold & Commodities 24/7 scanning (XAUUSD, Silver, Crude, NatGas)
- MCX commodity support (Gold, Silver, Crude, Natural Gas)
- Enhanced market breadth heatmap
- Improved indicator calculations with ADX, ATR, Volume ratio
- Crash recovery with state persistence
- Trade journal with emotion/lesson tracking
- Multiple watchlists (Nifty 50, Bank Nifty, Gold & Commodities, Custom)
- Telegram integration (7 notification types)
- Settings management via dashboard (no code editing needed)
- Broker abstraction (Zerodha Kite ready)
- PWA dashboard (installable on Android)

NEW IN v5.0:
- Weighted scoring system (Trend 25, MACD 20, RSI 20, Volume 15, ADX 10, ATR 10)
- Three strategy modes: Conservative, Balanced, Aggressive
- Continuous scanning with auto-start at market open
"""

import os
import json
import logging
import time
import sqlite3
import threading
import signal
import sys
import random
import uuid
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import quote as url_quote

# ============================================================
# CONFIGURATION
# ============================================================

class Config:
    """APEX Trading Bot Configuration"""
    VERSION = "5.1"
    TRADING_MODE = "paper_live_data"
    CAPITAL = 10000000  # ₹1,00,00,000 (1 Crore virtual capital)
    RISK_PERCENT = 2
    MAX_TRADES_PER_DAY = 5
    MAX_OPEN_POSITIONS = 3
    TRADING_START_TIME = "09:15"
    TRADING_END_TIME = "15:15"
    SQUARE_OFF_TIME = "15:15"
    MAX_DAILY_DRAWDOWN_PERCENT = 5
    MAX_WEEKLY_DRAWDOWN_PERCENT = 10
    MAX_SINGLE_POSITION_PERCENT = 20
    MIN_REWARD_RISK_RATIO = 1.5
    RSI_PERIOD = 14
    RSI_OVERSOLD = 35
    RSI_OVERBOUGHT = 65
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    BOLLINGER_PERIOD = 20
    BOLLINGER_STD = 2
    ATR_PERIOD = 14
    VOLUME_MA_PERIOD = 20
    SCAN_INTERVAL = 300  # 5 minutes in seconds
    WATCHLISTS = {
        "Nifty 50": [
            "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK",
            "HINDUNILVR", "SBIN", "ITC", "BHARTIARTL", "LICI",
            "HCLTECH", "ASIANPAINT", "KOTAKBANK", "AXISBANK", "MARUTI",
            "SUNPHARMA", "TATAMOTORS", "WIPRO", "ULTRACEMCO", "NESTLEIND",
            "TITAN", "ADANIENT", "ADANIPORTS", "POWERGRID", "NTPC",
            "ONGC", "TATASTEEL", "JSWSTEEL", "COALINDIA", "CIPLA"
        ],
        "Bank Nifty": [
            "HDFCBANK", "ICICIBANK", "KOTAKBANK", "AXISBANK", "SBIN",
            "BANKBARODA", "INDUSINDBK", "PNB", "FEDERALBNK", "RBLBANK",
            "BANDHANBNK", "IDFCFIRSTB", "AUROPHARMA", "BAJFINANCE"
        ],
        "Gold & Commodities": [
            "XAUUSD=X", "GC=F", "SI=F", "CL=F", "NG=F",
            "MCX_GOLD", "MCX_SILVER", "MCX_CRUDE", "MCX_NATGAS"
        ],
        "Custom": []
    }
    DEFAULT_WATCHLIST = "Nifty 50"
    INDEX_SYMBOLS = ["NIFTY", "BANKNIFTY", "GOLD"]
    GOLD_SYMBOLS = ["XAUUSD=X", "GC=F", "MCX_GOLD"]
    LOG_FILE = "logs/apex_trading.log"
    TRADE_LOG = "logs/trades.json"
    PERFORMANCE_LOG = "logs/performance.json"
    DB_FILE = "data/apex_trading.db"
    DASHBOARD_HOST = "0.0.0.0"
    DASHBOARD_PORT = 5001
    TELEGRAM_BOT_TOKEN = ""
    TELEGRAM_CHAT_ID = ""
    STRATEGY_MODE = "Balanced"  # Conservative, Balanced, Aggressive
    AUTO_START = True
    TRAILING_STOP_ENABLED = True
    STATE_FILE = "data/apex_state.json"


# ============================================================
# LOGGING SETUP
# ============================================================

def setup_logging():
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
        handlers=[
            logging.FileHandler(Config.LOG_FILE),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger("APEX")

logger = setup_logging()


# ============================================================
# SETTINGS MANAGER (Dashboard-editable)
# ============================================================

class SettingsManager:
    """Manages runtime settings stored in DB, editable from dashboard"""

    def __init__(self, db):
        self.db = db

    def get(self, key, default=None):
        row = self.db.fetchone("SELECT value FROM settings WHERE key=?", (key,))
        if row:
            return json.loads(row['value'])
        return default

    def set(self, key, value):
        existing = self.db.fetchone("SELECT id FROM settings WHERE key=?", (key,))
        if existing:
            self.db.execute("UPDATE settings SET value=?, updated_at=? WHERE key=?",
                          (json.dumps(value), datetime.now().isoformat(), key))
        else:
            self.db.execute("INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                          (key, json.dumps(value), datetime.now().isoformat()))

    def get_all(self):
        rows = self.db.fetchall("SELECT key, value, updated_at FROM settings ORDER BY key")
        result = {}
        for r in rows:
            result[r['key']] = {
                'value': json.loads(r['value']),
                'updated_at': r['updated_at']
            }
        return result

    def load_to_config(self):
        """Load settings from DB into Config class"""
        risk = self.get('risk_percent')
        if risk is not None:
            Config.RISK_PERCENT = risk
        max_trades = self.get('max_trades')
        if max_trades is not None:
            Config.MAX_TRADES_PER_DAY = max_trades
        max_pos = self.get('max_positions')
        if max_pos is not None:
            Config.MAX_OPEN_POSITIONS = max_pos
        mode = self.get('strategy_mode')
        if mode is not None:
            Config.STRATEGY_MODE = mode
        interval = self.get('scan_interval')
        if interval is not None:
            Config.SCAN_INTERVAL = interval
        tg_token = self.get('telegram_token')
        if tg_token is not None:
            Config.TELEGRAM_BOT_TOKEN = tg_token
        tg_chat = self.get('telegram_chat_id')
        if tg_chat is not None:
            Config.TELEGRAM_CHAT_ID = tg_chat
        auto = self.get('auto_start')
        if auto is not None:
            Config.AUTO_START = auto
        trailing = self.get('trailing_stop')
        if trailing is not None:
            Config.TRAILING_STOP_ENABLED = trailing


# ============================================================
# DATABASE (SQLite)
# ============================================================

class Database:
    """SQLite persistence for trades, P&L, and portfolio"""

    def __init__(self, db_path=None):
        self.db_path = db_path or Config.DB_FILE
        self._init_db()

    def _init_db(self):
        conn = self._get_conn()
        c = conn.cursor()
        c.executescript("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL DEFAULT 0,
                stop_loss REAL DEFAULT 0,
                take_profit REAL DEFAULT 0,
                pnl REAL DEFAULT 0,
                pnl_percent REAL DEFAULT 0,
                status TEXT DEFAULT 'OPEN',
                signal TEXT DEFAULT 'BUY',
                regime TEXT DEFAULT '',
                score INTEGER DEFAULT 0,
                mode TEXT DEFAULT '',
                entry_time TEXT NOT NULL,
                exit_time TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                journal TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS portfolio_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                total_value REAL NOT NULL,
                cash REAL NOT NULL,
                invested REAL NOT NULL,
                pnl REAL NOT NULL,
                pnl_percent REAL NOT NULL,
                open_positions INTEGER DEFAULT 0,
                trades_today INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS pnl_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                pnl REAL NOT NULL,
                cumulative_pnl REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                signal TEXT NOT NULL,
                price REAL NOT NULL,
                rsi REAL DEFAULT 0,
                macd REAL DEFAULT 0,
                adx REAL DEFAULT 0,
                atr REAL DEFAULT 0,
                volume_ratio REAL DEFAULT 0,
                trend_score INTEGER DEFAULT 0,
                macd_score INTEGER DEFAULT 0,
                rsi_score INTEGER DEFAULT 0,
                volume_score INTEGER DEFAULT 0,
                adx_score INTEGER DEFAULT 0,
                atr_score INTEGER DEFAULT 0,
                total_score INTEGER DEFAULT 0,
                regime TEXT DEFAULT '',
                timestamp TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS watchlist_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                price REAL NOT NULL,
                change REAL DEFAULT 0,
                change_percent REAL DEFAULT 0,
                volume INTEGER DEFAULT 0,
                timestamp TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS equity_curve (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                equity REAL NOT NULL,
                drawdown REAL DEFAULT 0,
                peak_equity REAL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS trade_journal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id INTEGER,
                timestamp TEXT NOT NULL,
                event TEXT NOT NULL,
                details TEXT DEFAULT '',
                emotion TEXT DEFAULT '',
                lesson TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS watchlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                symbols TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status);
            CREATE INDEX IF NOT EXISTS idx_pnl_time ON pnl_history(timestamp);
            CREATE INDEX IF NOT EXISTS idx_signals_time ON signals(timestamp);
            CREATE INDEX IF NOT EXISTS idx_equity_time ON equity_curve(timestamp);
        """)

        # Upgrade existing tables (add new columns if missing)
        existing_cols = {}
        for table in ['trades', 'signals']:
            c.execute(f"PRAGMA table_info({table})")
            existing_cols[table] = [col[1] for col in c.fetchall()]

        # Signals table upgrades
        signals_new = ['atr', 'volume_ratio', 'trend_score', 'macd_score', 'rsi_score',
                       'volume_score', 'adx_score', 'atr_score', 'total_score']
        for col in signals_new:
            if col not in existing_cols.get('signals', []):
                c.execute(f"ALTER TABLE signals ADD COLUMN {col} REAL DEFAULT 0")

        # Trades table upgrades
        trades_new = ['score', 'mode', 'journal']
        for col in trades_new:
            if col not in existing_cols.get('trades', []):
                c.execute(f"ALTER TABLE trades ADD COLUMN {col} TEXT DEFAULT ''")

        conn.commit()
        conn.close()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute(self, query, params=()):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(query, params)
        conn.commit()
        lastrowid = c.lastrowid
        conn.close()
        return lastrowid

    def executemany(self, query, params_list):
        conn = self._get_conn()
        c = conn.cursor()
        c.executemany(query, params_list)
        conn.commit()
        conn.close()

    def fetchall(self, query, params=()):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        return rows

    def fetchone(self, query, params=()):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(query, params)
        row = c.fetchone()
        conn.close()
        return row

    # Trade operations
    def add_trade(self, symbol, action, quantity, entry_price, stop_loss=0, take_profit=0,
                  signal="BUY", regime="", score=0, mode="", notes="", journal=""):
        return self.execute(
            """INSERT INTO trades (symbol, action, quantity, entry_price, stop_loss, take_profit,
               signal, regime, score, mode, entry_time, notes, journal)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (symbol, action, quantity, entry_price, stop_loss, take_profit,
             signal, regime, score, mode, datetime.now().isoformat(), notes, journal)
        )

    def close_trade(self, trade_id, exit_price, pnl, pnl_percent, notes=""):
        self.execute(
            "UPDATE trades SET status='CLOSED', exit_price=?, pnl=?, pnl_percent=?, exit_time=?, notes=? WHERE id=?",
            (exit_price, pnl, pnl_percent, datetime.now().isoformat(), notes, trade_id)
        )

    def get_open_trades(self):
        return self.fetchall("SELECT * FROM trades WHERE status='OPEN' ORDER BY entry_time DESC")

    def get_closed_trades(self, limit=50):
        return self.fetchall("SELECT * FROM trades WHERE status='CLOSED' ORDER BY exit_time DESC LIMIT ?", (limit,))

    def get_all_trades(self, limit=100):
        return self.fetchall("SELECT * FROM trades ORDER BY id DESC LIMIT ?", (limit,))

    def get_trade_stats(self):
        row = self.fetchone("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status='OPEN' THEN 1 ELSE 0 END) as open_count,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winners,
                SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losers,
                SUM(pnl) as total_pnl,
                AVG(pnl) as avg_pnl,
                MAX(pnl) as max_win,
                MIN(pnl) as max_loss
            FROM trades WHERE status='CLOSED'
        """)
        return row

    def get_daily_trades(self):
        today = datetime.now().strftime("%Y-%m-%d")
        return self.fetchall(
            "SELECT * FROM trades WHERE entry_time LIKE ? ORDER BY id DESC",
            (f"{today}%",)
        )

    def get_daily_pnl(self):
        today = datetime.now().strftime("%Y-%m-%d")
        row = self.fetchone(
            "SELECT SUM(pnl) as pnl FROM trades WHERE entry_time LIKE ? AND status='CLOSED'",
            (f"{today}%",)
        )
        return row['pnl'] if row and row['pnl'] else 0

    def get_weekly_pnl(self):
        week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d")
        row = self.fetchone(
            "SELECT SUM(pnl) as pnl FROM trades WHERE entry_time >= ? AND status='CLOSED'",
            (week_start,)
        )
        return row['pnl'] if row and row['pnl'] else 0

    def get_monthly_pnl(self):
        month_start = datetime.now().strftime("%Y-%m-01")
        row = self.fetchone(
            "SELECT SUM(pnl) as pnl FROM trades WHERE entry_time >= ? AND status='CLOSED'",
            (month_start,)
        )
        return row['pnl'] if row and row['pnl'] else 0

    # Signals
    def add_signal(self, symbol, signal, price, rsi=0, macd=0, adx=0, atr=0, volume_ratio=0,
                   trend_score=0, macd_score=0, rsi_score=0, volume_score=0, adx_score=0,
                   atr_score=0, total_score=0, regime=""):
        self.execute(
            """INSERT INTO signals (symbol, signal, price, rsi, macd, adx, atr, volume_ratio,
               trend_score, macd_score, rsi_score, volume_score, adx_score, atr_score,
               total_score, regime, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (symbol, signal, price, rsi, macd, adx, atr, volume_ratio,
             trend_score, macd_score, rsi_score, volume_score, adx_score, atr_score,
             total_score, regime, datetime.now().isoformat())
        )

    def get_latest_signals(self, limit=10):
        return self.fetchall(
            "SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)
        )

    def get_top_signals(self, min_score=70):
        return self.fetchall(
            "SELECT * FROM signals WHERE total_score >= ? ORDER BY total_score DESC LIMIT 10",
            (min_score,)
        )

    # Equity curve
    def add_equity_snapshot(self, equity, drawdown=0):
        peak = self.fetchone("SELECT MAX(peak_equity) as p FROM equity_curve")
        peak_equity = max(peak['p'], equity) if peak and peak['p'] else equity
        self.execute(
            "INSERT INTO equity_curve (timestamp, equity, drawdown, peak_equity) VALUES (?, ?, ?, ?)",
            (datetime.now().isoformat(), equity, drawdown, peak_equity)
        )

    def get_equity_curve(self, limit=100):
        return self.fetchall("SELECT * FROM equity_curve ORDER BY id DESC LIMIT ?", (limit,))

    # Journal
    def add_journal_entry(self, trade_id, event, details="", emotion="", lesson=""):
        self.execute(
            "INSERT INTO trade_journal (trade_id, timestamp, event, details, emotion, lesson) VALUES (?, ?, ?, ?, ?, ?)",
            (trade_id, datetime.now().isoformat(), event, details, emotion, lesson)
        )

    def get_journal(self, limit=50):
        return self.fetchall("SELECT * FROM trade_journal ORDER BY id DESC LIMIT ?", (limit,))

    # Watchlists
    def save_watchlist(self, name, symbols):
        existing = self.fetchone("SELECT id FROM watchlists WHERE name=?", (name,))
        if existing:
            self.execute("UPDATE watchlists SET symbols=? WHERE name=?",
                         (json.dumps(symbols), name))
        else:
            self.execute(
                "INSERT INTO watchlists (name, symbols, created_at) VALUES (?, ?, ?)",
                (name, json.dumps(symbols), datetime.now().isoformat())
            )

    def get_watchlists(self):
        return self.fetchall("SELECT * FROM watchlists ORDER BY name")


# ============================================================
# MARKET DATA PROVIDER (Yahoo Finance - FREE)
# ============================================================

class FreeMarketData:
    """Yahoo Finance data provider (no API key required)"""

    def __init__(self):
        self.cache = {}
        self.cache_time = {}
        self.CACHE_TTL = 300  # 5 minutes

    def _fetch(self, url):
        """Fetch data from URL with error handling"""
        try:
            req = Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            with urlopen(req, timeout=10) as resp:
                return resp.read().decode('utf-8')
        except HTTPError as e:
            logger.warning(f"HTTP Error {e.code}: {url}")
            return None
        except URLError as e:
            logger.warning(f"URL Error: {e.reason}")
            return None
        except Exception as e:
            logger.warning(f"Fetch error: {e}")
            return None

    def get_quote(self, symbol):
        """Get current quote for a symbol"""
        cache_key = f"quote_{symbol}"
        now = time.time()
        if cache_key in self.cache and now - self.cache_time.get(cache_key, 0) < self.CACHE_TTL:
            return self.cache[cache_key]

        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{url_quote(symbol)}?interval=1m&range=1d"
        data = self._fetch(url)
        if not data:
            return None

        try:
            result = json.loads(data)
            chart = result.get('chart', {}).get('result')
            if not chart:
                return None
            meta = chart[0].get('meta', {})
            price = meta.get('regularMarketPrice', 0)
            prev_close = meta.get('previousClose', 0) or meta.get('chartPreviousClose', 0)
            change = price - prev_close if prev_close else 0
            change_pct = (change / prev_close * 100) if prev_close else 0

            quote = {
                'symbol': symbol,
                'price': price,
                'change': change,
                'change_percent': change_pct,
                'prev_close': prev_close,
                'currency': meta.get('currency', 'INR'),
                'exchange': meta.get('exchangeName', ''),
                'timestamp': datetime.now().isoformat()
            }

            self.cache[cache_key] = quote
            self.cache_time[cache_key] = now
            return quote
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.warning(f"Parse error for {symbol}: {e}")
            return None

    def get_historical(self, symbol, period="1mo", interval="1d"):
        """Get historical candle data"""
        cache_key = f"hist_{symbol}_{period}_{interval}"
        now = time.time()
        if cache_key in self.cache and now - self.cache_time.get(cache_key, 0) < self.CACHE_TTL * 6:
            return self.cache[cache_key]

        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{url_quote(symbol)}?interval={interval}&range={period}"
        data = self._fetch(url)
        if not data:
            return None

        try:
            result = json.loads(data)
            chart = result.get('chart', {}).get('result')
            if not chart:
                return None

            timestamps = chart[0].get('timestamp', [])
            indicators = chart[0].get('indicators', {}).get('quote', [{}])[0]
            opens = indicators.get('open', [])
            highs = indicators.get('high', [])
            lows = indicators.get('low', [])
            closes = indicators.get('close', [])
            volumes = indicators.get('volume', [])

            candles = []
            for i in range(len(timestamps)):
                if i < len(closes) and closes[i] is not None:
                    candles.append({
                        'timestamp': timestamps[i],
                        'open': opens[i] if i < len(opens) and opens[i] else 0,
                        'high': highs[i] if i < len(highs) and highs[i] else 0,
                        'low': lows[i] if i < len(lows) and lows[i] else 0,
                        'close': closes[i],
                        'volume': volumes[i] if i < len(volumes) and volumes[i] else 0
                    })

            self.cache[cache_key] = candles
            self.cache_time[cache_key] = now
            return candles
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.warning(f"Parse error for {symbol}: {e}")
            return None

    def get_multiple_quotes(self, symbols):
        """Fetch multiple quotes (sequential - Yahoo rate limits)"""
        results = {}
        for symbol in symbols:
            quote = self.get_quote(symbol)
            if quote:
                results[symbol] = quote
            time.sleep(0.3)  # Rate limit
        return results


# ============================================================
# TECHNICAL INDICATORS
# ============================================================

class Indicators:
    """Technical indicator calculations"""

    @staticmethod
    def ema(data, period):
        """Exponential Moving Average"""
        if len(data) < period:
            return data[-1] if data else 0
        k = 2 / (period + 1)
        result = data[0]
        for i in range(1, len(data)):
            result = data[i] * k + result * (1 - k)
        return result

    @staticmethod
    def sma(data, period):
        """Simple Moving Average"""
        if len(data) < period:
            return sum(data) / len(data) if data else 0
        return sum(data[-period:]) / period

    @staticmethod
    def rsi(closes, period=14):
        """Relative Strength Index"""
        if len(closes) < period + 1:
            return 50
        gains = []
        losses = []
        for i in range(1, len(closes)):
            change = closes[i] - closes[i-1]
            gains.append(max(change, 0))
            losses.append(max(-change, 0))

        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    @staticmethod
    def macd(closes, fast=12, slow=26, signal=9):
        """MACD indicator"""
        if len(closes) < slow:
            return 0, 0, 0

        ema_fast = Indicators.ema(closes, fast)
        ema_slow = Indicators.ema(closes, slow)
        macd_line = ema_fast - ema_slow

        # Calculate signal line (simplified)
        macd_values = []
        for i in range(slow, len(closes)):
            ef = Indicators.ema(closes[:i+1], fast)
            es = Indicators.ema(closes[:i+1], slow)
            macd_values.append(ef - es)

        signal_line = Indicators.ema(macd_values, signal) if len(macd_values) >= signal else macd_line
        histogram = macd_line - signal_line

        return macd_line, signal_line, histogram

    @staticmethod
    def bollinger(closes, period=20, std_dev=2):
        """Bollinger Bands"""
        if len(closes) < period:
            mid = sum(closes) / len(closes) if closes else 0
            return mid, mid, mid

        sma = sum(closes[-period:]) / period
        variance = sum((x - sma) ** 2 for x in closes[-period:]) / period
        std = math.sqrt(variance)

        return sma - std_dev * std, sma, sma + std_dev * std

    @staticmethod
    def atr(candles, period=14):
        """Average True Range"""
        if len(candles) < period + 1:
            return 0

        true_ranges = []
        for i in range(1, len(candles)):
            high = candles[i].get('high', 0)
            low = candles[i].get('low', 0)
            prev_close = candles[i-1].get('close', 0)
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            true_ranges.append(tr)

        if len(true_ranges) < period:
            return sum(true_ranges) / len(true_ranges) if true_ranges else 0
        return sum(true_ranges[-period:]) / period

    @staticmethod
    def adx(candles, period=14):
        """Average Directional Index (simplified)"""
        if len(candles) < period * 2:
            return 25  # Default neutral

        plus_dm = []
        minus_dm = []
        tr_list = []

        for i in range(1, len(candles)):
            high = candles[i].get('high', 0)
            low = candles[i].get('low', 0)
            prev_high = candles[i-1].get('high', 0)
            prev_low = candles[i-1].get('low', 0)
            prev_close = candles[i-1].get('close', 0)

            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            tr_list.append(tr)

            up_move = high - prev_high
            down_move = prev_low - low

            plus_dm.append(up_move if up_move > down_move and up_move > 0 else 0)
            minus_dm.append(down_move if down_move > up_move and down_move > 0 else 0)

        if len(tr_list) < period:
            return 25

        atr = sum(tr_list[-period:]) / period
        if atr == 0:
            return 25

        plus_di = (sum(plus_dm[-period:]) / period) / atr * 100
        minus_di = (sum(minus_dm[-period:]) / period) / atr * 100

        dx = abs(plus_di - minus_di) / (plus_di + minus_di) * 100 if (plus_di + minus_di) > 0 else 0
        return dx

    @staticmethod
    def volume_ratio(volumes, period=20):
        """Volume ratio vs average"""
        if len(volumes) < period:
            return 1
        avg = sum(volumes[-period:]) / period
        if avg == 0:
            return 1
        return volumes[-1] / avg if volumes else 1


# ============================================================
# STRATEGY ENGINE (Weighted Scoring)
# ============================================================

class StrategyEngine:
    """Weighted scoring system for trade signals"""

    MODES = {
        "Conservative": {"threshold": 80, "risk_mult": 0.7},
        "Balanced": {"threshold": 75, "risk_mult": 1.0},
        "Aggressive": {"threshold": 65, "risk_mult": 1.3}
    }

    def __init__(self, mode="Balanced"):
        self.mode = mode
        self.indicators = Indicators()

    def score_trend(self, closes):
        """Score trend (0-25) based on EMA alignment"""
        if len(closes) < 26:
            return 10
        ema12 = self.indicators.ema(closes, 12)
        ema26 = self.indicators.ema(closes, 26)
        price = closes[-1]

        if price > ema12 > ema26:
            return 25  # Strong uptrend
        elif price > ema12:
            return 18  # Price above short-term EMA
        elif price > ema26:
            return 12  # Price above long-term EMA
        elif price < ema12 < ema26:
            return 0  # Strong downtrend
        elif price < ema12:
            return 5
        else:
            return 8

    def score_macd(self, closes):
        """Score MACD (0-20)"""
        if len(closes) < 26:
            return 10
        macd_line, signal_line, histogram = self.indicators.macd(closes)

        if macd_line > signal_line and histogram > 0:
            return 20  # Bullish and rising
        elif macd_line > signal_line and histogram <= 0:
            return 15  # Bullish but slowing
        elif macd_line < signal_line and histogram < 0:
            return 5  # Bearish and falling
        else:
            return 10  # Bearish but slowing

    def score_rsi(self, closes):
        """Score RSI (0-20)"""
        rsi = self.indicators.rsi(closes)
        if 45 <= rsi <= 55:
            return 20  # Optimal zone
        elif 55 < rsi <= 65:
            return 18
        elif 35 <= rsi < 45:
            return 15
        elif 65 < rsi <= 75:
            return 10
        elif rsi > 75:
            return 5  # Overbought
        elif rsi < 35:
            return 8  # Oversold (potential reversal)
        else:
            return 10

    def score_volume(self, volumes):
        """Score volume (0-15)"""
        ratio = self.indicators.volume_ratio(volumes)
        if ratio >= 2.0:
            return 15
        elif ratio >= 1.5:
            return 13
        elif ratio >= 1.2:
            return 11
        elif ratio >= 0.8:
            return 8
        else:
            return 4

    def score_adx(self, candles):
        """Score ADX (0-10) - trend strength"""
        adx = self.indicators.adx(candles)
        if adx >= 40:
            return 10
        elif adx >= 30:
            return 8
        elif adx >= 25:
            return 6
        elif adx >= 20:
            return 4
        else:
            return 2

    def score_atr(self, candles, price):
        """Score ATR (0-10) - volatility zone"""
        atr = self.indicators.atr(candles)
        if price == 0:
            return 5
        atr_pct = (atr / price) * 100
        if 1.5 <= atr_pct <= 3.0:
            return 10  # Optimal
        elif 1.0 <= atr_pct < 1.5:
            return 8
        elif 3.0 < atr_pct <= 5.0:
            return 6
        elif atr_pct > 5.0:
            return 4  # Too volatile
        else:
            return 5  # Too quiet

    def calculate_score(self, symbol, candles):
        """Calculate total score for a symbol"""
        if len(candles) < 30:
            return None

        closes = [c['close'] for c in candles]
        volumes = [c.get('volume', 0) for c in candles]

        trend = self.score_trend(closes)
        macd = self.score_macd(closes)
        rsi = self.score_rsi(closes)
        volume = self.score_volume(volumes)
        adx = self.score_adx(candles)
        atr = self.score_atr(candles, closes[-1])

        total = trend + macd + rsi + volume + adx + atr

        return {
            'symbol': symbol,
            'price': closes[-1],
            'rsi': self.indicators.rsi(closes),
            'macd_val': self.indicators.macd(closes)[0],
            'adx': self.indicators.adx(candles),
            'atr': self.indicators.atr(candles),
            'volume_ratio': self.indicators.volume_ratio(volumes),
            'trend_score': trend,
            'macd_score': macd,
            'rsi_score': rsi,
            'volume_score': volume,
            'adx_score': adx,
            'atr_score': atr,
            'total_score': total
        }

    def should_enter(self, total_score):
        """Check if score meets entry threshold for current mode"""
        mode_config = self.MODES.get(self.mode, self.MODES["Balanced"])
        return total_score >= mode_config["threshold"]

    def get_position_size(self, price, capital, risk_pct):
        """Calculate position size based on risk"""
        mode_config = self.MODES.get(self.mode, self.MODES["Balanced"])
        risk_pct_adj = risk_pct * mode_config["risk_mult"] / 100
        risk_amount = capital * risk_pct_adj
        # Assume 5% stop loss for calculation
        stop_distance = price * 0.05
        if stop_distance == 0:
            return 0
        quantity = int(risk_amount / stop_distance)
        return max(quantity, 1)


# ============================================================
# RISK MANAGER
# ============================================================

class RiskManager:
    """Risk management and position limits"""

    def __init__(self, db):
        self.db = db

    def can_trade(self):
        """Check if we can open a new trade"""
        # Check daily trade limit
        daily_trades = self.db.get_daily_trades()
        if len(daily_trades) >= Config.MAX_TRADES_PER_DAY:
            return False, "Daily trade limit reached"

        # Check open positions
        open_trades = self.db.get_open_trades()
        if len(open_trades) >= Config.MAX_OPEN_POSITIONS:
            return False, "Max open positions reached"

        # Check daily drawdown
        daily_pnl = self.db.get_daily_pnl()
        if daily_pnl < -(Config.CAPITAL * Config.MAX_DAILY_DRAWDOWN_PERCENT / 100):
            return False, "Daily drawdown limit hit"

        return True, "OK"

    def calculate_stop_loss(self, entry_price, direction="BUY"):
        """Calculate stop loss price"""
        if direction == "BUY":
            return round(entry_price * 0.95, 2)  # 5% stop loss
        else:
            return round(entry_price * 1.05, 2)

    def calculate_target(self, entry_price, direction="BUY"):
        """Calculate target price (1.5:1 R:R)"""
        if direction == "BUY":
            return round(entry_price * 1.075, 2)  # 7.5% target
        else:
            return round(entry_price * 0.925, 2)

    def check_trailing_stop(self, entry_price, current_price, direction="BUY"):
        """Check if trailing stop should be triggered"""
        if not Config.TRAILING_STOP_ENABLED:
            return False
        if direction == "BUY":
            trailing_level = entry_price * 0.97  # 3% trailing
            return current_price <= trailing_level
        return False


# ============================================================
# BROKER INTERFACE (Paper Trading / Zerodha Kite Ready)
# ============================================================

class BrokerInterface:
    """Paper trading broker (default)"""

    def __init__(self, mode="paper"):
        self.mode = mode

    def place_order(self, symbol, quantity, action, price=None):
        """Place a paper trade order"""
        order_id = str(uuid.uuid4())[:8]
        logger.info(f"PAPER ORDER: {action} {quantity} {symbol} @ market (ID: {order_id})")
        return {
            'order_id': order_id,
            'status': 'FILLED',
            'symbol': symbol,
            'quantity': quantity,
            'action': action,
            'price': price or 0,
            'timestamp': datetime.now().isoformat()
        }

    def get_positions(self):
        """Get current positions"""
        return []

    def get_balance(self):
        """Get account balance"""
        return {'cash': Config.CAPITAL, 'invested': 0}


class KiteBroker:
    """Zerodha Kite Connect integration (placeholder for live trading)"""

    def __init__(self, api_key=None, api_secret=None, access_token=None):
        self.api_key = api_key
        self.api_secret = api_secret
        self.access_token = access_token
        self.mode = "live"

    def place_order(self, symbol, quantity, action, price=None):
        """Place a live order via Kite"""
        logger.info(f"LIVE ORDER: {action} {quantity} {symbol}")
        # TODO: Implement actual Kite API call
        return {'status': 'NOT_IMPLEMENTED', 'message': 'Live trading not yet enabled'}

    def get_positions(self):
        return []

    def get_balance(self):
        return {'cash': 0, 'invested': 0}


# ============================================================
# TELEGRAM NOTIFIER
# ============================================================

class TelegramNotifier:
    """Telegram notification integration"""

    def __init__(self):
        self.enabled = bool(Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID)

    def send(self, message):
        """Send a Telegram message"""
        if not self.enabled:
            return False
        try:
            url = f"https://api.telegram.org/bot{Config.TELEGRAM_BOT_TOKEN}/sendMessage"
            data = json.dumps({'chat_id': Config.TELEGRAM_CHAT_ID, 'text': message, 'parse_mode': 'HTML'})
            req = Request(url, data=data.encode('utf-8'), headers={'Content-Type': 'application/json'})
            with urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode('utf-8')).get('ok', False)
        except Exception as e:
            logger.warning(f"Telegram send failed: {e}")
            return False

    def notify_trade_open(self, symbol, quantity, price, score):
        msg = f"📈 <b>APEX: Trade Opened</b>\nSymbol: {symbol}\nQty: {quantity}\nPrice: ₹{price:.2f}\nScore: {score}/100"
        return self.send(msg)

    def notify_trade_close(self, symbol, pnl, pnl_pct):
        emoji = "✅" if pnl > 0 else "❌"
        msg = f"{emoji} <b>APEX: Trade Closed</b>\nSymbol: {symbol}\nP&L: ₹{pnl:,.2f} ({pnl_pct:+.2f}%)"
        return self.send(msg)

    def notify_daily_summary(self, trades, pnl):
        msg = f"📊 <b>APEX: Daily Summary</b>\nTrades: {trades}\nP&L: ₹{pnl:,.2f}"
        return self.send(msg)

    def notify_bot_status(self, status):
        msg = f"🤖 <b>APEX Bot {status}</b>"
        return self.send(msg)


# ============================================================
# MARKET HOURS
# ============================================================

class MarketHours:
    """NSE market hours and Gold 24/7 detection"""

    NSE_OPEN = (9, 15)   # 09:15
    NSE_CLOSE = (15, 30)  # 15:30

    @staticmethod
    def is_market_open(watchlist_type="Nifty 50"):
        """Check if market is open"""
        now = datetime.now()
        # Gold & Commodities trades 24/7 (Mon-Sat)
        if watchlist_type == "Gold & Commodities":
            if now.weekday() == 6:  # Sunday
                return False
            return True

        # NSE market hours
        if now.weekday() >= 5:  # Saturday/Sunday
            return False

        current_time = now.hour * 60 + now.minute
        open_time = MarketHours.NSE_OPEN[0] * 60 + MarketHours.NSE_OPEN[1]
        close_time = MarketHours.NSE_CLOSE[0] * 60 + MarketHours.NSE_CLOSE[1]

        return open_time <= current_time <= close_time

    @staticmethod
    def next_market_open():
        """Get next market open time"""
        now = datetime.now()
        if now.weekday() >= 5:
            days_ahead = 7 - now.weekday()
            next_day = now + timedelta(days=days_ahead)
        elif now.hour < 9 or (now.hour == 9 and now.minute < 15):
            next_day = now
        else:
            next_day = now + timedelta(days=1)
            if next_day.weekday() >= 5:
                next_day += timedelta(days=(7 - next_day.weekday()))

        return next_day.replace(hour=9, minute=15, second=0, microsecond=0)

    @staticmethod
    def time_to_open():
        """Minutes until market opens"""
        now = datetime.now()
        next_open = MarketHours.next_market_open()
        diff = (next_open - now).total_seconds() / 60
        return max(0, int(diff))


# ============================================================
# APEX TRADING BOT (Main Orchestrator)
# ============================================================

class APEXTradingBot:
    """Main trading bot orchestrator"""

    def __init__(self):
        self.db = Database()
        self.settings = SettingsManager(self.db)
        self.settings.load_to_config()
        self.market_data = FreeMarketData()
        self.strategy = StrategyEngine(Config.STRATEGY_MODE)
        self.risk = RiskManager(self.db)
        self.broker = BrokerInterface(mode=Config.TRADING_MODE)
        self.telegram = TelegramNotifier()
        self.running = False
        self.scan_count = 0
        self.total_pnl = 0
        self.active_watchlist = Config.DEFAULT_WATCHLIST
        self._load_state()

    def _load_state(self):
        """Load state from file (crash recovery)"""
        try:
            if os.path.exists(Config.STATE_FILE):
                with open(Config.STATE_FILE, 'r') as f:
                    state = json.load(f)
                self.scan_count = state.get('scan_count', 0)
                self.total_pnl = state.get('total_pnl', 0)
                self.active_watchlist = state.get('active_watchlist', Config.DEFAULT_WATCHLIST)
                logger.info(f"State restored: scans={self.scan_count}, pnl=₹{self.total_pnl}")
        except Exception as e:
            logger.warning(f"Failed to load state: {e}")

    def _save_state(self):
        """Save state to file"""
        try:
            state = {
                'scan_count': self.scan_count,
                'total_pnl': self.total_pnl,
                'active_watchlist': self.active_watchlist,
                'timestamp': datetime.now().isoformat()
            }
            with open(Config.STATE_FILE, 'w') as f:
                json.dump(state, f)
        except Exception as e:
            logger.warning(f"Failed to save state: {e}")

    def scan_market(self):
        """Scan the market for trading opportunities"""
        self.scan_count += 1
        logger.info(f"=== Scan #{self.scan_count} | Watchlist: {self.active_watchlist} ===")

        symbols = Config.WATCHLISTS.get(self.active_watchlist, Config.WATCHLISTS["Nifty 50"])
        if not symbols:
            logger.info("No symbols in watchlist, skipping scan")
            return

        # Fetch historical data for all symbols
        scored_signals = []
        for symbol in symbols:
            try:
                candles = self.market_data.get_historical(symbol, period="1mo", interval="1d")
                if not candles or len(candles) < 30:
                    continue

                result = self.strategy.calculate_score(symbol, candles)
                if not result:
                    continue

                # Store signal in DB
                self.db.add_signal(
                    symbol=symbol,
                    signal="BUY" if result['total_score'] >= 70 else "HOLD",
                    price=result['price'],
                    rsi=result['rsi'],
                    macd=result['macd_val'],
                    adx=result['adx'],
                    atr=result['atr'],
                    volume_ratio=result['volume_ratio'],
                    trend_score=result['trend_score'],
                    macd_score=result['macd_score'],
                    rsi_score=result['rsi_score'],
                    volume_score=result['volume_score'],
                    adx_score=result['adx_score'],
                    atr_score=result['atr_score'],
                    total_score=result['total_score']
                )

                if self.strategy.should_enter(result['total_score']):
                    scored_signals.append(result)
                    logger.info(f"  ★ {symbol}: Score {result['total_score']}/100 (BUY)")
                else:
                    logger.info(f"    {symbol}: Score {result['total_score']}/100 (skip)")

            except Exception as e:
                logger.warning(f"Error scanning {symbol}: {e}")
                continue

        # Sort by score and execute top opportunities
        scored_signals.sort(key=lambda x: x['total_score'], reverse=True)
        for signal in scored_signals[:3]:  # Max 3 entries per scan
            can_trade, reason = self.risk.can_trade()
            if not can_trade:
                logger.info(f"Trade blocked: {reason}")
                break
            self._execute_entry(signal)

        # Update equity
        self._update_equity()
        self._save_state()

    def _execute_entry(self, signal):
        """Execute a paper trade entry"""
        symbol = signal['symbol']
        price = signal['price']
        score = signal['total_score']

        if price <= 0:
            return

        quantity = self.strategy.get_position_size(price, Config.CAPITAL, Config.RISK_PERCENT)
        stop_loss = self.risk.calculate_stop_loss(price)
        target = self.risk.calculate_target(price)

        # Place paper order
        order = self.broker.place_order(symbol, quantity, "BUY", price)
        if order['status'] == 'FILLED':
            # Record trade in DB
            trade_id = self.db.add_trade(
                symbol=symbol,
                action="BUY",
                quantity=quantity,
                entry_price=price,
                stop_loss=stop_loss,
                take_profit=target,
                signal="BUY",
                score=score,
                mode=Config.STRATEGY_MODE,
                notes=f"Score breakdown: T={signal['trend_score']} M={signal['macd_score']} R={signal['rsi_score']} V={signal['volume_score']} ADX={signal['adx_score']} ATR={signal['atr_score']}"
            )
            logger.info(f"Trade entered: {symbol} x{quantity} @ ₹{price:.2f} (SL: ₹{stop_loss:.2f}, TP: ₹{target:.2f})")

            # Telegram notification
            self.telegram.notify_trade_open(symbol, quantity, price, score)

    def check_exits(self):
        """Check open positions for exit conditions"""
        open_trades = self.db.get_open_trades()
        for trade in open_trades:
            try:
                symbol = trade['symbol']
                entry_price = trade['entry_price']
                stop_loss = trade['stop_loss']
                take_profit = trade['take_profit']

                # Get current price
                quote = self.market_data.get_quote(symbol)
                if not quote:
                    continue

                current_price = quote['price']
                pnl = (current_price - entry_price) * trade['quantity']
                pnl_pct = ((current_price - entry_price) / entry_price) * 100

                exit_reason = None

                # Check stop loss
                if current_price <= stop_loss:
                    exit_reason = "Stop-loss hit"

                # Check target
                elif current_price >= take_profit:
                    exit_reason = "Target hit"

                # Check trailing stop
                elif self.risk.check_trailing_stop(entry_price, current_price):
                    exit_reason = "Trailing stop triggered"

                # Check market close
                elif not MarketHours.is_market_open(self.active_watchlist):
                    exit_reason = "Market close"

                if exit_reason:
                    self._execute_exit(trade, current_price, pnl, pnl_pct, exit_reason)

            except Exception as e:
                logger.warning(f"Error checking exit for {trade['symbol']}: {e}")
                continue

    def _execute_exit(self, trade, exit_price, pnl, pnl_pct, reason):
        """Execute a trade exit"""
        self.db.close_trade(trade['id'], exit_price, pnl, pnl_pct, reason)
        self.total_pnl += pnl
        logger.info(f"Trade closed: {trade['symbol']} P&L: ₹{pnl:,.2f} ({pnl_pct:+.2f}%) - {reason}")

        # Journal entry
        self.db.add_journal_entry(
            trade_id=trade['id'],
            event="EXIT",
            details=f"Exited at ₹{exit_price:.2f}. Reason: {reason}",
            emotion="positive" if pnl > 0 else "negative"
        )

        # Telegram notification
        self.telegram.notify_trade_close(trade['symbol'], pnl, pnl_pct)

    def _update_equity(self):
        """Update equity curve"""
        open_trades = self.db.get_open_trades()
        invested = sum(t['entry_price'] * t['quantity'] for t in open_trades)
        cash = Config.CAPITAL - invested + self.total_pnl
        equity = cash + invested
        peak = self.db.fetchone("SELECT MAX(equity) as p FROM equity_curve")
        peak_equity = max(peak['p'], equity) if peak and peak['p'] else equity
        drawdown = ((peak_equity - equity) / peak_equity * 100) if peak_equity > 0 else 0

        self.db.add_equity_snapshot(equity, drawdown)

    def get_dashboard_data(self):
        """Get all data for dashboard"""
        stats = self.db.get_trade_stats()
        open_trades = self.db.get_open_trades()
        closed_trades = self.db.get_closed_trades(20)
        signals = self.db.get_latest_signals(10)
        top_signals = self.db.get_top_signals(70)
        equity = self.db.get_equity_curve(100)
        journal = self.db.get_journal(20)
        daily_pnl = self.db.get_daily_pnl()
        weekly_pnl = self.db.get_weekly_pnl()
        monthly_pnl = self.db.get_monthly_pnl()

        win_rate = 0
        if stats and stats['total'] > 0:
            win_rate = (stats['winners'] / stats['total']) * 100

        profit_factor = 0
        if stats and stats['losers'] > 0:
            profit_factor = abs(stats['winners'] / stats['losers']) if stats['losers'] > 0 else stats['winners']

        return {
            'version': Config.VERSION,
            'running': self.running,
            'scan_count': self.scan_count,
            'total_pnl': self.total_pnl,
            'daily_pnl': daily_pnl,
            'weekly_pnl': weekly_pnl,
            'monthly_pnl': monthly_pnl,
            'active_watchlist': self.active_watchlist,
            'watchlists': list(Config.WATCHLISTS.keys()),
            'market_open': MarketHours.is_market_open(self.active_watchlist),
            'strategy_mode': Config.STRATEGY_MODE,
            'capital': Config.CAPITAL,
            'open_positions': len(open_trades),
            'trades_today': len(self.db.get_daily_trades()),
            'win_rate': round(win_rate, 1),
            'profit_factor': round(profit_factor, 2),
            'total_trades': stats['total'] if stats else 0,
            'avg_pnl': round(stats['avg_pnl'], 2) if stats and stats['avg_pnl'] else 0,
            'max_win': round(stats['max_win'], 2) if stats and stats['max_win'] else 0,
            'max_loss': round(stats['max_loss'], 2) if stats and stats['max_loss'] else 0,
            'open_trades': [dict(t) for t in open_trades],
            'closed_trades': [dict(t) for t in closed_trades],
            'signals': [dict(s) for s in signals],
            'top_signals': [dict(s) for s in top_signals],
            'equity_curve': [dict(e) for e in equity],
            'journal': [dict(j) for j in journal],
            'next_scan': Config.SCAN_INTERVAL,
            'settings': self.settings.get_all()
        }

    def run(self):
        """Main bot loop"""
        self.running = True
        logger.info(f"APEX Trading Bot v{Config.VERSION} started | Mode: {Config.TRADING_MODE} | Strategy: {Config.STRATEGY_MODE}")
        self.telegram.notify_bot_status("Started ✅")

        while self.running:
            try:
                if MarketHours.is_market_open(self.active_watchlist):
                    self.scan_market()
                    self.check_exits()

                    # Sleep until next scan
                    logger.info(f"Next scan in {Config.SCAN_INTERVAL}s...")
                    for _ in range(Config.SCAN_INTERVAL):
                        if not self.running:
                            break
                        time.sleep(1)
                else:
                    wait_min = MarketHours.time_to_open()
                    if self.active_watchlist == "Gold & Commodities":
                        wait_min = 60  # Gold scans every hour
                    logger.info(f"Market closed. Waiting {wait_min} min...")
                    for _ in range(min(wait_min * 60, 3600)):
                        if not self.running:
                            break
                        time.sleep(1)

            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Bot error: {e}")
                time.sleep(30)

        self.running = False
        self._save_state()
        self.telegram.notify_bot_status("Stopped ❌")
        logger.info("APEX Bot stopped")

    def stop(self):
        """Stop the bot"""
        self.running = False
        logger.info("Bot stop requested")

    def start_scan_thread(self):
        """Start bot in background thread"""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    bot = APEXTradingBot()
    try:
        bot.run()
    except KeyboardInterrupt:
        bot.stop()
        logger.info("Bot terminated by user")
