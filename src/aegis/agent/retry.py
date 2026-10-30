import random
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def retry(
    operation: Callable[[], T],
    *,
    retryable_exceptions: tuple[type[Exception], ...],
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 4.0,
) -> T:
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(max_attempts):
        try:
            return operation()
        except retryable_exceptions:
            if attempt == max_attempts - 1:
                raise

            delay = min(base_delay * (2**attempt), max_delay)
            delay += random.uniform(0, delay * 0.1)
            time.sleep(delay)

    raise RuntimeError("Unreachable")