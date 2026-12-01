from pydantic import BaseModel, Field


class TokenUsage(BaseModel):
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class TokenBudgetExceeded(Exception):
    pass


class TokenBudget:

    def __init__(self, max_tokens: int = 20_000):
        self.max_tokens = max_tokens
        self.used_tokens = 0

    def record(self, usage: TokenUsage):
        self.used_tokens += usage.total_tokens

    def check(self):
        if self.used_tokens >= self.max_tokens:
            raise TokenBudgetExceeded(
                "Incident token budget exhausted"
            )

    @property
    def remaining_tokens(self) -> int:
        return max(0, self.max_tokens - self.used_tokens)