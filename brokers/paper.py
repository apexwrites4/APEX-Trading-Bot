#!/usr/bin/env python3
"""
APEX v7.1 — Paper Broker (Default Mode)
Virtual order execution with realistic fill simulation. Thread-safe.
"""
import uuid
import random
import threading
import time
from typing import List

from brokers import (
    BrokerInterface, OrderRequest, OrderResponse,
    Position, Holding, AccountBalance
)
from utils.logger import get_logger

logger = get_logger('paper_broker')


class PaperBroker(BrokerInterface):
    """Paper trading broker — virtual execution, no real orders. Thread-safe."""

    def __init__(self, initial_cash: float = 10000000):
        super().__init__(name='PaperBroker', mode='paper')
        self.cash = initial_cash
        self.initial_cash = initial_cash
        self._positions = {}  # symbol -> {qty, avg_price}
        self._orders = []
        self._trade_log = []
        self.connected = True
        self._slippage_pct = 0.001  # 0.1% slippage simulation
        self._lock = threading.Lock()

    def connect(self) -> bool:
        self.connected = True
        logger.info(f"PaperBroker connected | Cash: ₹{self.cash:,.2f}")
        return True

    def disconnect(self):
        self.connected = False

    def place_order(self, order: OrderRequest) -> OrderResponse:
        """Simulate order fill with micro-slippage. Thread-safe."""
        order_id = f"PAPER-{uuid.uuid4().hex[:8].upper()}"

        if order.quantity <= 0:
            return OrderResponse(
                order_id=order_id,
                status='REJECTED',
                symbol=order.symbol,
                quantity=order.quantity,
                action=order.action,
                price=order.price or 0,
                error='Quantity must be positive'
            )

        # Simulate slippage
        fill_price = order.price if order.price else 0
        if fill_price > 0:
            slippage = fill_price * self._slippage_pct * random.choice([-1, 1])
            fill_price = round(fill_price + slippage, 2)

        if fill_price <= 0:
            return OrderResponse(
                order_id=order_id,
                status='REJECTED',
                symbol=order.symbol,
                quantity=order.quantity,
                action=order.action,
                price=0,
                error='Invalid price'
            )

        cost = fill_price * order.quantity

        with self._lock:
            if order.action == 'BUY':
                if cost > self.cash:
                    return OrderResponse(
                        order_id=order_id,
                        status='REJECTED',
                        symbol=order.symbol,
                        quantity=order.quantity,
                        action=order.action,
                        price=fill_price,
                        error=f'Insufficient cash. Need ₹{cost:,.2f}, have ₹{self.cash:,.2f}'
                    )
                self.cash -= cost
                pos = self._positions.get(order.symbol, {'qty': 0, 'avg_price': 0})
                total_qty = pos['qty'] + order.quantity
                if total_qty > 0:
                    pos['avg_price'] = round(
                        (pos['avg_price'] * pos['qty'] + fill_price * order.quantity) / total_qty, 2
                    )
                pos['qty'] = total_qty
                self._positions[order.symbol] = pos

            elif order.action == 'SELL':
                pos = self._positions.get(order.symbol, {'qty': 0})
                if pos['qty'] < order.quantity:
                    return OrderResponse(
                        order_id=order_id,
                        status='REJECTED',
                        symbol=order.symbol,
                        quantity=order.quantity,
                        action=order.action,
                        price=fill_price,
                        error=f'Insufficient position. Have {pos["qty"]}, want to sell {order.quantity}'
                    )
                self.cash += cost
                pos['qty'] -= order.quantity
                if pos['qty'] <= 0:
                    self._positions.pop(order.symbol, None)
                else:
                    self._positions[order.symbol] = pos

            # Log trade
            trade_record = {
                'order_id': order_id,
                'symbol': order.symbol,
                'action': order.action,
                'quantity': order.quantity,
                'price': fill_price,
                'slippage': slippage if order.price else 0,
                'timestamp': time.time()
            }
            self._trade_log.append(trade_record)
            self._orders.append(trade_record)

        logger.info(
            f"PAPER FILL: {order.action} {order.quantity}x {order.symbol} "
            f"@ ₹{fill_price:.2f} (ID: {order_id})"
        )

        return OrderResponse(
            order_id=order_id,
            status='FILLED',
            symbol=order.symbol,
            quantity=order.quantity,
            action=order.action,
            price=fill_price,
            filled_price=fill_price
        )

    def modify_order(self, order_id: str, new_quantity: int = None,
                     new_price: float = None) -> bool:
        logger.info(f"PaperBroker: Order modify not applicable in paper mode")
        return True

    def cancel_order(self, order_id: str) -> bool:
        logger.info(f"PaperBroker: Order cancel not applicable in paper mode")
        return True

    def get_positions(self) -> List[Position]:
        with self._lock:
            positions = []
            for symbol, pos in self._positions.items():
                if pos['qty'] > 0:
                    positions.append(Position(
                        symbol=symbol,
                        quantity=pos['qty'],
                        average_price=pos['avg_price'],
                        current_price=pos['avg_price'],
                        pnl=0,
                        product='MIS'
                    ))
            return positions

    def get_holdings(self) -> List[Holding]:
        return []

    def get_balance(self) -> AccountBalance:
        with self._lock:
            invested = sum(
                pos['qty'] * pos['avg_price']
                for pos in self._positions.values()
            )
            return AccountBalance(
                cash=round(self.cash, 2),
                invested=round(invested, 2),
                total=round(self.cash + invested, 2)
            )

    def get_order_status(self, order_id: str) -> dict:
        for order in self._orders:
            if order['order_id'] == order_id:
                return {**order, 'status': 'FILLED'}
        return {'order_id': order_id, 'status': 'UNKNOWN'}

    def get_trade_log(self) -> list:
        with self._lock:
            return list(self._trade_log)

    def reset(self):
        """Reset paper account to initial state."""
        with self._lock:
            self.cash = self.initial_cash
            self._positions = {}
            self._orders = []
            self._trade_log = []
        logger.info("PaperBroker reset to initial state")
