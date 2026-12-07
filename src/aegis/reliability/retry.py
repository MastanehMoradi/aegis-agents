import asyncio
import random
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")

DEFAULT_RETRYABLE: tuple[type[BaseException], ...] = (
    TimeoutError,
    ConnectionError,
)


async def retry_async(
    operation: Callable[[], Awaitable[T]],
    *,
    retryable: tuple[type[BaseException], ...] = DEFAULT_RETRYABLE,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 5.0,
    jitter: float = 0.2,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Retry transient failures with capped exponential backoff and jitter."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return await operation()
        except retryable:
            if attempt == max_attempts:
                raise

            delay = min(max_delay, base_delay * 2 ** (attempt - 1))
            await sleep(delay + random.uniform(0, jitter))

    raise AssertionError("unreachable")
