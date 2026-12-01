import asyncio
import time


class AsyncRateLimiter:

    def __init__(
        self,
        requests_per_minute: int,
    ):
        if requests_per_minute < 1:
            raise ValueError(
                "requests_per_minute must be >= 1"
            )

        self.capacity = requests_per_minute
        self.tokens = float(requests_per_minute)

        self.refill_rate = requests_per_minute / 60.0
        self.last_refill = time.monotonic()

        self.lock = asyncio.Lock()

    async def acquire(self):

        while True:

            async with self.lock:

                now = time.monotonic()

                elapsed = now - self.last_refill

                self.tokens = min(
                    self.capacity,
                    self.tokens + elapsed * self.refill_rate,
                )

                self.last_refill = now

                if self.tokens >= 1:

                    self.tokens -= 1
                    return

                wait_time = (
                    1 - self.tokens
                ) / self.refill_rate

            await asyncio.sleep(wait_time)