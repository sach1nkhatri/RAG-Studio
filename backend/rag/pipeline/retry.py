"""
Exponential backoff helper for per-stage retries.
"""

import logging
import time
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def with_retry(
    fn: Callable[[], T],
    max_attempts: int = 3,
    backoff_base: float = 2.0,
    backoff_max: float = 30.0,
    log_context: str = "",
) -> T:
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            if attempt == max_attempts:
                raise
            delay = min(backoff_max, backoff_base ** attempt)
            logger.warning(
                "%s attempt %s/%s failed: %s; retrying in %.1fs",
                log_context or "Operation",
                attempt,
                max_attempts,
                e,
                delay,
            )
            time.sleep(delay)
    raise last_exc
