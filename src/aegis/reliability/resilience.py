"""Composes timeouts, retries, rate limits and circuit breaking for one dependency."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from pydantic import BaseModel, ConfigDict, Field

from aegis.reliability.circuit_breaker import CircuitBreaker
from aegis.reliability.rate_limiter import AsyncRateLimiter
from aegis.reliability.retry import DEFAULT_RETRYABLE, retry_async
from aegis.reliability.timeouts import with_timeout

T = TypeVar("T")


class ReliabilityPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    timeout_seconds: float | None = Field(default=30.0, gt=0)
    max_attempts: int = Field(default=3, ge=1)
    base_delay_seconds: float = Field(default=0.5, ge=0)
    max_delay_seconds: float = Field(default=5.0, ge=0)
    requests_per_minute: int | None = Field(default=None, ge=1)
    max_concurrent: int = Field(default=5, ge=1)
    failure_threshold: int = Field(default=3, ge=1)
    recovery_timeout_seconds: float = Field(default=30.0, ge=0)


class ResilientExecutor:
    """circuit breaker -> retry -> rate limit -> concurrency limit -> timeout."""

    def __init__(
        self,
        policy: ReliabilityPolicy,
        *,
        retryable: tuple[type[BaseException], ...] = DEFAULT_RETRYABLE,
    ):
        self.policy = policy
        self.retryable = retryable
        self.breaker = CircuitBreaker(
            failure_threshold=policy.failure_threshold,
            recovery_timeout=policy.recovery_timeout_seconds,
            # Only transient infrastructure failures open the circuit.
            trip_on=retryable,
        )
        self.rate_limiter = (
            AsyncRateLimiter(policy.requests_per_minute)
            if policy.requests_per_minute
            else None
        )
        self._semaphore = asyncio.Semaphore(policy.max_concurrent)

    async def run(
        self,
        operation: Callable[[], Awaitable[T]],
        *,
        idempotent: bool = True,
    ) -> T:
        async def attempt() -> T:
            if self.rate_limiter is not None:
                await self.rate_limiter.acquire()

            async with self._semaphore:
                return await with_timeout(operation, self.policy.timeout_seconds)

        async def guarded() -> T:
            # Non-idempotent operations (e.g. remediation) are never retried.
            if not idempotent or self.policy.max_attempts == 1:
                return await attempt()

            return await retry_async(
                attempt,
                retryable=self.retryable,
                max_attempts=self.policy.max_attempts,
                base_delay=self.policy.base_delay_seconds,
                max_delay=self.policy.max_delay_seconds,
            )

        return await self.breaker.call(guarded)
