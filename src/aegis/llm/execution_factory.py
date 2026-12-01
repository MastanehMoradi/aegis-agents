from aegis.llm.base import BaseLLMProviderAdapter
from aegis.llm.config import ProviderLimits
from aegis.observability.metrics import AegisMetrics
from aegis.reliability.circuit_breaker import CircuitBreaker
from aegis.reliability.concurrency import LLMConcurrencyLimiter
from aegis.reliability.llm_client import ReliableLLMClient
from aegis.reliability.rate_limiter import AsyncRateLimiter


class ReliableExecutionFactory:

    def __init__(self, metrics: AegisMetrics | None = None):
        self.metrics = metrics

    def create(
        self,
        adapter: BaseLLMProviderAdapter,
        limits: ProviderLimits,
    ) -> ReliableLLMClient:

        # Every execution gets its own limiters and breaker.
        return ReliableLLMClient(
            adapter=adapter,
            provider=adapter.provider_name,
            model_name=adapter.model_name,
            concurrency_limiter=LLMConcurrencyLimiter(
                max_concurrent=limits.max_concurrent,
            ),
            rate_limiter=AsyncRateLimiter(
                requests_per_minute=limits.requests_per_minute,
            ),
            breaker=CircuitBreaker(
                failure_threshold=limits.failure_threshold,
                recovery_timeout=limits.recovery_timeout,
            ),
            metrics=self.metrics,
        )