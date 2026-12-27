from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.domain.contracts import Mode


@dataclass(frozen=True)
class Model:
    id: str
    input: Decimal
    cached: Decimal
    write: Decimal
    output: Decimal
    window: int = 1050000

    def estimate(self, tokens: int, cached: int, written: int, out: int) -> int:
        """Microdólares, contexto curto, tabela Standard e cache de 30 minutos."""
        normal = max(0, tokens - cached - written)
        return round(
            normal * self.input + cached * self.cached + written * self.write + out * self.output
        )


ASTRA = Model("gpt-6.3-astra", Decimal(8), Decimal("0.40"), Decimal(10), Decimal(40))
SOL = Model("gpt-6.2-sol", Decimal(2), Decimal("0.10"), Decimal("2.50"), Decimal(10))
MODES: dict[Mode, tuple[Model, Literal["low", "medium", "high"]]] = {
    "auto": (ASTRA, "medium"),
    "thinking": (ASTRA, "high"),
    "fast": (SOL, "low"),
}
