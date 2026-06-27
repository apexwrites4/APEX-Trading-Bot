#!/usr/bin/env python3
"""
APEX v7.1 — Angel One SmartAPI Adapter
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

logger = get_logger('angelone')

ANGELONE_API_BASE = 'https://apiconnect.angelone.in/rest/secure/angelbroking'


class AngelOneBroker(BrokerInterface):
    """Angel One SmartAPI broker adapter."""

    def __init__(self, api_key: str = None, client_code: str = None,
                 password: str = None, totp_secret: str = None):
        super().__init__(name='AngelOneBroker', mode='live')
        from config import ANGELONE_API_KEY, ANGELONE_CLIENT_CODE, \
            ANGELONE_PASSWORD, ANGELONE_TOTP_SECRET
        self.api_key = api_key or ANGELONE_API_KEY
        self.client_code = client_code or ANGELONE_CLIENT_CODE
        self._password = password or ANGELONE_PASSWORD
        self._totp_secret = totp_secret or ANGELONE_TOTP_SECRET
        self._jwt_token = None
        self._refresh_token = None
        self._rate_limiter = get_rate_limiter()
        self._cb = get_circuit_breaker('angelone')
        self._ws = None
        self._ws_connected = False
        self._symbol_tokens = {}
        self._instruments_cache = []

    def _get_headers(self) -> dict:
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-ClientLocalIP': '127.0.0.1',
            'X-ClientPublicIP': '127.0.0.1',
            'X-MACAddress': '00:00:00:00:00:00',
            'X-PrivateKey': self.api_key,
            'X-SourceID': 'WEB',
            'X-UserType': 'USER',
            'X-SessionToken': '',
        }
        if self._jwt_token:
            headers['Authorization'] = f'Bearer {self._jwt_token}'
            headers['X-SessionToken'] = self._jwt_token
        return headers

    def _api_request(self, method: str, endpoint: str,
                     data: dict = None) -> dict:
        """Make authenticated API request."""
        url = f'{ANGELONE_API_BASE}{endpoint}'
        headers = self._get_headers()

        body = json.dumps(data).encode('utf-8') if data else None
        req = Request(url, data=body, headers=headers, method=method)

        self._rate_limiter.acquire()

        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except HTTPError as e:
            error_body = e.read().decode('utf-8') if e.fp else ''
            logger.error(f"AngelOne API HTTP {e.code}: {endpoint} — {error_body}")
            raise
        except URLError as e:
            logger.error(f"AngelOne API URL error: {e.reason}")
            raise

    def _generate_totp(self) -> str:
        """Generate TOTP from secret."""
        try:
            import pyotp
            totp = pyotp.TOTP(self._totp_secret)
            return totp.now()
        except ImportError:
            logger.error("pyotp not installed. Run: pip install pyotp")
            return ''

    @retry(max_retries=3, exceptions=(URLError, TimeoutError, ConnectionError))
    def connect(self) -> bool:
        """Authenticate with Angel One SmartAPI."""
        try:
            totp = self._generate_totp()
            login_data = {
                'clientcode': self.client_code,
                'password': self._password,
            }
            if totp:
                login_data['totp'] = totp

            url = f'{ANGELONE_API_BASE}/auth/angelbroking/userContext'
            headers = self._get_headers()
            body = json.dumps(login_data).encode('utf-8')
            req = Request(url, data=body, headers=headers, method='POST')

            with urlopen(req, timeout=15) as resp:
                result = json.loads(resp.read().decode('utf-8'))

            if result.get('status'):
                self._jwt_token = result['data']['jwtToken']
                self._refresh_token = result['data'].get('refreshToken', '')
                self.connected = True
                # Clear password from memory after successful auth
                self._password = None
                self._load_instruments()
                logger.info(f"AngelOneBroker connected: {self.client_code}")
                return True
            else:
                logger.error(f"AngelOne auth failed: {result.get('message')}")
                return False

        except Exception as e:
            logger.error(f"AngelOneBroker connect failed: {e}")
            return False

    def disconnect(self):
        """Disconnect and clear sensitive data."""
        self.connected = False
        self._jwt_token = None
        self._refresh_token = None
        self._password = None
        self._totp_secret = None
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass
        logger.info("AngelOneBroker disconnected")

    def _ensure_connected(self):
        """Auto-reconnect if token expired."""
        if not self.connected or not self._jwt_token:
            logger.warning("AngelOne not connected, attempting reconnect...")
            if not self.connect():
                raise ConnectionError("Cannot connect to Angel One")

    def _load_instruments(self):
        """Pre-load instrument master for token lookup."""
        try:
            result = self._api_request('GET', '/market/instruments')
            if result.get('status'):
                self._instruments_cache = result.get('data', [])
                # Build token lookup map
                for inst in self._instruments_cache:
                    self._symbol_tokens[inst['tradingsymbol']] = str(inst['symboltoken'])
                logger.info(f"Loaded {len(self._instruments_cache)} instruments")
        except Exception as e:
            logger.warning(f"Failed to load instruments: {e}")

    def _get_symbol_token(self, symbol: str) -> str:
        """Look up symbol token from cached instrument master."""
        if symbol in self._symbol_tokens:
            return self._symbol_tokens[symbol]

        # Fallback: try to find in cache
        for inst in self._instruments_cache:
            if inst['tradingsymbol'] == symbol:
                self._symbol_tokens[symbol] = str(inst['symboltoken'])
                return self._symbol_tokens[symbol]

        # If not found, return symbol as-is (will likely fail at API)
        logger.warning(f"Symbol token not found for {symbol}")
        return symbol

    @retry(max_retries=2, exceptions=(URLError, TimeoutError, ConnectionError))
    def place_order(self, order: OrderRequest) -> OrderResponse:
        """Place order via Angel One."""
        self._ensure_connected()

        try:
            order_data = {
                'variety': 'NORMAL' if order.product == 'MIS' else order.product,
                'tradingsymbol': order.symbol,
                'symboltoken': self._get_symbol_token(order.symbol),
                'transactiontype': order.action,
                'exchange': order.exchange,
                'ordertype': order.order_type,
                'producttype': order.product,
                'duration': order.validity,
                'quantity': str(order.quantity),
            }

            if order.order_type == 'LIMIT' and order.price:
                order_data['price'] = str(order.price)
            else:
                order_data['price'] = '0'

            if order.stop_loss:
                order_data['triggerprice'] = str(order.stop_loss)

            result = self._api_request('POST', '/order/placeOrder', order_data)

            if result.get('status'):
                order_id = result['data']['orderid']
                logger.info(
                    f"ANGEL ORDER: {order.action} {order.quantity}x {order.symbol} "
                    f"@ {order.order_type} (ID: {order_id})"
                )
                return OrderResponse(
                    order_id=str(order_id),
                    status='PENDING',
                    symbol=order.symbol,
                    quantity=order.quantity,
                    action=order.action,
                    price=order.price or 0,
                    raw_response=result['data']
                )
            else:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"AngelOne order rejected: {error_msg}")
                return OrderResponse(
                    order_id='',
                    status='REJECTED',
                    symbol=order.symbol,
                    quantity=order.quantity,
                    action=order.action,
                    price=order.price or 0,
                    error=error_msg
                )

        except Exception as e:
            logger.error(f"AngelOne place_order failed: {e}")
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
            data = {'orderid': order_id}
            if new_quantity:
                data['quantity'] = str(new_quantity)
            if new_price:
                data['price'] = str(new_price)
            result = self._api_request('POST', '/order/modifyOrder', data)
            return result.get('status', False)
        except Exception as e:
            logger.error(f"AngelOne modify_order failed: {e}")
            return False

    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        self._ensure_connected()
        try:
            result = self._api_request('POST', '/order/cancelOrder',
                                       {'orderid': order_id})
            return result.get('status', False)
        except Exception as e:
            logger.error(f"AngelOne cancel_order failed: {e}")
            return False

    def get_positions(self) -> List[Position]:
        """Get current positions."""
        self._ensure_connected()
        try:
            result = self._api_request('GET', '/portfolio/getPositions')
            if not result.get('status'):
                return []

            positions = []
            for p in result.get('data', []):
                qty = int(p.get('netqty', 0))
                if qty != 0:
                    avg_price = float(p.get('avgbuyprice', 0))
                    ltp = float(p.get('ltp', 0))
                    positions.append(Position(
                        symbol=p.get('tradingsymbol', ''),
                        quantity=qty,
                        average_price=avg_price,
                        current_price=ltp,
                        pnl=float(p.get('pnl', 0)),
                        pnl_percent=(
                            (ltp - avg_price) / avg_price * 100
                            if avg_price > 0 else 0
                        ),
                        product=p.get('producttype', 'MIS'),
                        exchange=p.get('exchange', 'NSE')
                    ))
            return positions
        except Exception as e:
            logger.error(f"AngelOne get_positions failed: {e}")
            return []

    def get_holdings(self) -> List[Holding]:
        """Get holdings."""
        self._ensure_connected()
        try:
            result = self._api_request('GET', '/portfolio/getHoldings')
            if not result.get('status'):
                return []
            return [
                Holding(
                    symbol=h.get('tradingsymbol', ''),
                    quantity=int(h.get('quantity', 0)),
                    average_price=float(h.get('avgprice', 0)),
                    current_price=float(h.get('ltp', 0)),
                    pnl=float(h.get('pnl', 0)),
                    exchange=h.get('exchange', 'NSE'),
                    isin=h.get('isin', '')
                )
                for h in result.get('data', [])
            ]
        except Exception as e:
            logger.error(f"AngelOne get_holdings failed: {e}")
            return []

    def get_balance(self) -> AccountBalance:
        """Get account balance."""
        self._ensure_connected()
        try:
            positions = self.get_positions()
            invested = sum(p.average_price * abs(p.quantity) for p in positions)
            return AccountBalance(
                cash=0,
                invested=invested,
                total=invested
            )
        except Exception as e:
            logger.error(f"AngelOne get_balance failed: {e}")
            return AccountBalance(cash=0, invested=0, total=0)

    def get_order_status(self, order_id: str) -> dict:
        """Get order status."""
        self._ensure_connected()
        try:
            result = self._api_request('POST', '/order/getOrderBook',
                                       {'orderid': order_id})
            if result.get('status') and result.get('data'):
                return result['data'][0]
            return {'order_id': order_id, 'status': 'UNKNOWN'}
        except Exception as e:
            logger.error(f"AngelOne get_order_status failed: {e}")
            return {'order_id': order_id, 'status': 'ERROR', 'error': str(e)}

    def get_quote(self, symbols: list) -> dict:
        """Get LTP quotes."""
        self._ensure_connected()
        try:
            tokens = [self._get_symbol_token(s) for s in symbols]
            result = self._api_request('POST', '/market/quote/ltp',
                                       {'tokens': tokens})
            return result.get('data', {}) if result.get('status') else {}
        except Exception as e:
            logger.error(f"AngelOne get_quote failed: {e}")
            return {}

    @property
    def ws_connected(self):
        return self._ws_connected
