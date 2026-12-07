import asyncio

import pytest

from aegis.reliability.budgets import BudgetExceededError, TenantQuota, TenantQuotaExceeded, TenantQuotaService, TokenBudget
from aegis.reliability.circuit_breaker import CircuitBreaker, CircuitOpenError, CircuitState
from aegis.reliability import rate_limiter as rate_limiter_module
from aegis.reliability.rate_limiter import AsyncRateLimiter
from aegis.reliability.resilience import ReliabilityPolicy, ResilientExecutor
from aegis.reliability.retry import retry_async
from aegis.reliability.timeouts import OperationTimeoutError, with_timeout


async def _no_sleep(_):
    return None


async def test_retry_recovers_from_transient_errors():
    attempts = []

    async def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise ConnectionError("blip")
        return "ok"

    assert await retry_async(flaky, max_attempts=3, sleep=_no_sleep) == "ok"
    assert len(attempts) == 3


async def test_retry_does_not_retry_non_transient_errors():
    attempts = []

    async def broken():
        attempts.append(1)
        raise ValueError("bad input")

    with pytest.raises(ValueError):
        await retry_async(broken, max_attempts=3, sleep=_no_sleep)
    assert len(attempts) == 1


async def test_timeout_raises_timeout_error():
    async def slow():
        await asyncio.sleep(1)

    with pytest.raises(OperationTimeoutError):
        await with_timeout(slow, 0.01)


async def test_circuit_opens_after_threshold_and_recovers():
    now = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=10, clock=lambda: now[0])

    async def fail():
        raise ConnectionError()

    async def succeed():
        return "ok"

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await breaker.call(fail)

    assert breaker.state == CircuitState.OPEN
    with pytest.raises(CircuitOpenError):
        await breaker.call(succeed)

    now[0] = 11
    assert await breaker.call(succeed) == "ok"
    assert breaker.state == CircuitState.CLOSED


async def test_business_errors_do_not_open_the_circuit():
    breaker = CircuitBreaker(failure_threshold=1, trip_on=(ConnectionError,))

    async def not_found():
        raise ValueError("service not found")

    for _ in range(3):
        with pytest.raises(ValueError):
            await breaker.call(not_found)

    assert breaker.state == CircuitState.CLOSED


async def test_non_idempotent_operations_are_not_retried():
    executor = ResilientExecutor(ReliabilityPolicy(max_attempts=3, base_delay_seconds=0))
    attempts = []

    async def remediation():
        attempts.append(1)
        raise ConnectionError()

    with pytest.raises(ConnectionError):
        await executor.run(remediation, idempotent=False)
    assert len(attempts) == 1


def test_token_budget_enforces_tokens_and_cost():
    budget = TokenBudget(max_tokens=100, max_cost_usd=0.01)
    budget.record(50, 0.005)
    budget.check()

    budget.record(10, 0.006)
    with pytest.raises(BudgetExceededError, match="Cost"):
        budget.check()


def test_tenant_quota_denies_when_window_exhausted():
    service = TenantQuotaService(default_quota=TenantQuota(max_tokens_per_window=1_000))

    first = service.reserve("tenant-a", 800)
    service.commit(first, 800)

    with pytest.raises(TenantQuotaExceeded):
        service.reserve("tenant-a", 800)
    assert service.reserve("tenant-b", 800)


async def test_rate_limiter_allows_burst_then_waits_for_refill(monkeypatch):
    now = [0.0]
    waits = []

    async def fake_sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(rate_limiter_module.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(rate_limiter_module.asyncio, "sleep", fake_sleep)
    limiter = AsyncRateLimiter(requests_per_minute=60)

    for _ in range(60):
        await limiter.acquire()
    assert waits == []

    await limiter.acquire()
    assert waits == [pytest.approx(1.0)]


async def test_executor_caps_concurrent_calls():
    executor = ResilientExecutor(ReliabilityPolicy(max_concurrent=2, timeout_seconds=None))
    active, peak = 0, 0

    async def call():
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1

    await asyncio.gather(*(executor.run(call) for _ in range(6)))

    assert peak == 2


async def test_executor_retries_timeouts_then_gives_up():
    executor = ResilientExecutor(
        ReliabilityPolicy(timeout_seconds=0.01, max_attempts=2, base_delay_seconds=0, max_delay_seconds=0)
    )
    attempts = []

    async def hang():
        attempts.append(1)
        await asyncio.sleep(1)

    with pytest.raises(OperationTimeoutError):
        await executor.run(hang)
    assert len(attempts) == 2
