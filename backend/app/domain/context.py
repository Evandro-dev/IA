from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Context:
    messages: list[tuple[Literal["user", "assistant"], str]]
    notes: str
    summary: str
    budget: int

    @property
    def policy(self):
        return "\n".join(m[:512] for _, m in self.messages[-4:])
