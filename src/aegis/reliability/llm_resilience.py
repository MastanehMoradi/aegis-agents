from typing import Any

from aegis.reliability.retry import retry
from aegis.reliability.circuit_breaker import (
    CircuitBreaker,
)


def reliable_llm_call(
    llm: Any,
    messages: list,
    breaker: CircuitBreaker,
):

    def operation():
        return llm.invoke(messages)

    return breaker.call(
        lambda: retry(
            operation,
            retryable_exceptions=(TimeoutError,),
            max_attempts=3,
            base_delay=0.5,
        )
    )