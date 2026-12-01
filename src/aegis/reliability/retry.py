import random
import time

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class RetryExhaustedError(Exception):
    pass


def retry(
    operation: Callable[[], T],
    *,
    retryable_exceptions: tuple[type[Exception], ...],
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 5.0,
    jitter: float = 0.2,
) -> T:

    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    for attempt in range(max_attempts):

        try:
            return operation()

        except retryable_exceptions as exc:

            last_attempt = attempt == max_attempts - 1

            if last_attempt:
                raise RetryExhaustedError(
                    f"Operation failed after {max_attempts} attempts"
                ) from exc

            delay = min(
                max_delay,
                base_delay * (2 ** attempt)
            )

            delay += random.uniform(0, jitter)

            time.sleep(delay)

    raise RetryExhaustedError("Unexpected retry failure")