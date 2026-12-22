"""Shared pieces for all strategies."""
from dataclasses import dataclass, field

from llm import LLMResult

# One instruction for every strategy, so only the context changes
SYSTEM_PROMPT = (
    "You answer questions about the Tesla Model X (2021 and later). "
    "If owner's manual text is provided, answer only from it. "
    "Be concise. If the answer is not available, say: "
    "\"I don't know based on the available information.\""
)


@dataclass
class StrategyResult:
    answer: str
    llm: LLMResult | None = None  # None when the strategy was skipped
    pages_used: list[int] = field(default_factory=list)  # To check retrieval later
    skipped_reason: str | None = None
    steps: list[dict] = field(default_factory=list)  # Tools the agent used, in order