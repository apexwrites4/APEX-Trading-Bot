#!/usr/bin/env python3
"""
APEX v7.0 — Broker Factory
Creates the correct broker instance based on config.
"""
from brokers import BrokerInterface
from brokers.paper import PaperBroker
from brokers.zerodha import KiteBroker
from brokers.angelone import AngelOneBroker
from utils.logger import get_logger
import config

logger = get_logger('broker_factory')


class BrokerFactory:
    """Factory to create broker instances."""

    _instances = {}

    @classmethod
    def create(cls, broker_type: str = None,
               **kwargs) -> BrokerInterface:
        """
        Create a broker instance.
        
        Args:
            broker_type: 'paper', 'zerodha', 'angelone'
            **kwargs: broker-specific parameters
            
        Returns:
            BrokerInterface instance
        """
        broker_type = broker_type or config.BROKER

        # Return cached instance if paper broker
        if broker_type == 'paper' and 'paper' in cls._instances:
            return cls._instances['paper']

        if broker_type == 'paper':
            broker = PaperBroker(
                initial_cash=kwargs.get('initial_cash', config.CAPITAL)
            )
        elif broker_type == 'zerodha':
            broker = KiteBroker(
                api_key=kwargs.get('api_key', config.ZERODHA_API_KEY),
                api_secret=kwargs.get('api_secret', config.ZERODHA_API_SECRET),
                access_token=kwargs.get('access_token', config.ZERODHA_ACCESS_TOKEN)
            )
        elif broker_type == 'angelone':
            broker = AngelOneBroker(
                api_key=kwargs.get('api_key', config.ANGELONE_API_KEY),
                client_code=kwargs.get('client_code', config.ANGELONE_CLIENT_CODE),
                password=kwargs.get('password', config.ANGELONE_PASSWORD),
                totp_secret=kwargs.get('totp_secret', config.ANGELONE_TOTP_SECRET)
            )
        else:
            raise ValueError(f"Unknown broker type: {broker_type}")

        if broker_type == 'paper':
            cls._instances['paper'] = broker

        logger.info(f"Broker created: {broker.name} (mode={broker.mode})")
        return broker

    @classmethod
    def reset(cls):
        """Reset all cached instances."""
        cls._instances.clear()
