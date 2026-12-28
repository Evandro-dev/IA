from sqlalchemy import Index, func, text
from sqlalchemy.orm import InstrumentedAttribute


def index_text(table: str, column: InstrumentedAttribute[str]):
    for lang in ("simple", "portuguese"):
        Index(
            f"ix_{table}_{lang}",
            func.to_tsvector(text(f"'{lang}'::regconfig"), column),
            postgresql_using="gin",
        )
