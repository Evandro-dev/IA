from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.domain.types import Mode

SHORT_CONTEXT_TOKENS = 272_000


@dataclass(frozen=True)
class Model:
    id: str
    input: Decimal
    cached: Decimal
    write: Decimal
    output: Decimal
    window: int = 1050000

    def estimate(self, tokens: int, cached: int, written: int, out: int) -> int:
        """Microdólares de tokens em Standard, cache de 30 minutos, sem ferramentas."""
        # The full request changes tier, including the cached part of the input.
        long_context = tokens > SHORT_CONTEXT_TOKENS
        input_factor = 2 if long_context else 1
        output_factor = Decimal("1.5") if long_context else Decimal(1)
        normal = max(0, tokens - cached - written)
        return round(
            (normal * self.input + cached * self.cached + written * self.write) * input_factor
            + out * self.output * output_factor
        )


ASTRA = Model("gpt-6.3-astra", Decimal(8), Decimal("0.40"), Decimal(10), Decimal(40))
SOL = Model("gpt-6.2-sol", Decimal(2), Decimal("0.10"), Decimal("2.50"), Decimal(10))
MODES: dict[Mode, tuple[Model, Literal["low", "medium", "high"]]] = {
    "auto": (ASTRA, "medium"),
    "thinking": (ASTRA, "high"),
    "fast": (SOL, "low"),
}
