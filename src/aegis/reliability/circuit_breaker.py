import time
from collections.abc import Awaitable, Callable
from enum import Enum
from typing import TypeVar

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    pass


class CircuitBreaker:
    """Opens after repeated infrastructure failures.

    Only exceptions in `trip_on` count as failures. Other errors (bad input,
    not found) mean the dependency responded, so they must not open the
    circuit for every other caller.
    """

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
        trip_on: tuple[type[BaseException], ...] = (Exception,),
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._clock = clock
        self._trip_on = trip_on

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at: float | None = None

    async def call(self, operation: Callable[[], Awaitable[T]]) -> T:
        if self.state == CircuitState.OPEN:
            if self._clock() - self.opened_at < self.recovery_timeout:
                raise CircuitOpenError("Circuit is open")
            self.state = CircuitState.HALF_OPEN

        try:
            result = await operation()
        except Exception as exc:
            if isinstance(exc, self._trip_on):
                self._record_failure()
            else:
                self._reset()
            raise

        self._reset()
        return result

    def _reset(self) -> None:
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at = None

    def _record_failure(self) -> None:
        self.failure_count += 1

        if (
            self.state == CircuitState.HALF_OPEN
            or self.failure_count >= self.failure_threshold
        ):
            self.state = CircuitState.OPEN
            self.opened_at = self._clock()
