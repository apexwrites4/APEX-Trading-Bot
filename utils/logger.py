#!/usr/bin/env python3
"""
APEX v7.0 — Structured Logging
File rotation + console output with timestamps.
"""
import os
import logging
import sys
from logging.handlers import RotatingFileHandler

import config


def setup_logging(name='APEX'):
    """Setup structured logging with rotation."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, config.LOG_LEVEL.upper(), logging.INFO))

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-7s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # File handler with rotation
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    file_handler = RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


def get_logger(name):
    """Get a child logger."""
    return logging.getLogger(f'APEX.{name}')
