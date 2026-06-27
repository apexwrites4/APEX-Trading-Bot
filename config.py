#!/usr/bin/env python3
"""
APEX Trading Bot v7.1 — Configuration
Paper trading by default. No real orders.

Supports environment variables and .env file loading.
NO side effects at import time.
"""
import os
import json

# ============================================================
# ENV LOADER
# ============================================================

_env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(_env_file):
    for _line in open(_env_file):
        _line = _line.strip()
        if _line and not _line.startswith('#') and '=' in _line:
            _k, _v = _line.split('=', 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))


def _env(key, default=None, cast=None):
    val = os.environ.get(key)
    if val is None or val == '':
        return default
    if cast:
        try:
            return cast(val)
        except (ValueError, TypeError):
            return default
    return val


# ============================================================
# TRADING MODE
# ============================================================

TRADING_MODE = _env('APEX_TRADING_MODE', 'paper_live_data')

# ============================================================
# VIRTUAL CAPITAL (Paper Trading)
# ============================================================

CAPITAL = _env('APEX_CAPITAL', 10000000, cast=int)

# ============================================================
# BROKER CONFIG
# ============================================================

BROKER = _env('APEX_BROKER', 'paper')

# Zerodha Kite Connect
ZERODHA_API_KEY = _env('ZERODHA_API_KEY', '')
ZERODHA_API_SECRET = _env('ZERODHA_API_SECRET', '')
ZERODHA_ACCESS_TOKEN = _env('ZERODHA_ACCESS_TOKEN', '')

# Angel One SmartAPI
ANGELONE_API_KEY = _env('ANGELONE_API_KEY', '')
ANGELONE_CLIENT_CODE = _env('ANGELONE_CLIENT_CODE', '')
ANGELONE_PASSWORD = _env('ANGELONE_PASSWORD', '')
ANGELONE_TOTP_SECRET = _env('ANGELONE_TOTP_SECRET', '')

# ============================================================
# DATA PROVIDER
# ============================================================

DATA_PROVIDER = _env('APEX_DATA_PROVIDER', 'yahoo')

# ============================================================
# RISK SETTINGS
# ============================================================

RISK_PERCENT = _env('APEX_RISK_PERCENT', 2.0, cast=float)
MAX_TRADES_PER_DAY = _env('APEX_MAX_TRADES_PER_DAY', 5, cast=int)
MAX_OPEN_POSITIONS = _env('APEX_MAX_OPEN_POSITIONS', 3, cast=int)
MAX_DAILY_DRAWDOWN_PERCENT = _env('APEX_MAX_DAILY_DRAWDOWN', 5.0, cast=float)
MAX_WEEKLY_DRAWDOWN_PERCENT = _env('APEX_MAX_WEEKLY_DRAWDOWN', 10.0, cast=float)
MAX_SINGLE_POSITION_PERCENT = _env('APEX_MAX_SINGLE_POSITION', 20.0, cast=float)
MIN_REWARD_RISK_RATIO = _env('APEX_MIN_REWARD_RISK', 1.5, cast=float)
TRAILING_STOP_ENABLED = _env('APEX_TRAILING_STOP', 'true').lower() == 'true'
STOP_LOSS_PERCENT = _env('APEX_STOP_LOSS_PERCENT', 5.0, cast=float)

# ============================================================
# STRATEGY
# ============================================================

STRATEGY_MODE = _env('APEX_STRATEGY_MODE', 'Balanced')
SCAN_INTERVAL = _env('APEX_SCAN_INTERVAL', 300, cast=int)

# ============================================================
# INDICATOR PARAMS
# ============================================================

RSI_PERIOD = _env('APEX_RSI_PERIOD', 14, cast=int)
RSI_OVERSOLD = _env('APEX_RSI_OVERSOLD', 35, cast=int)
RSI_OVERBOUGHT = _env('APEX_RSI_OVERBOUGHT', 65, cast=int)
MACD_FAST = _env('APEX_MACD_FAST', 12, cast=int)
MACD_SLOW = _env('APEX_MACD_SLOW', 26, cast=int)
MACD_SIGNAL = _env('APEX_MACD_SIGNAL', 9, cast=int)
BOLLINGER_PERIOD = _env('APEX_BOLLINGER_PERIOD', 20, cast=int)
BOLLINGER_STD = _env('APEX_BOLLINGER_STD', 2, cast=int)
ATR_PERIOD = _env('APEX_ATR_PERIOD', 14, cast=int)
VOLUME_MA_PERIOD = _env('APEX_VOLUME_MA_PERIOD', 20, cast=int)

