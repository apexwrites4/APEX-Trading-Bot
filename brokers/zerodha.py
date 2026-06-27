#!/usr/bin/env python3
"""
APEX v7.1 — Zerodha Kite Connect Adapter
Full implementation with auto-reconnect, rate limiting, retry logic.
"""
import time
import json
import threading
from typing import List, Optional
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from brokers import (
    BrokerInterface, OrderRequest, OrderResponse,
    Position, Holding, AccountBalance
)
from utils.logger import get_logger
from utils.retry import retry, get_rate_limiter, get_circuit_breaker

logger = get_logger('zerodha')

KITE_API_BASE = 'https://api.kite.trade'


class KiteBroker(BrokerInterface):
    """Zerodha Kite Connect broker adapter."""

    def __init__(self, api_key: str = None, api_secret: str = None,
                 access_token: str = None):
        super().__init__(name='KiteBroker', mode='live')
        from config import ZERODHA_API_KEY, ZERODHA_API_SECRET, ZERODHA_ACCESS_TOKEN
        self.api_key = api_key or ZERODHA_API_KEY
        self.api_secret = api_secret or ZERODHA_API_SECRET
        self.access_token = access_token or ZERODHA_ACCESS_TOKEN
        self.kite = None
        self._rate_limiter = get_rate_limiter()
        self._cb = get_circuit_breaker('zerodha')
        self._ws = None
        self._ws_thread = None
        self._ws_connected = False

    def _get_headers(self) -> dict:
        return {
            'X-Kite-Version': '3',
            'Authorization': f'token {self.api_key}:{self.access_token}',
            'Content-Type': 'application/json'
        }

    def _api_request(self, method: str, endpoint: str,
                     params: dict = None, data: dict = None) -> dict:
        """Make authenticated API request with rate limiting."""
        url = f'{KITE_API_BASE}{endpoint}'
        if params:
            query = '&'.join(f'{k}={v}' for k, v in params.items())
            url = f'{url}?{query}'

        req = Request(url, method=method, headers=self._get_headers())
        if data and method != 'GET':
            req.data = json.dumps(data).encode('utf-8')

        self._rate_limiter.acquire()

        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except HTTPError as e:
            error_body = e.read().decode('utf-8') if e.fp else ''
            logger.error(f"Kite API HTTP {e.code}: {endpoint} — {error_body}")
            raise
        except URLError as e:
            logger.error(f"Kite API URL error: {e.reason}")
            raise

    @retry(max_retries=3, exceptions=(URLError, TimeoutError, ConnectionError))
    def connect(self) -> bool:
        """Initialize Kite Connect SDK."""
        try:
            from kiteconnect import KiteConnect
            self.kite = KiteConnect(api_key=self.api_key)
            if self.access_token:
                self.kite.set_access_token(self.access_token)
            self.connected = True
            logger.info("KiteBroker connected successfully")
            return True
        except ImportError:
            logger.error("kiteconnect not installed. Run: pip install kiteconnect")
            return False
        except Exception as e:
            logger.error(f"KiteBroker connect failed: {e}")
            return False

    def disconnect(self):
        """Disconnect and cleanup."""
        self.connected = False
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass
        logger.info("KiteBroker disconnected")

    def _ensure_connected(self):
        """Auto-reconnect if disconnected."""
        if not self.connected or not self.kite:
            logger.warning("KiteBroker not connected, attempting reconnect...")
            if not self.connect():
                raise ConnectionError("Cannot connect to Kite")

    @retry(max_retries=2, exceptions=(URLError, TimeoutError, ConnectionError))
    def place_order(self, order: OrderRequest) -> OrderResponse:
        """Place order via Kite Connect."""
        self._ensure_connected()

        try:
            variety_map = {
                'MIS': 'regular',
                'CNC': 'regular',
                'NRML': 'regular',
                'BO': 'bo',
                'CO': 'co',
                'AMO': 'amo',
            }
            order_type_map = {
                'MARKET': 'MARKET',
                'LIMIT': 'LIMIT',
                'SL': 'SL',
                'SL-M': 'SL-M',
            }
            product_map = {
                'MIS': 'MIS',
                'CNC': 'CNC',
                'NRML': 'NRML',
                'BO': 'BO',
                'CO': 'CO',
            }
            exchange_map = {
                'NSE': 'NSE',
                'BSE': 'BSE',
                'NFO': 'NFO',
                'MCX': 'MCX',
                'CDS': 'CDS',
            }

            kite_order_id = self.kite.place_order(
                variety=variety_map.get(order.product, 'regular'),
                exchange=exchange_map.get(order.exchange, 'NSE'),
                tradingsymbol=order.symbol,
                transaction_type=order.action,
                quantity=order.quantity,
                order_type=order_type_map.get(order.order_type, 'MARKET'),
                product=product_map.get(order.product, 'MIS'),
                price=order.price if order.order_type == 'LIMIT' else 0,
                trigger_price=order.stop_loss if order.order_type in ('SL', 'SL-M') else 0,
                tag=order.tag
            )

            logger.info(
                f"KITE ORDER: {order.action} {order.quantity}x {order.symbol} "
                f"@ {order.order_type} (ID: {kite_order_id})"
            )

            return OrderResponse(
                order_id=str(kite_order_id),
                status='PENDING',
                symbol=order.symbol,
                quantity=order.quantity,
                action=order.action,
                price=order.price or 0,
                raw_response={'order_id': kite_order_id}
            )

        except Exception as e:
            logger.error(f"Kite place_order failed: {e}")
            return OrderResponse(
                order_id='',
                status='ERROR',
                symbol=order.symbol,
                quantity=order.quantity,
                action=order.action,
                price=order.price or 0,
                error=str(e)
            )

    def modify_order(self, order_id: str, new_quantity: int = None,
                     new_price: float = None) -> bool:
        """Modify an existing order."""
        self._ensure_connected()
        try:
            self.kite.modify_order(
                order_id=order_id,
                quantity=new_quantity,
                price=new_price
            )
            logger.info(f"Kite order modified: {order_id}")
            return True
        except Exception as e:
            logger.error(f"Kite modify_order failed: {e}")
            return False

    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        self._ensure_connected()
        try:
            self.kite.cancel_order(order_id=order_id)
            logger.info(f"Kite order cancelled: {order_id}")
            return True
        except Exception as e:
            logger.error(f"Kite cancel_order failed: {e}")
            return False

    def get_positions(self) -> List[Position]:
        """Get current positions."""
        self._ensure_connected()
        try:
            kite_positions = self.kite.positions()
            positions = []
            for p in kite_positions.get('net', []):
                if p['quantity'] != 0:
                    positions.append(Position(
                        symbol=p['tradingsymbol'],
                        quantity=p['quantity'],
                        average_price=p.get('average_price', 0),
                        current_price=p.get('last_price', 0),
                        pnl=p.get('pnl', 0),
                        pnl_percent=(
                            (p.get('last_price', 0) - p.get('average_price', 0))
                            / p.get('average_price', 1) * 100
                            if p.get('average_price', 0) > 0 else 0
                        ),
                        product=p.get('product', 'MIS'),
                        exchange=p.get('exchange', 'NSE'),
                        entry_time=p.get('buy_date', '')
                    ))
            return positions
        except Exception as e:
            logger.error(f"Kite get_positions failed: {e}")
            return []

    def get_holdings(self) -> List[Holding]:
        """Get holdings."""
        self._ensure_connected()
        try:
            kite_holdings = self.kite.holdings()
            return [
                Holding(
                    symbol=h['tradingsymbol'],
                    quantity=h['quantity'],
                    average_price=h.get('average_price', 0),
                    current_price=h.get('last_price', 0),
                    pnl=h.get('pnl', 0),
                    exchange=h.get('exchange', 'NSE'),
                    isin=h.get('isin', '')
                )
                for h in kite_holdings
            ]
        except Exception as e:
            logger.error(f"Kite get_holdings failed: {e}")
            return []

    def get_balance(self) -> AccountBalance:
        """Get account margins."""
        self._ensure_connected()
        try:
            margins = self.kite.margins()
            equity = margins.get('equity', {})
            return AccountBalance(
                cash=equity.get('available', {}).get('cash', 0),
                invested=equity.get('utilised', {}).get('debit', 0),
                total=equity.get('net', 0),
                margin_available=equity.get('available', {}).get('total', 0),
                margin_used=equity.get('utilised', {}).get('debit', 0)
            )
        except Exception as e:
            logger.error(f"Kite get_balance failed: {e}")
            return AccountBalance(cash=0, invested=0, total=0)

    def get_order_status(self, order_id: str) -> dict:
        """Get order status."""
        self._ensure_connected()
        try:
            orders = self.kite.order_history(order_id)
            if orders:
                return orders[-1]
            return {'order_id': order_id, 'status': 'UNKNOWN'}
        except Exception as e:
            logger.error(f"Kite get_order_status failed: {e}")
            return {'order_id': order_id, 'status': 'ERROR', 'error': str(e)}

    def get_instruments(self, exchange: str = 'NSE') -> list:
        """Get instrument master."""
        self._ensure_connected()
        try:
            return self.kite.instruments(exchange)
        except Exception as e:
            logger.error(f"Kite get_instruments failed: {e}")
            return []

    def get_quote(self, symbols: list) -> dict:
        """Get live quotes."""
        self._ensure_connected()
        try:
            quotes = self.kite.quote(*symbols)
            return quotes
        except Exception as e:
            logger.error(f"Kite get_quote failed: {e}")
            return {}

    def start_websocket(self, tokens: list, on_tick=None, on_connect=None,
                        on_close=None, on_error=None):
        """Start Kite WebSocket for live tick data."""
        try:
            from kiteconnect import KiteTicker
        except ImportError:
            logger.error("kiteconnect not installed")
            return False

        if not self.connected:
            self.connect()

        def _on_ticks(ws, ticks):
            if on_tick:
                for tick in ticks:
                    on_tick(tick)

        def _on_connect(ws, response):
            self._ws_connected = True
            ws.subscribe(tokens)
            ws.set_mode(ws.MODE_LTP, tokens)
            if on_connect:
                on_connect(response)
            logger.info(f"Kite WebSocket connected, {len(tokens)} tokens subscribed")

        def _on_close(ws, code, reason):
            self._ws_connected = False
            if on_close:
                on_close(code, reason)
            logger.warning(f"Kite WebSocket closed: {code} {reason}")

        def _on_error(ws, code, reason):
            self._ws_connected = False
            if on_error:
                on_error(code, reason)
            logger.error(f"Kite WebSocket error: {code} {reason}")

        def _on_reconnect(ws, attempts_count):
            logger.info(f"Kite WebSocket reconnecting (attempt {attempts_count})...")

        def _on_noreconnect(ws):
            logger.error("Kite WebSocket max reconnects reached")
            self._ws_connected = False

        self._ws = KiteTicker(self.api_key, self.access_token)
        self._ws.on_ticks = _on_ticks
        self._ws.on_connect = _on_connect
        self._ws.on_close = _on_close
        self._ws.on_error = _on_error
        self._ws.on_reconnect = _on_reconnect
        self._ws.on_noreconnect = _on_noreconnect

        self._ws_thread = threading.Thread(
            target=self._ws.connect, daemon=True
        )
        self._ws_thread.start()
        return True

    @property
    def ws_connected(self):
        return self._ws_connected
