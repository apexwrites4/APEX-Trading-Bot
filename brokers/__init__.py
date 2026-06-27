#!/usr/bin/env python3
"""
APEX v7.0 — Broker Interface (Abstract Base)
All brokers must implement this interface.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class OrderRequest:
    symbol: str
    action: str  # 'BUY' or 'SELL'
    quantity: int
    price: Optional[float] = None
    order_type: str = 'MARKET'  # 'MARKET', 'LIMIT', 'SL', 'SL-M'
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    product: str = 'MIS'  # 'MIS', 'CNC', 'NRML', 'BO', 'CO'
    exchange: str = 'NSE'
    validity: str = 'DAY'
    tag: str = 'APEX'


@dataclass
class OrderResponse:
    order_id: str
    status: str  # 'FILLED', 'REJECTED', 'PENDING', 'CANCELLED', 'ERROR'
    symbol: str
    quantity: int
    action: str
    price: float
    filled_price: float = 0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    error: str = ''
    raw_response: Any = None


@dataclass
class Position:
    symbol: str
    quantity: int
    average_price: float
    current_price: float = 0
    pnl: float = 0
    pnl_percent: float = 0
    product: str = 'MIS'
    exchange: str = 'NSE'
    entry_time: str = ''


@dataclass
class Holding:
    symbol: str
    quantity: int
    average_price: float
    current_price: float = 0
    pnl: float = 0
    exchange: str = 'NSE'
    isin: str = ''


@dataclass
class AccountBalance:
    cash: float
    invested: float
    total: float
    margin_available: float = 0
    margin_used: float = 0


class BrokerInterface(ABC):
    """Abstract base class for all broker adapters."""

    def __init__(self, name: str, mode: str = 'paper'):
        self.name = name
        self.mode = mode
        self.connected = False
        self._connection_info = {}

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to broker."""
        pass

    @abstractmethod
    def disconnect(self):
        """Disconnect from broker."""
        pass

    @abstractmethod
    def place_order(self, order: OrderRequest) -> OrderResponse:
        """Place an order."""
        pass

    @abstractmethod
    def modify_order(self, order_id: str, new_quantity: int = None,
                     new_price: float = None) -> bool:
        """Modify an existing order."""
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        pass

    @abstractmethod
    def get_positions(self) -> List[Position]:
        """Get current day positions."""
        pass

    @abstractmethod
    def get_holdings(self) -> List[Holding]:
        """Get long-term holdings."""
        pass

    @abstractmethod
    def get_balance(self) -> AccountBalance:
        """Get account balance."""
        pass

    @abstractmethod
    def get_order_status(self, order_id: str) -> Dict:
        """Get status of a specific order."""
        pass

    def is_live(self) -> bool:
        return self.mode == 'live'

    def health_check(self) -> bool:
        """Quick connectivity check."""
        return self.connected
