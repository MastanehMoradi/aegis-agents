import pytest

from src.aegis.agent.retry import retry


def test_retries_then_succeeds(monkeypatch):
    calls = 0
    delays = []

    def fake_sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr(
        "src.aegis.agent.retry.time.sleep",
        fake_sleep,
    )
    monkeypatch.setattr(
        "src.aegis.agent.retry.random.uniform",
        lambda a, b: 0,
    )

    def flaky_operation():
        nonlocal calls
        calls += 1

        if calls < 3:
            raise TimeoutError("Temporary failure")

        return {"status": "healthy"}

    result = retry(
        flaky_operation,
        retryable_exceptions=(TimeoutError,),
        max_attempts=3,
    )

    assert result == {"status": "healthy"}
    assert calls == 3
    assert delays == [0.5, 1.0]


def test_stops_after_max_attempts():
    calls = 0

    def failing_operation():
        nonlocal calls
        calls += 1
        raise TimeoutError("Still unavailable")

    with pytest.raises(TimeoutError):
        retry(
            failing_operation,
            retryable_exceptions=(TimeoutError,),
            max_attempts=3,
        )

    assert calls == 3


def test_does_not_retry_non_retryable_exception():
    calls = 0

    def invalid_operation():
        nonlocal calls
        calls += 1
        raise ValueError("Invalid input")

    with pytest.raises(ValueError):
        retry(
            invalid_operation,
            retryable_exceptions=(TimeoutError,),
            max_attempts=3,
        )

    assert calls == 1