# ============================================================
# TRADING HOURS (IST = UTC+5:30)
# ============================================================

TRADING_START_TIME = _env('APEX_TRADING_START', '09:15')
TRADING_END_TIME = _env('APEX_TRADING_END', '15:30')
SQUARE_OFF_TIME = _env('APEX_SQUARE_OFF_TIME', '15:15')
IST_OFFSET_HOURS = 5
IST_OFFSET_MINUTES = 30

# ============================================================
# WATCHLISTS
# ============================================================

DEFAULT_WATCHLIST = _env('APEX_DEFAULT_WATCHLIST', 'Nifty 50')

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

INDEX_SYMBOLS = ["NIFTY", "BANKNIFTY", "GOLD"]
GOLD_SYMBOLS = ["XAUUSD=X", "GC=F", "MCX_GOLD"]

# ============================================================
# TELEGRAM
# ============================================================

TELEGRAM_BOT_TOKEN = _env('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = _env('TELEGRAM_CHAT_ID', '')
TELEGRAM_ENABLED = _env('TELEGRAM_ENABLED', 'false').lower() == 'true'

# ============================================================
# DASHBOARD
# ============================================================

DASHBOARD_PORT = _env('APEX_DASHBOARD_PORT', 5001, cast=int)
DASHBOARD_HOST = _env('APEX_DASHBOARD_HOST', '0.0.0.0')

# ============================================================
# LOGGING
# ============================================================

LOG_LEVEL = _env('APEX_LOG_LEVEL', 'INFO')
LOG_FILE = _env('APEX_LOG_FILE', 'logs/apex_trading.log')
LOG_MAX_BYTES = _env('APEX_LOG_MAX_BYTES', 10485760, cast=int)
LOG_BACKUP_COUNT = _env('APEX_LOG_BACKUP_COUNT', 5, cast=int)

# ============================================================
# RETRY / RATE LIMIT / CIRCUIT BREAKER
# ============================================================

MAX_RETRIES = _env('APEX_MAX_RETRIES', 3, cast=int)
RETRY_DELAY_BASE = _env('APEX_RETRY_DELAY_BASE', 1.0, cast=float)
RETRY_DELAY_MAX = _env('APEX_RETRY_DELAY_MAX', 30.0, cast=float)
RATE_LIMIT_PER_SECOND = _env('APEX_RATE_LIMIT_PER_SEC', 3, cast=int)
CIRCUIT_BREAKER_THRESHOLD = _env('APEX_CB_THRESHOLD', 5, cast=int)
CIRCUIT_BREAKER_TIMEOUT = _env('APEX_CB_TIMEOUT', 60, cast=int)

# ============================================================
# WEBSOCKET
# ============================================================

WS_AUTO_RECONNECT = _env('APEX_WS_AUTO_RECONNECT', 'true').lower() == 'true'
WS_RECONNECT_DELAY = _env('APEX_WS_RECONNECT_DELAY', 5, cast=int)
WS_MAX_RECONNECT_DELAY = _env('APEX_WS_MAX_RECONNECT_DELAY', 60, cast=int)
WS_PING_INTERVAL = _env('APEX_WS_PING_INTERVAL', 20, cast=int)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, 'logs')
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_FILE = os.path.join(DATA_DIR, 'apex_trading.db')
STATE_FILE = os.path.join(DATA_DIR, 'apex_state.json')
TRADE_LOG = os.path.join(LOG_DIR, 'trades.json')
PERFORMANCE_LOG = os.path.join(LOG_DIR, 'performance.json')
AUDIT_LOG = os.path.join(LOG_DIR, 'audit.log')

# ============================================================
# GOLD & COMMODITIES
# ============================================================

GOLD_ENABLED = _env('APEX_GOLD_ENABLED', 'true').lower() == 'true'

# ============================================================
# AUTO-START
# ============================================================

AUTO_START = _env('APEX_AUTO_START', 'true').lower() == 'true'

# ============================================================
# VERSION
# ============================================================

VERSION = '7.1'

# ============================================================
# INITIALIZATION (called explicitly, not at import)
# ============================================================

_initialized = False


def ensure_directories():
    """Create required directories. Must be called explicitly."""
    global _initialized
    if not _initialized:
        os.makedirs(LOG_DIR, exist_ok=True)
        os.makedirs(DATA_DIR, exist_ok=True)
        _initialized = True
