import time

from enum import Enum
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    pass


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 10,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.failure_count = 0
        self.state = CircuitState.CLOSED
        self.opened_at = None

    def call(
        self,
        operation: Callable[[], T],
    ) -> T:

        if self.state == CircuitState.OPEN:

            elapsed = time.monotonic() - self.opened_at

            if elapsed < self.recovery_timeout:
                raise CircuitOpenError(
                    "Circuit is temporarily open"
                )

            self.state = CircuitState.HALF_OPEN

        try:

            result = operation()

            self.failure_count = 0
            self.state = CircuitState.CLOSED
            self.opened_at = None

            return result

        except Exception:

            self.failure_count += 1

            if (
                self.state == CircuitState.HALF_OPEN
                or self.failure_count >= self.failure_threshold
            ):
                self.state = CircuitState.OPEN
                self.opened_at = time.monotonic()

            raise

    async def async_call(
        self,
        operation: Callable[[], Awaitable[T]],
    ) -> T:

        if self.state == CircuitState.OPEN:

            elapsed = time.monotonic() - self.opened_at

            if elapsed < self.recovery_timeout:
                raise CircuitOpenError(
                    "Circuit is temporarily open"
                )

            self.state = CircuitState.HALF_OPEN

        try:

            result = await operation()

            self.failure_count = 0
            self.state = CircuitState.CLOSED
            self.opened_at = None

            return result

        except Exception:

            self.failure_count += 1

            if (
                self.state == CircuitState.HALF_OPEN
                or self.failure_count >= self.failure_threshold
            ):
                self.state = CircuitState.OPEN
                self.opened_at = time.monotonic()

            raise