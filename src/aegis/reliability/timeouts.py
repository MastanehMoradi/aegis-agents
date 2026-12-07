import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


class OperationTimeoutError(TimeoutError):
    pass


async def with_timeout(
    operation: Callable[[], Awaitable[T]],
    seconds: float | None,
) -> T:
    if seconds is None:
        return await operation()

    try:
        async with asyncio.timeout(seconds):
            return await operation()
    except TimeoutError as exc:
        raise OperationTimeoutError(
            f"Operation timed out after {seconds}s"
        ) from exc
