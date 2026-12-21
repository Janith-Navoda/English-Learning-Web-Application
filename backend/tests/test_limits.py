from app.limits import RateLimiter


def test_allows_up_to_the_limit():
    limiter = RateLimiter(2)

    assert limiter.allow("a")
    assert limiter.allow("a")
    assert not limiter.allow("a")


def test_clients_are_counted_separately():
    limiter = RateLimiter(1)

    assert limiter.allow("a")
    assert limiter.allow("b")
    assert not limiter.allow("a")


def test_window_expires():
    now = [0.0]
    limiter = RateLimiter(1, window=60, clock=lambda: now[0])

    assert limiter.allow("a")
    assert not limiter.allow("a")
    now[0] = 61
    assert limiter.allow("a")