"""
Simple in-memory rate limiting per IP address.
"""
import logging
import time
from collections import defaultdict
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    In-memory rate limiter: tracks requests per IP with sliding window.
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = defaultdict(list)

    def _clean_old(self, ip: str, now: float) -> None:
        cutoff = now - self.window_seconds
        self.requests[ip] = [t for t in self.requests[ip] if t > cutoff]

    def is_allowed(self, ip: str) -> Tuple[bool, int]:
        """
        Check if IP is allowed. Returns (allowed, remaining_requests).
        """
        now = time.time()
        self._clean_old(ip, now)
        count = len(self.requests[ip])
        if count >= self.max_requests:
            return False, 0
        self.requests[ip].append(now)
        return True, self.max_requests - count - 1

    def reset(self, ip: str) -> None:
        """Reset rate limit for an IP."""
        if ip in self.requests:
            del self.requests[ip]


rate_limiter_ingest = RateLimiter(max_requests=5, window_seconds=60)
rate_limiter_query = RateLimiter(max_requests=30, window_seconds=60)
