import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock

from fastapi import HTTPException, Request

from app.config import settings

MAX_KEYS = 10_000


class RateLimiter:
    """Allow at most `limit` hits per `window` seconds for each key.

    Kept in memory, so it suits a single process and resets on restart.
    """

    def __init__(
        self, limit: int, window: float = 60, clock: Callable[[], float] = time.monotonic
    ):
        self.limit = limit
        self.window = window
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        now = self._clock()
        with self._lock:
            if len(self._hits) > MAX_KEYS:
                self._prune(now)
            hits = self._hits[key]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True

    def _prune(self, now: float) -> None:
        stale = [
            key
            for key, hits in self._hits.items()
            if not hits or now - hits[-1] >= self.window
        ]
        for key in stale:
            del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


general_limiter = RateLimiter(settings.client_requests_per_minute)
ai_limiter = RateLimiter(settings.client_checks_per_minute)
ai_minute_budget = RateLimiter(settings.global_ai_calls_per_minute)
ai_day_budget = RateLimiter(settings.global_ai_calls_per_day, 86_400)


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce(limiter: RateLimiter, request: Request) -> None:
    if not limiter.allow(client_key(request)):
        raise HTTPException(429, "Too many requests. Please wait a moment and try again.")


def limit_general(request: Request) -> None:
    _enforce(general_limiter, request)


def limit_ai(request: Request) -> None:
    _enforce(ai_limiter, request)


def ai_budget_available() -> bool:
    """Global cap on live Gemini calls made while a learner waits."""
    return ai_minute_budget.allow("ai") and ai_day_budget.allow("ai")


def reset_all() -> None:
    for limiter in (general_limiter, ai_limiter, ai_minute_budget, ai_day_budget):
        limiter.reset()