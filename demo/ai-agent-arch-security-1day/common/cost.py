from __future__ import annotations

from dataclasses import dataclass

# Relative classroom unit price (not vendor list price)
UNIT_PROMPT = 1.0
UNIT_COMPLETION = 2.0


@dataclass
class Bill:
    label: str
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int

    @property
    def relative_cost(self) -> float:
        return self.prompt_tokens * UNIT_PROMPT + self.completion_tokens * UNIT_COMPLETION

    def daily(self, volume: int = 10_000) -> float:
        return self.relative_cost * volume


def format_bill(b: Bill, volume: int = 10_000) -> str:
    return (
        f"{b.label}: calls={b.llm_calls} prompt={b.prompt_tokens} "
        f"completion={b.completion_tokens} rel_cost={b.relative_cost:.1f} "
        f"daily_{volume}={b.daily(volume):.0f}"
    )
