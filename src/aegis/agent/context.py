from dataclasses import dataclass


@dataclass(frozen=True)
class ContextBudget:
    max_input_tokens: int = 12_000
    response_reserve_tokens: int = 2_000
    instructions_tokens: int = 1_000
    evidence_tokens: int = 4_000
    history_tokens: int = 3_000

    @property
    def available_input_tokens(self) -> int:
        return (
            self.max_input_tokens
            - self.response_reserve_tokens
        )

    @property
    def allocated_input_tokens(self) -> int:
        return (
            self.instructions_tokens
            + self.evidence_tokens
            + self.history_tokens
        )

    @property
    def is_valid(self) -> bool:
        return (
            self.max_input_tokens > 0
            and self.response_reserve_tokens >= 0
            and self.instructions_tokens >= 0
            and self.evidence_tokens >= 0
            and self.history_tokens >= 0
            and self.allocated_input_tokens
            <= self.available_input_tokens
        )

from typing import Any


def recent_messages(
    messages: list[dict[str, Any]],
    max_messages: int = 10,
) -> list[dict[str, Any]]:
    if max_messages < 1:
        raise ValueError("max_messages must be at least 1")

    return messages[-max_messages:]


from pydantic import BaseModel, Field


class InvestigationSummary(BaseModel):
    goal: str
    confirmed_facts: list[str] = Field(default_factory=list)
    retrieved_guidance: list[str] = Field(default_factory=list)
    historical_evidence: list[str] = Field(default_factory=list)
    hypotheses: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    actions_taken: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)


from collections.abc import Sequence


def select_evidence(
    passages: Sequence[dict[str, str]],
    *,
    max_chars: int = 8_000,
) -> list[dict[str, str]]:
    if max_chars < 0:
        raise ValueError("max_chars cannot be negative")

    selected: list[dict[str, str]] = []
    used_chars = 0

    for passage in passages:
        text = passage.get("text", "")
        source = passage.get("source", "")

        # Account for the source label as well as the passage.
        cost = len(text) + len(source)

        if used_chars + cost > max_chars:
            continue

        selected.append(passage)
        used_chars += cost

    return selected