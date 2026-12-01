import asyncio
from typing import Any


class LLMConcurrencyLimiter:

    def __init__(self, max_concurrent: int = 5):
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be >= 1")

        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def invoke(
        self,
        llm: Any,
        messages: list,
        **kwargs: Any,
    ):
        async with self.semaphore:
            return await llm.ainvoke(messages, **kwargs)