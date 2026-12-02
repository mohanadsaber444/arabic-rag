import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import HTTPException, Request


class RateLimiter:
    """Sliding-window limiter kept in memory (one process; use the reverse proxy for more)."""

    def __init__(
        self, limit: int, window_s: float = 60.0, clock: Callable[[], float] = time.monotonic
    ):
        self.limit, self.window, self._clock = limit, window_s, clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = self._clock()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            raise HTTPException(
                status_code=429,
                detail="Too many requests",
                headers={"Retry-After": str(int(self.window))},
            )
        hits.append(now)


def limit_by_client(limiter: RateLimiter) -> Callable[[Request], None]:
    def dependency(request: Request) -> None:
        limiter.check(request.client.host if request.client else "unknown")

    return dependency


upload_limit = limit_by_client(RateLimiter(limit=10))
query_limit = limit_by_client(RateLimiter(limit=30))
