#!/usr/bin/env python3
"""
APEX TRADING BOT v7.1
Professional Autonomous Intraday Trading System

Architecture: Modular broker/data abstraction, thread-safe DB,
IST-aware market hours, SEBI-compliant audit trail.
"""
import os
import json
import time
import math
import random
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

import config
from utils.logger import setup_logging, get_logger
from utils.database import Database
from utils.retry import retry, get_circuit_breaker
from brokers import (
    BrokerInterface, OrderRequest, OrderResponse,
    AccountBalance, Position
)
from brokers.factory import BrokerFactory
from brokers.paper import PaperBroker
from market_data import MarketDataProvider, Quote, Candle
from market_data.factory import MarketDataFactory
from market_data.yahoo import YahooMarketData

# ============================================================
# SETUP
# ============================================================

config.ensure_directories()
logger = setup_logging('APEX')

# IST timezone
IST = timezone(timedelta(hours=5, minutes=30))


def now_ist() -> datetime:
    """Get current time in IST."""
    return datetime.now(IST)


# ============================================================
# TECHNICAL INDICATORS (Optimized)
# ============================================================

class Indicators:
    """Technical indicator calculations with O(n) MACD."""

    _ema_cache = {}

    @staticmethod
    def ema(data: List[float], period: int) -> float:
        if len(data) < period:
            return data[-1] if data else 0.0
        k = 2.0 / (period + 1)
        result = data[0]
        for i in range(1, len(data)):
            result = data[i] * k + result * (1 - k)
        return result

    @staticmethod
    def ema_series(data: List[float], period: int) -> List[float]:
        """Calculate EMA for entire series in O(n). Returns list of EMA values."""
        if not data:
            return []
        k = 2.0 / (period + 1)
        result = [data[0]]
        for i in range(1, len(data)):
            result.append(data[i] * k + result[-1] * (1 - k))
        return result

    @staticmethod
    def sma(data: List[float], period: int) -> float:
        if len(data) < period:
            return sum(data) / len(data) if data else 0.0
        return sum(data[-period:]) / period

    @staticmethod
    def rsi(closes: List[float], period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        gains = []
        losses = []
        for i in range(1, len(closes)):
            change = closes[i] - closes[i - 1]
            gains.append(max(change, 0))
            losses.append(max(-change, 0))
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def macd_fast(closes: List[float], fast: int = 12, slow: int = 26,
                  signal: int = 9) -> Tuple[float, float, float]:
        """O(n) MACD calculation using EMA series."""
        if len(closes) < slow:
            return 0.0, 0.0, 0.0

        ema_fast_series = Indicators.ema_series(closes, fast)
        ema_slow_series = Indicators.ema_series(closes, slow)

        macd_series = [es - ss for es, ss in zip(ema_fast_series[len(closes)-len(ema_slow_series):], ema_slow_series)]

        if len(macd_series) < signal:
            macd_line = macd_series[-1] if macd_series else 0
            return macd_line, macd_line, 0.0

        signal_line = Indicators.ema(macd_series, signal)
        macd_line = macd_series[-1]
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram

    @staticmethod
    def macd(closes: List[float], fast: int = 12, slow: int = 26,
             signal_period: int = 9) -> Tuple[float, float, float]:
        """Backward-compatible MACD interface using optimized calculation."""
        return Indicators.macd_fast(closes, fast, slow, signal_period)

    @staticmethod
    def bollinger(closes: List[float], period: int = 20, std_dev: int = 2) -> Tuple[float, float, float]:
        if len(closes) < period:
            mid = sum(closes) / len(closes) if closes else 0
            return mid, mid, mid
        sma = sum(closes[-period:]) / period
        variance = sum((x - sma) ** 2 for x in closes[-period:]) / period
        std = math.sqrt(variance)
        return sma - std_dev * std, sma, sma + std_dev * std

    @staticmethod
    def atr(candles: List[Dict], period: int = 14) -> float:
        if len(candles) < period + 1:
            return 0.0
        true_ranges = []
        for i in range(1, len(candles)):
            high = candles[i].get('high', 0)
            low = candles[i].get('low', 0)
            prev_close = candles[i - 1].get('close', 0)
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            true_ranges.append(tr)
        if len(true_ranges) < period:
            return sum(true_ranges) / len(true_ranges) if true_ranges else 0.0
        return sum(true_ranges[-period:]) / period

    @staticmethod
    def adx(candles: List[Dict], period: int = 14) -> float:
        if len(candles) < period * 2:
            return 25.0
        plus_dm = []
        minus_dm = []
        tr_list = []
        for i in range(1, len(candles)):
            high = candles[i].get('high', 0)
            low = candles[i].get('low', 0)
            prev_high = candles[i - 1].get('high', 0)
            prev_low = candles[i - 1].get('low', 0)
            prev_close = candles[i - 1].get('close', 0)
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            tr_list.append(tr)
            up_move = high - prev_high
            down_move = prev_low - low
            plus_dm.append(up_move if up_move > down_move and up_move > 0 else 0)
            minus_dm.append(down_move if down_move > up_move and down_move > 0 else 0)
        if len(tr_list) < period:
            return 25.0
        atr = sum(tr_list[-period:]) / period
        if atr == 0:
            return 25.0
        plus_di = (sum(plus_dm[-period:]) / period) / atr * 100
        minus_di = (sum(minus_dm[-period:]) / period) / atr * 100
        dx = abs(plus_di - minus_di) / (plus_di + minus_di) * 100 if (plus_di + minus_di) > 0 else 0
        return dx

    @staticmethod
    def volume_ratio(volumes: List[int], period: int = 20) -> float:
        if len(volumes) < period:
            return 1.0
        avg = sum(volumes[-period:]) / period
        if avg == 0:
            return 1.0
        return volumes[-1] / avg if volumes else 1.0


# ============================================================
# SETTINGS MANAGER
# ============================================================

class SettingsManager:
    """Manages runtime settings stored in DB."""

    def __init__(self, db: Database):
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
        """Load settings from DB into config module."""
        risk = self.get('risk_percent')
        if risk is not None:
            config.RISK_PERCENT = risk
        max_trades = self.get('max_trades')
        if max_trades is not None:
            config.MAX_TRADES_PER_DAY = max_trades
        max_pos = self.get('max_positions')
        if max_pos is not None:
            config.MAX_OPEN_POSITIONS = max_pos
        mode = self.get('strategy_mode')
        if mode is not None:
            config.STRATEGY_MODE = mode
        interval = self.get('scan_interval')
        if interval is not None:
            config.SCAN_INTERVAL = interval
        tg_token = self.get('telegram_token')
        if tg_token is not None:
            config.TELEGRAM_BOT_TOKEN = tg_token
        tg_chat = self.get('telegram_chat_id')
        if tg_chat is not None:
            config.TELEGRAM_CHAT_ID = tg_chat
        auto = self.get('auto_start')
        if auto is not None:
            config.AUTO_START = auto
        trailing = self.get('trailing_stop')
        if trailing is not None:
            config.TRAILING_STOP_ENABLED = trailing


# ============================================================
# STRATEGY ENGINE
# ============================================================

class StrategyEngine:
    """Weighted scoring system for trade signals."""

    MODES = {
        "Conservative": {"threshold": 80, "risk_mult": 0.7},
        "Balanced": {"threshold": 75, "risk_mult": 1.0},
        "Aggressive": {"threshold": 65, "risk_mult": 1.3}
    }

    def __init__(self, mode="Balanced"):
        self.mode = mode
        self.indicators = Indicators()

    def score_trend(self, closes):
        if len(closes) < 26:
            return 10
        ema12 = self.indicators.ema(closes, 12)
        ema26 = self.indicators.ema(closes, 26)
        price = closes[-1]
        if price > ema12 > ema26:
            return 25
        elif price > ema12:
            return 18
        elif price > ema26:
            return 12
        elif price < ema12 < ema26:
            return 0
        elif price < ema12:
            return 5
        return 8

    def score_macd(self, closes):
        if len(closes) < 26:
            return 10
        macd_line, signal_line, histogram = self.indicators.macd(closes)
        if macd_line > signal_line and histogram > 0:
            return 20
        elif macd_line > signal_line and histogram <= 0:
            return 15
        elif macd_line < signal_line and histogram < 0:
            return 5
        return 10

    def score_rsi(self, closes):
        rsi = self.indicators.rsi(closes)
        if 45 <= rsi <= 55:
            return 20
        elif 55 < rsi <= 65:
            return 18
        elif 35 <= rsi < 45:
            return 15
        elif 65 < rsi <= 75:
            return 10
        elif rsi > 75:
            return 5
        elif rsi < 35:
            return 8
        return 10

    def score_volume(self, volumes):
        ratio = self.indicators.volume_ratio(volumes)
        if ratio >= 2.0:
            return 15
        elif ratio >= 1.5:
            return 13
        elif ratio >= 1.2:
            return 11
        elif ratio >= 0.8:
            return 8
        return 4

    def score_adx(self, candles):
        adx = self.indicators.adx(candles)
        if adx >= 40:
            return 10
        elif adx >= 30:
            return 8
        elif adx >= 25:
            return 6
        elif adx >= 20:
            return 4
        return 2

    def score_atr(self, candles, price):
        atr = self.indicators.atr(candles)
        if price == 0:
            return 5
        atr_pct = (atr / price) * 100
        if 1.5 <= atr_pct <= 3.0:
            return 10
        elif 1.0 <= atr_pct < 1.5:
            return 8
        elif 3.0 < atr_pct <= 5.0:
            return 6
        elif atr_pct > 5.0:
            return 4
        return 5

    def calculate_score(self, symbol, candles):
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
        mode_config = self.MODES.get(self.mode, self.MODES["Balanced"])
        return total_score >= mode_config["threshold"]

    def get_position_size(self, price, capital, risk_pct, stop_loss_price=None):
        """Calculate position size using actual stop-loss distance."""
        mode_config = self.MODES.get(self.mode, self.MODES["Balanced"])
        risk_pct_adj = risk_pct * mode_config["risk_mult"] / 100

        if risk_pct_adj <= 0:
            return 0

        risk_amount = capital * risk_pct_adj

        if stop_loss_price and price > stop_loss_price:
            stop_distance = price - stop_loss_price
        else:
            # Fallback: use configured stop-loss percentage
            stop_distance = price * (config.STOP_LOSS_PERCENT / 100)

        if stop_distance <= 0:
            return 0
        quantity = int(risk_amount / stop_distance)
        return max(quantity, 1)


# ============================================================
# RISK MANAGER
# ============================================================

class RiskManager:
    """Risk management and position limits."""

    def __init__(self, db: Database):
        self.db = db

    def can_trade(self):
        # Daily trade limit
        daily_trades = self.db.get_daily_trades()
        if len(daily_trades) >= config.MAX_TRADES_PER_DAY:
            return False, "Daily trade limit reached"
        # Open position limit
        open_trades = self.db.get_open_trades()
        if len(open_trades) >= config.MAX_OPEN_POSITIONS:
            return False, "Max open positions reached"
        # Single position size check
        if open_trades:
            max_position_value = config.CAPITAL * config.MAX_SINGLE_POSITION_PERCENT / 100
            for trade in open_trades:
                position_value = trade['entry_price'] * trade['quantity']
                if position_value > max_position_value:
                    return False, f"Position {trade['symbol']} exceeds max single position size"
        # Daily drawdown check
        daily_pnl = self.db.get_daily_pnl()
        if daily_pnl < -(config.CAPITAL * config.MAX_DAILY_DRAWDOWN_PERCENT / 100):
            return False, "Daily drawdown limit hit"
        # Weekly drawdown check
        weekly_pnl = self.db.get_weekly_pnl()
        if weekly_pnl < -(config.CAPITAL * config.MAX_WEEKLY_DRAWDOWN_PERCENT / 100):
            return False, "Weekly drawdown limit hit"
        return True, "OK"

    def calculate_stop_loss(self, entry_price, direction="BUY"):
        """Calculate stop-loss using configurable percentage."""
        if direction == "BUY":
            return round(entry_price * (1 - config.STOP_LOSS_PERCENT / 100), 2)
        return round(entry_price * (1 + config.STOP_LOSS_PERCENT / 100), 2)

    def calculate_target(self, entry_price, direction="BUY"):
        """Calculate target using MIN_REWARD_RISK_RATIO."""
        if direction == "BUY":
            sl = self.calculate_stop_loss(entry_price, direction)
            stop_distance = entry_price - sl
            return round(entry_price + stop_distance * config.MIN_REWARD_RISK_RATIO, 2)
        else:
            sl = self.calculate_stop_loss(entry_price, direction)
            stop_distance = sl - entry_price
            return round(entry_price - stop_distance * config.MIN_REWARD_RISK_RATIO, 2)

    def check_trailing_stop(self, entry_price, current_price, direction="BUY"):
        if not config.TRAILING_STOP_ENABLED:
            return False
        if direction == "BUY":
            trailing_level = entry_price * 0.97
            return current_price <= trailing_level
        return False


# ============================================================
# TELEGRAM NOTIFIER
# ============================================================

class TelegramNotifier:
    """Telegram notification integration."""

    def __init__(self):
        self.enabled = bool(config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID)

    def send(self, message):
        if not self.enabled:
            return False
        try:
            from urllib.request import Request, urlopen
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
            data = json.dumps({
                'chat_id': config.TELEGRAM_CHAT_ID,
                'text': message,
                'parse_mode': 'HTML'
            })
            req = Request(url, data=data.encode('utf-8'),
                         headers={'Content-Type': 'application/json'})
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
# MARKET HOURS (IST-aware)
# ============================================================

class MarketHours:
    """NSE market hours and Gold 24/7 detection. Uses IST timezone."""

    NSE_OPEN = (9, 15)
    NSE_CLOSE = (15, 30)

    @staticmethod
    def is_market_open(watchlist_type="Nifty 50"):
        now = now_ist()
        if watchlist_type == "Gold & Commodities":
            if now.weekday() == 6:
                return False
            return True
        if now.weekday() >= 5:
            return False
        current_time = now.hour * 60 + now.minute
        open_time = MarketHours.NSE_OPEN[0] * 60 + MarketHours.NSE_OPEN[1]
        close_time = MarketHours.NSE_CLOSE[0] * 60 + MarketHours.NSE_CLOSE[1]
        return open_time <= current_time <= close_time

    @staticmethod
    def next_market_open():
        now = now_ist()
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
        now = now_ist()
        next_open = MarketHours.next_market_open()
        diff = (next_open - now).total_seconds() / 60
        return max(0, int(diff))


# ============================================================
# ORDER RATE TRACKER (SEBI compliance)
# ============================================================

class OrderRateTracker:
    """Track order rate to enforce SEBI's 10 orders/sec limit."""

    def __init__(self, max_per_second=10):
        self.max_per_second = max_per_second
        self._timestamps = []
        self._lock = threading.Lock()

    def can_order(self) -> bool:
        with self._lock:
            now = time.monotonic()
            # Remove timestamps older than 1 second
            self._timestamps = [t for t in self._timestamps if now - t < 1.0]
            return len(self._timestamps) < self.max_per_second

    def record_order(self):
        with self._lock:
            self._timestamps.append(time.monotonic())

    def get_rate(self) -> int:
        with self._lock:
            now = time.monotonic()
            self._timestamps = [t for t in self._timestamps if now - t < 1.0]
            return len(self._timestamps)


# ============================================================
# APEX TRADING BOT v7.1 (Main Orchestrator)
# ============================================================

class APEXTradingBot:
    """Main trading bot orchestrator — v7.1 modular architecture."""

    def __init__(self):
        self.db = Database()
        self.settings = SettingsManager(self.db)
        self.settings.load_to_config()

        # Create broker via factory
        self.broker = BrokerFactory.create()

        # Create market data provider via factory
        self.market_data = MarketDataFactory.create()

        # Core engines
        self.strategy = StrategyEngine(config.STRATEGY_MODE)
        self.risk = RiskManager(self.db)
        self.telegram = TelegramNotifier()
        self.order_tracker = OrderRateTracker(max_per_second=10)

        # State
        self.running = False
        self.scan_count = 0
        self.total_pnl = 0
        self.active_watchlist = config.DEFAULT_WATCHLIST
        self._load_state()

        logger.info(
            f"APEX v{config.VERSION} initialized | "
            f"Broker: {self.broker.name} ({self.broker.mode}) | "
            f"Data: {self.market_data.name} | "
            f"Strategy: {config.STRATEGY_MODE}"
        )

    def _load_state(self):
        """Load state from file with crash recovery."""
        try:
            if os.path.exists(config.STATE_FILE):
                with open(config.STATE_FILE, 'r') as f:
                    state = json.load(f)
                self.scan_count = state.get('scan_count', 0)
                self.total_pnl = state.get('total_pnl', 0)
                self.active_watchlist = state.get('active_watchlist', config.DEFAULT_WATCHLIST)
                logger.info(f"State restored: scans={self.scan_count}, pnl=₹{self.total_pnl}")
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"State file corrupted, starting fresh: {e}")

    def recover_orphaned_trades(self):
        """Recover orphaned OPEN trades after crash."""
        open_trades = self.db.get_open_trades()
        if not open_trades:
            return
        logger.info(f"Found {len(open_trades)} open trades from previous session")
        for trade in open_trades:
            self.db.add_audit_entry(
                event_type='CRASH_RECOVERY',
                symbol=trade['symbol'],
                action='RECOVERED',
                quantity=trade['quantity'],
                price=trade['entry_price'],
                status='OPEN',
                details=f"Recovered orphaned trade from {trade['entry_time']}",
                broker=self.broker.name
            )

    def _save_state(self):
        """Save state atomically (write to temp, then rename)."""
        try:
            state = {
                'scan_count': self.scan_count,
                'total_pnl': self.total_pnl,
                'active_watchlist': self.active_watchlist,
                'timestamp': datetime.now().isoformat()
            }
            # Atomic write: write to temp file, then rename
            temp_file = config.STATE_FILE + '.tmp'
            with open(temp_file, 'w') as f:
                json.dump(state, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_file, config.STATE_FILE)
        except Exception as e:
            logger.warning(f"Failed to save state: {e}")

    def scan_market(self):
        """Scan the market for trading opportunities."""
        self.scan_count += 1
        logger.info(f"=== Scan #{self.scan_count} | Watchlist: {self.active_watchlist} ===")

        symbols = config.WATCHLISTS.get(self.active_watchlist, config.WATCHLISTS["Nifty 50"])
        if not symbols:
            logger.info("No symbols in watchlist, skipping scan")
            return

        scored_signals = []
        for symbol in symbols:
            try:
                candles = self.market_data.get_historical(symbol, interval='1day', period='1mo')
                if not candles or len(candles) < 30:
                    continue

                result = self.strategy.calculate_score(symbol, candles)
                if not result:
                    continue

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

        scored_signals.sort(key=lambda x: x['total_score'], reverse=True)
        for signal in scored_signals[:3]:
            can_trade, reason = self.risk.can_trade()
            if not can_trade:
                logger.info(f"Trade blocked: {reason}")
                break
            self._execute_entry(signal)

        self._update_equity()
        self._save_state()

    def _execute_entry(self, signal):
        """Execute a trade entry with audit trail."""
        symbol = signal['symbol']
        price = signal['price']
        score = signal['total_score']

        if price <= 0:
            return

        # SEBI: Check order rate
        if not self.order_tracker.can_order():
            logger.warning("Order rate limit reached (SEBI 10/sec). Skipping entry.")
            return

        stop_loss = self.risk.calculate_stop_loss(price)
        target = self.risk.calculate_target(price)
        quantity = self.strategy.get_position_size(price, config.CAPITAL, config.RISK_PERCENT, stop_loss)

        if quantity <= 0:
            return

        order = self.broker.place_order(OrderRequest(
            symbol=symbol,
            action='BUY',
            quantity=quantity,
            price=price,
            stop_loss=stop_loss,
            take_profit=target,
            product='MIS',
            exchange='NSE',
            tag='APEX'
        ))

        # Audit trail (SEBI compliance)
        self.db.add_audit_entry(
            event_type='ORDER_ENTRY',
            symbol=symbol,
            order_id=order.order_id,
            action='BUY',
            quantity=quantity,
            price=order.filled_price or price,
            status=order.status,
            details=f"SL={stop_loss}, TP={target}, Score={score}",
            broker=self.broker.name
        )

        if order.status in ('FILLED', 'PENDING'):
            self.order_tracker.record_order()
            trade_id = self.db.add_trade(
                symbol=symbol,
                action='BUY',
                quantity=quantity,
                entry_price=order.filled_price or price,
                stop_loss=stop_loss,
                take_profit=target,
                signal='BUY',
                score=score,
                mode=config.STRATEGY_MODE,
                notes=f"Score: T={signal['trend_score']} M={signal['macd_score']} R={signal['rsi_score']} V={signal['volume_score']} ADX={signal['adx_score']} ATR={signal['atr_score']}"
            )
            logger.info(
                f"Trade entered: {symbol} x{quantity} @ ₹{order.filled_price or price:.2f} "
                f"(SL: ₹{stop_loss:.2f}, TP: ₹{target:.2f})"
            )
            self.telegram.notify_trade_open(symbol, quantity, order.filled_price or price, score)
        elif order.status == 'REJECTED':
            logger.warning(f"Order REJECTED: {symbol} - {order.error}")
        elif order.status == 'ERROR':
            logger.error(f"Order ERROR: {symbol} - {order.error}")

    def check_exits(self):
        """Check open positions for exit conditions."""
        open_trades = self.db.get_open_trades()
        for trade in open_trades:
            try:
                symbol = trade['symbol']
                entry_price = trade['entry_price']
                stop_loss = trade['stop_loss']
                take_profit = trade['take_profit']

                quote = self.market_data.get_quote(symbol)
                if not quote:
                    continue

                current_price = quote.price
                pnl = (current_price - entry_price) * trade['quantity']
                pnl_pct = ((current_price - entry_price) / entry_price) * 100

                exit_reason = None

                if current_price <= stop_loss:
                    exit_reason = "Stop-loss hit"
                elif current_price >= take_profit:
                    exit_reason = "Target hit"
                elif self.risk.check_trailing_stop(entry_price, current_price):
                    exit_reason = "Trailing stop triggered"
                elif not MarketHours.is_market_open(self.active_watchlist):
                    exit_reason = "Market close"

                if exit_reason:
                    self._execute_exit(trade, current_price, pnl, pnl_pct, exit_reason)

            except Exception as e:
                logger.warning(f"Error checking exit for {trade['symbol']}: {e}")
                continue

    def _execute_exit(self, trade, exit_price, pnl, pnl_pct, reason):
        """Execute a trade exit with audit trail."""
        self.db.close_trade(trade['id'], exit_price, pnl, pnl_pct, reason)
        self.total_pnl += pnl
        logger.info(f"Trade closed: {trade['symbol']} P&L: ₹{pnl:,.2f} ({pnl_pct:+.2f}%) - {reason}")

        self.db.add_journal_entry(
            trade_id=trade['id'],
            event="EXIT",
            details=f"Exited at ₹{exit_price:.2f}. Reason: {reason}",
            emotion="positive" if pnl > 0 else "negative"
        )

        # Audit trail
        self.db.add_audit_entry(
            event_type='ORDER_EXIT',
            symbol=trade['symbol'],
            action='SELL',
            quantity=trade['quantity'],
            price=exit_price,
            status='CLOSED',
            details=reason,
            broker=self.broker.name
        )

        self.telegram.notify_trade_close(trade['symbol'], pnl, pnl_pct)

    def reconcile_positions(self):
        """Reconcile paper broker positions with DB trades."""
        broker_positions = self.broker.get_positions()
        db_trades = self.db.get_open_trades()

        # Build lookup dicts
        broker_qty = {p.symbol: p.quantity for p in broker_positions}
        db_qty = {}
        for t in db_trades:
            db_qty[t['symbol']] = db_qty.get(t['symbol'], 0) + t['quantity']

        # Check for discrepancies
        discrepancies = []
        all_symbols = set(list(broker_qty.keys()) + list(db_qty.keys()))
        for symbol in all_symbols:
            b_qty = broker_qty.get(symbol, 0)
            d_qty = db_qty.get(symbol, 0)
            if b_qty != d_qty:
                discrepancies.append(f"{symbol}: broker={b_qty}, db={d_qty}")

        if discrepancies:
            logger.warning(f"Position reconciliation found {len(discrepancies)} discrepancies: {discrepancies[:3]}")

        return len(discrepancies) == 0, discrepancies

    def _update_equity(self):
        """Update equity curve using broker balance if available."""
        if hasattr(self.broker, 'get_balance'):
            balance = self.broker.get_balance()
            equity = balance.total
        else:
            open_trades = self.db.get_open_trades()
            invested = sum(t['entry_price'] * t['quantity'] for t in open_trades)
            cash = config.CAPITAL - invested + self.total_pnl
            equity = cash + invested
        peak = self.db.fetchone("SELECT MAX(equity) as p FROM equity_curve")
        peak_equity = max(peak['p'], equity) if peak and peak['p'] else equity
        drawdown = ((peak_equity - equity) / peak_equity * 100) if peak_equity > 0 else 0
        self.db.add_equity_snapshot(equity, drawdown)

    def get_dashboard_data(self):
        """Get all data for dashboard."""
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
        if stats and stats['total'] and stats['total'] > 0 and stats['winners']:
            win_rate = (stats['winners'] / stats['total']) * 100

        profit_factor = 0
        if stats and stats['losers'] and stats['losers'] > 0:
            profit_factor = abs(stats['winners'] / stats['losers']) if stats['winners'] else 0

        return {
            'version': config.VERSION,
            'running': self.running,
            'scan_count': self.scan_count,
            'total_pnl': self.total_pnl,
            'daily_pnl': daily_pnl,
            'weekly_pnl': weekly_pnl,
            'monthly_pnl': monthly_pnl,
            'active_watchlist': self.active_watchlist,
            'watchlists': list(config.WATCHLISTS.keys()),
            'market_open': MarketHours.is_market_open(self.active_watchlist),
            'strategy_mode': config.STRATEGY_MODE,
            'capital': config.CAPITAL,
            'broker': self.broker.name,
            'data_provider': self.market_data.name,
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
            'next_scan': config.SCAN_INTERVAL,
            'settings': self.settings.get_all()
        }

    def run(self):
        """Main bot loop."""
        self.running = True
        logger.info(
            f"APEX v{config.VERSION} started | "
            f"Mode: {config.TRADING_MODE} | "
            f"Broker: {self.broker.name} | "
            f"Data: {self.market_data.name} | "
            f"Strategy: {config.STRATEGY_MODE}"
        )
        self.telegram.notify_bot_status("Started ✅")

        while self.running:
            try:
                if MarketHours.is_market_open(self.active_watchlist):
                    self.scan_market()
                    self.check_exits()

                    logger.info(f"Next scan in {config.SCAN_INTERVAL}s...")
                    for _ in range(config.SCAN_INTERVAL):
                        if not self.running:
                            break
                        time.sleep(1)
                else:
                    wait_min = MarketHours.time_to_open()
                    if self.active_watchlist == "Gold & Commodities":
                        wait_min = 60
                    logger.info(f"Market closed. Waiting {wait_min} min...")
                    for _ in range(min(wait_min * 60, 3600)):
                        if not self.running:
                            break
                        time.sleep(1)

            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Bot error: {e}", exc_info=True)
                time.sleep(30)

        self.running = False
        self._save_state()
        self.telegram.notify_bot_status("Stopped ❌")
        logger.info("APEX Bot stopped")

    def stop(self):
        """Stop the bot."""
        self.running = False
        logger.info("Bot stop requested")

    def start_scan_thread(self):
        """Start bot in background thread."""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread


if __name__ == "__main__":
    bot = APEXTradingBot()
    try:
        bot.run()
    except KeyboardInterrupt:
        bot.stop()
        logger.info("Bot terminated by user")
