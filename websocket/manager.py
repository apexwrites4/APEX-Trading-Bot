#!/usr/bin/env python3
"""
APEX v7.1 — WebSocket Manager
Abstraction layer for real-time streaming with auto-reconnect.
"""
import time
import json
import threading
from typing import Callable, Dict, List, Optional

import config
from utils.logger import get_logger

logger = get_logger('websocket')


class WebSocketManager:
    """
    Manages WebSocket connections with:
    - Auto-reconnect with exponential backoff
    - Ping/pong keepalive
    - Multiple subscription handlers
    - Thread-safe message dispatch
    """

    def __init__(self, name: str = 'default'):
        self.name = name
        self._ws = None
        self._ws_thread = None
        self._running = False
        self._connected = False
        self._reconnect_attempt = 0
        self._max_reconnect_delay = config.WS_MAX_RECONNECT_DELAY
        self._reconnect_delay = config.WS_RECONNECT_DELAY
        self._ping_interval = config.WS_PING_INTERVAL

        # Callbacks
        self._on_tick = None
        self._on_connect = None
        self._on_close = None
        self._on_error = None

        # Subscriptions
        self._subscribed_tokens = set()
        self._lock = threading.Lock()

    @property
    def is_connected(self) -> bool:
        return self._connected

    def set_callbacks(self, on_tick: Callable = None,
                      on_connect: Callable = None,
                      on_close: Callable = None,
                      on_error: Callable = None):
        """Set event callbacks."""
        self._on_tick = on_tick
        self._on_connect = on_connect
        self._on_close = on_close
        self._on_error = on_error

    def connect(self, tokens: list = None, headers: dict = None,
                api_key: str = None, access_token: str = None):
        """
        Start WebSocket connection.
        Uses KiteTicker if api_key/access_token provided, otherwise raw websocket.
        """
        self._running = True
        if tokens:
            self._subscribed_tokens.update(tokens)

        if api_key and access_token:
            self._connect_kite(api_key, access_token)
        else:
            self._connect_raw(headers)

    def _connect_kite(self, api_key: str, access_token: str):
        """Connect via KiteTicker SDK."""
        try:
            from kiteconnect import KiteTicker
        except ImportError:
            logger.error("kiteconnect not installed")
            return

        def _run():
            while self._running:
                try:
                    self._ws = KiteTicker(api_key, access_token)

                    self._ws.on_ticks = self._handle_ticks
                    self._ws.on_connect = self._handle_connect
                    self._ws.on_close = self._handle_close
                    self._ws.on_error = self._handle_error
                    self._ws.on_reconnect = self._handle_reconnect
                    self._ws.on_noreconnect = self._handle_noreconnect

                    logger.info(f"WebSocket [{self.name}] connecting...")
                    self._ws.connect(threaded=True)

                    # Wait for connection
                    time.sleep(5)
                    if self._connected:
                        self._reconnect_attempt = 0

                    # Keep alive loop
                    while self._running and self._connected:
                        time.sleep(self._ping_interval)

                    if self._running and not self._connected:
                        self._attempt_reconnect()

                except Exception as e:
                    logger.error(f"WebSocket [{self.name}] error: {e}")
                    if self._running:
                        self._attempt_reconnect()

        self._ws_thread = threading.Thread(target=_run, daemon=True)
        self._ws_thread.start()

    def _connect_raw(self, headers: dict = None):
        """Connect via raw websocket (fallback)."""
        try:
            import websocket
        except ImportError:
            logger.error("websocket-client not installed. Run: pip install websocket-client")
            return

        def _run():
            while self._running:
                try:
                    self._ws = websocket.WebSocketApp(
                        "wss://wsangel.smartapis.in:11017/websocket",
                        header=headers,
                        on_message=self._handle_message,
                        on_open=self._handle_connect,
                        on_close=self._handle_close,
                        on_error=self._handle_error,
                    )
                    self._connected = False
                    logger.info(f"WebSocket [{self.name}] connecting...")
                    self._ws.run_forever(ping_interval=self._ping_interval)

                    if self._running:
                        self._attempt_reconnect()

                except Exception as e:
                    logger.error(f"WebSocket [{self.name}] error: {e}")
                    if self._running:
                        self._attempt_reconnect()

        self._ws_thread = threading.Thread(target=_run, daemon=True)
        self._ws_thread.start()

    def _attempt_reconnect(self):
        """Reconnect with exponential backoff."""
        if not self._running:
            return

        self._reconnect_attempt += 1
        delay = min(
            self._reconnect_delay * (2 ** (self._reconnect_attempt - 1)),
            self._max_reconnect_delay
        )
        logger.info(
            f"WebSocket [{self.name}] reconnecting in {delay}s "
            f"(attempt {self._reconnect_attempt})"
        )
        time.sleep(delay)

    def _handle_ticks(self, ws, ticks):
        """Handle incoming tick data."""
        if self._on_tick:
            for tick in ticks:
                try:
                    self._on_tick(tick)
                except Exception as e:
                    logger.error(f"Tick handler error: {e}")

    def _handle_connect(self, ws=None, response=None):
        """Handle connection open."""
        self._connected = True
        self._reconnect_attempt = 0
        logger.info(f"WebSocket [{self.name}] connected")

        # Subscribe to tokens (copy under lock to prevent race)
        with self._lock:
            tokens_snapshot = list(self._subscribed_tokens)
        if tokens_snapshot and hasattr(ws, 'subscribe'):
            ws.subscribe(tokens_snapshot)

        if self._on_connect:
            try:
                self._on_connect(response)
            except Exception as e:
                logger.error(f"Connect callback error: {e}")

    def _handle_close(self, ws=None, code=None, reason=None):
        """Handle connection close."""
        self._connected = False
        logger.warning(f"WebSocket [{self.name}] closed: {code} {reason}")
        if self._on_close:
            try:
                self._on_close(code, reason)
            except Exception as e:
                logger.error(f"Close callback error: {e}")

    def _handle_error(self, ws=None, code=None, reason=None):
        """Handle connection error."""
        self._connected = False
        logger.error(f"WebSocket [{self.name}] error: {code} {reason}")
        if self._on_error:
            try:
                self._on_error(code, reason)
            except Exception as e:
                logger.error(f"Error callback error: {e}")

    def _handle_reconnect(self, ws, attempts_count):
        """Handle reconnect attempt."""
        logger.info(f"WebSocket [{self.name}] reconnect attempt {attempts_count}")

    def _handle_noreconnect(self, ws):
        """Handle max reconnects reached."""
        logger.error(f"WebSocket [{self.name}] max reconnects reached")
        self._running = False

    def _handle_message(self, ws, message):
        """Handle raw WebSocket message."""
        try:
            data = json.loads(message)
            if self._on_tick:
                self._on_tick(data)
        except json.JSONDecodeError:
            pass

    def subscribe(self, tokens: list):
        """Subscribe to additional tokens."""
        self._subscribed_tokens.update(tokens)
        if self._connected and self._ws and hasattr(self._ws, 'subscribe'):
            self._ws.subscribe(tokens)
            logger.info(f"WebSocket [{self.name}] subscribed to {len(tokens)} tokens")

    def unsubscribe(self, tokens: list):
        """Unsubscribe from tokens."""
        self._subscribed_tokens.difference_update(tokens)
        if self._connected and self._ws and hasattr(self._ws, 'unsubscribe'):
            self._ws.unsubscribe(tokens)

    def disconnect(self):
        """Close WebSocket connection."""
        self._running = False
        self._connected = False
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass
        logger.info(f"WebSocket [{self.name}] disconnected")
