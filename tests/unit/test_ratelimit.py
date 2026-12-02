import pytest
from fastapi import HTTPException

from app.api.ratelimit import RateLimiter


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_requests_over_the_limit_get_429():
    limiter = RateLimiter(limit=2, window_s=60, clock=Clock())
    limiter.check("a")
    limiter.check("a")
    with pytest.raises(HTTPException) as exc:
        limiter.check("a")
    assert exc.value.status_code == 429 and exc.value.headers["Retry-After"] == "60"


def test_the_window_slides():
    clock = Clock()
    limiter = RateLimiter(limit=1, window_s=60, clock=clock)
    limiter.check("a")
    clock.now = 61
    limiter.check("a")


def test_clients_are_independent():
    limiter = RateLimiter(limit=1, window_s=60, clock=Clock())
    limiter.check("a")
    limiter.check("b")
