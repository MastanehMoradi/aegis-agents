# from typing import Any

# from aegis.reliability.concurrency import (
#     LLMConcurrencyLimiter,
# )
# from aegis.reliability.rate_limiter import (
#     AsyncRateLimiter,
# )
# from aegis.reliability.token_budget import (
#     TokenBudget,
#     TokenUsage,
# )


# class ReliableLLMClient:

#     def __init__(
#         self,
#         llm: Any,
#         concurrency_limiter: LLMConcurrencyLimiter,
#         rate_limiter: AsyncRateLimiter,
#     ):
#         self.llm = llm
#         self.concurrency_limiter = concurrency_limiter
#         self.rate_limiter = rate_limiter

#     async def ainvoke(
#         self,
#         messages: list,
#         *,
#         budget: TokenBudget | None = None,
#     ):

#         # Check budget before sending the request.
#         if budget is not None:
#             budget.check()

#         # Respect provider request-rate limits.
#         await self.rate_limiter.acquire()

#         # Limit simultaneous requests.
#         response = await self.concurrency_limiter.invoke(
#             self.llm,
#             messages,
#         )

#         # Extract usage from the LangChain response.
#         usage = self._extract_usage(response)

#         # Record usage against this incident's budget.
#         if budget is not None and usage is not None:
#             budget.record(usage)

#         return response

#     @staticmethod
#     def _extract_usage(response: Any) -> TokenUsage | None:

#         # Standard LangChain AIMessage response.
#         metadata = getattr(
#             response,
#             "usage_metadata",
#             None,
#         )

#         # Some structured-output configurations return
#         # a dictionary containing raw and parsed responses.
#         if isinstance(response, dict):
#             raw_response = response.get("raw")

#             if raw_response is not None:
#                 metadata = getattr(
#                     raw_response,
#                     "usage_metadata",
#                     None,
#                 )

#         if not metadata:
#             return None

#         return TokenUsage(
#             input_tokens=metadata.get("input_tokens", 0),
#             output_tokens=metadata.get("output_tokens", 0),
#         )


import asyncio
import random
import time

from aegis.llm.base import BaseLLMProviderAdapter
from aegis.llm.errors import ProviderUnavailableError
from aegis.llm.schemas import LLMResponse
from aegis.observability.metrics import AegisMetrics
from aegis.reliability.circuit_breaker import (
    CircuitBreaker,
)
from aegis.reliability.concurrency import (
    LLMConcurrencyLimiter,
)
from aegis.reliability.rate_limiter import (
    AsyncRateLimiter,
)
from aegis.reliability.token_budget import (
    TokenBudget,
    TokenUsage,
)


class ReliableLLMClient:

    def __init__(
        self,
        adapter: BaseLLMProviderAdapter,
        *,
        provider: str,
        model_name: str,
        concurrency_limiter: LLMConcurrencyLimiter,
        rate_limiter: AsyncRateLimiter,
        breaker: CircuitBreaker,
        metrics: AegisMetrics | None = None,
    ):
        self.adapter = adapter
        self.provider = provider
        self.model_name = model_name
        self.concurrency_limiter = concurrency_limiter
        self.rate_limiter = rate_limiter
        self.breaker = breaker
        self.metrics = metrics

    async def ainvoke(
        self,
        messages: list,
        *,
        budget: TokenBudget | None = None,
        response_schema: type | None = None,
        tools: list | None = None,
    ) -> LLMResponse:

        if budget is not None:
            budget.check()

        async def operation():

            await self.rate_limiter.acquire()

            return await self.concurrency_limiter.invoke(
                self.adapter,
                messages,
                output_schema=response_schema,
                tools=tools,
            )

        attributes = {
            "provider": self.provider,
            "model": self.model_name,
        }

        if self.metrics is not None:
            self.metrics.llm_requests.add(1, attributes=attributes)

        start_time = time.perf_counter()

        try:
            # Circuit breaker wraps the retry mechanism.
            response = await self._call_with_protection(
                operation
            )
        except Exception as exc:
            if self.metrics is not None:
                self.metrics.llm_errors.add(1, attributes=attributes)

            raise ProviderUnavailableError(
                f"{self.provider}/{self.model_name}: {exc}"
            ) from exc

        if self.metrics is not None:
            self.metrics.llm_duration.record(
                time.perf_counter() - start_time,
                attributes=attributes,
            )

        usage = self._extract_usage(response)

        if usage is not None:
            if budget is not None:
                budget.record(usage)

            if self.metrics is not None:
                self.metrics.llm_tokens.add(
                    usage.total_tokens,
                    attributes=attributes,
                )

        return response

    async def _call_with_protection(self, operation):

        async def retry_operation():
            return await retry_async(
                operation,
                retryable_exceptions=(TimeoutError,),
                max_attempts=3,
                base_delay=0.5,
            )

        return await self.breaker.async_call(
            retry_operation
        )

    @staticmethod
    def _extract_usage(response: LLMResponse) -> TokenUsage | None:

        if not response.usage:
            return None

        return TokenUsage(
            input_tokens=response.usage.get("input_tokens", 0),
            output_tokens=response.usage.get("output_tokens", 0),
        )


async def retry_async(
    operation,
    *,
    retryable_exceptions,
    max_attempts=3,
    base_delay=0.5,
    max_delay=5.0,
    jitter=0.2,
):

    for attempt in range(max_attempts):

        try:
            return await operation()

        except retryable_exceptions:

            if attempt == max_attempts - 1:
                raise

            delay = min(
                max_delay,
                base_delay * (2 ** attempt),
            )

            delay += random.uniform(0, jitter)

            await asyncio.sleep(delay)