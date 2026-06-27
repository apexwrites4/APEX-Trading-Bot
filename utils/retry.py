#!/usr/bin/env python3
"""
APEX v7.1 — Retry Logic, Rate Limiting, Circuit Breaker
"""
import time
import threading
import functools
from enum import Enum

import config
from utils.logger import get_logger

logger = get_logger('retry')

# Exceptions that should NEVER be retried
NON_RETRYABLE = (KeyboardInterrupt, SystemExit, ValueError, TypeError, AttributeError, KeyError)


class CircuitState(Enum):
    CLOSED = 'closed'
    OPEN = 'open'
    HALF_OPEN = 'half_open'


class CircuitBreaker:
    """Circuit breaker to prevent cascading failures."""

    def __init__(self, name='default', threshold=None, timeout=None):
        self.name = name
        self.threshold = threshold or config.CIRCUIT_BREAKER_THRESHOLD
        self.timeout = timeout or config.CIRCUIT_BREAKER_TIMEOUT
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0
        self._lock = threading.Lock()

    def call(self, func, *args, **kwargs):
        with self._lock:
            if self.state == CircuitState.OPEN:
                if time.time() - self.last_failure_time >= self.timeout:
                    self.state = CircuitState.HALF_OPEN
                    logger.info(f"Circuit [{self.name}] → HALF_OPEN")
                else:
                    raise CircuitBreakerOpenError(
                        f"Circuit [{self.name}] is OPEN. Retry in "
                        f"{self.timeout - (time.time() - self.last_failure_time):.0f}s"
                    )

        try:
            result = func(*args, **kwargs)
            with self._lock:
                if self.state == CircuitState.HALF_OPEN:
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    logger.info(f"Circuit [{self.name}] → CLOSED")
            return result
        except NON_RETRYABLE:
            raise
        except Exception as e:
            with self._lock:
                self.failure_count += 1
                self.last_failure_time = time.time()
                if self.failure_count >= self.threshold:
                    self.state = CircuitState.OPEN
                    logger.warning(
                        f"Circuit [{self.name}] → OPEN "
                        f"(failures={self.failure_count})"
                    )
            raise

    def reset(self):
        with self._lock:
            self.state = CircuitState.CLOSED
            self.failure_count = 0


class CircuitBreakerOpenError(Exception):
    pass


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, max_per_second=None):
        self.max_per_second = max_per_second or config.RATE_LIMIT_PER_SECOND
        self._tokens = float(self.max_per_second)
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, timeout=10.0):
        """Acquire a token. Blocks if no tokens available. Returns True if acquired."""
        deadline = time.monotonic() + timeout
        while True:
            with self._lock:
                now = time.monotonic()
                elapsed = now - self._last_refill
                self._tokens = min(
                    self.max_per_second,
                    self._tokens + elapsed * self.max_per_second
                )
                self._last_refill = now

                if self._tokens >= 1:
                    self._tokens -= 1
                    return True

            if time.monotonic() >= deadline:
                return False

            # Calculate wait time for next token
            with self._lock:
                wait = (1 - self._tokens) / self.max_per_second
            time.sleep(min(wait, deadline - time.monotonic()))


def retry(max_retries=None, delay_base=None, delay_max=None,
          exceptions=(ConnectionError, TimeoutError, OSError)):
    """Decorator: exponential backoff retry. Only retries transient errors."""
    _max = max_retries or config.MAX_RETRIES
    _base = delay_base or config.RETRY_DELAY_BASE
    _max_delay = delay_max or config.RETRY_DELAY_MAX

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, _max + 1):
                try:
                    return func(*args, **kwargs)
                except NON_RETRYABLE:
                    raise
                except exceptions as e:
                    last_exc = e
                    delay = min(_base * (2 ** (attempt - 1)), _max_delay)
                    logger.warning(
                        f"Retry {attempt}/{_max} for {func.__name__}: {e} "
                        f"(waiting {delay:.1f}s)"
                    )
                    time.sleep(delay)
                except Exception as e:
                    # Unexpected exception — don't retry
                    logger.error(f"Non-retryable error in {func.__name__}: {e}")
                    raise
            raise last_exc
        return wrapper
    return decorator


# Global instances
_global_rate_limiter = None
_global_circuit_breakers = {}
_cb_lock = threading.Lock()


def get_rate_limiter():
    global _global_rate_limiter
    if _global_rate_limiter is None:
        _global_rate_limiter = RateLimiter()
    return _global_rate_limiter


def get_circuit_breaker(name='default'):
    with _cb_lock:
        if name not in _global_circuit_breakers:
            _global_circuit_breakers[name] = CircuitBreaker(name=name)
        return _global_circuit_breakers[name]
