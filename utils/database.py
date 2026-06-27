#!/usr/bin/env python3
"""
APEX v7.1 — Thread-Safe SQLite Database
Uses a single connection per thread with WAL mode for concurrent access.
"""
import os
import json
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Optional
from contextlib import contextmanager

import config
from utils.logger import get_logger

logger = get_logger('database')


class Database:
    """Thread-safe SQLite persistence with WAL mode and connection pooling."""

    def __init__(self, db_path=None):
        self.db_path = db_path or config.DB_FILE
        self._local = threading.local()
        self._init_lock = threading.Lock()
        self._initialized = False
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """Get thread-local connection."""
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.execute("PRAGMA foreign_keys=ON")
            self._local.conn = conn
        return self._local.conn

    @contextmanager
    def _transaction(self):
        """Context manager for transactions with automatic commit/rollback."""
        conn = self._get_conn()
        try:
            yield conn.cursor()
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def _init_db(self):
        """Initialize schema with auto-upgrade."""
        with self._init_lock:
            if self._initialized:
                return

            config.ensure_directories()
            conn = self._get_conn()
            c = conn.cursor()

            # Create tables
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

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    symbol TEXT DEFAULT '',
                    order_id TEXT DEFAULT '',
                    action TEXT DEFAULT '',
                    quantity INTEGER DEFAULT 0,
                    price REAL DEFAULT 0,
                    status TEXT DEFAULT '',
                    details TEXT DEFAULT '',
                    broker TEXT DEFAULT ''
                );

                CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status);
                CREATE INDEX IF NOT EXISTS idx_pnl_time ON pnl_history(timestamp);
                CREATE INDEX IF NOT EXISTS idx_signals_time ON signals(timestamp);
                CREATE INDEX IF NOT EXISTS idx_equity_time ON equity_curve(timestamp);
                CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_log(timestamp);
            """)

            # Batch upgrade check
            tables_to_upgrade = {
                'signals': ['atr', 'volume_ratio', 'trend_score', 'macd_score',
                           'rsi_score', 'volume_score', 'adx_score', 'atr_score',
                           'total_score'],
                'trades': ['score', 'mode', 'journal'],
            }

            for table, new_cols in tables_to_upgrade.items():
                c.execute(f"PRAGMA table_info({table})")
                existing_cols = {col[1] for col in c.fetchall()}
                for col in new_cols:
                    if col not in existing_cols:
                        c.execute(f"ALTER TABLE {table} ADD COLUMN {col} REAL DEFAULT 0")
                        logger.info(f"DB upgrade: added {col} to {table}")

            conn.commit()
            self._initialized = True
            logger.info(f"Database initialized: {self.db_path}")

    def execute(self, query, params=()):
        with self._transaction() as c:
            c.execute(query, params)
            return c.lastrowid

    def executemany(self, query, params_list):
        with self._transaction() as c:
            c.executemany(query, params_list)

    def fetchall(self, query, params=()):
        with self._transaction() as c:
            c.execute(query, params)
            return c.fetchall()

    def fetchone(self, query, params=()):
        with self._transaction() as c:
            c.execute(query, params)
            return c.fetchone()

    # Trade operations
    def add_trade(self, symbol, action, quantity, entry_price, stop_loss=0,
                  take_profit=0, signal="BUY", regime="", score=0, mode="",
                  notes="", journal=""):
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
        if row is None or row['total'] is None or row['total'] == 0:
            return None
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
    def add_signal(self, symbol, signal, price, rsi=0, macd=0, adx=0, atr=0,
                   volume_ratio=0, trend_score=0, macd_score=0, rsi_score=0,
                   volume_score=0, adx_score=0, atr_score=0, total_score=0,
                   regime=""):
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
        return self.fetchall("SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,))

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

    # Audit log (SEBI compliance)
    def add_audit_entry(self, event_type, symbol='', order_id='', action='',
                        quantity=0, price=0, status='', details='', broker=''):
        self.execute(
            """INSERT INTO audit_log (timestamp, event_type, symbol, order_id, action,
               quantity, price, status, details, broker)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datetime.now().isoformat(), event_type, symbol, order_id, action,
             quantity, price, status, details, broker)
        )

    def get_audit_log(self, limit=100, offset=0):
        return self.fetchall(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset)
        )

    def close(self):
        """Close thread-local connection."""
        if hasattr(self._local, 'conn') and self._local.conn:
            self._local.conn.close()
            self._local.conn = None
