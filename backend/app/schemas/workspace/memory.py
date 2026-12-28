from pydantic import Field

from app.schemas.common import Input


class Note(Input):
    text: str = Field(min_length=1, max_length=2000)
    version: int | None = Field(None, ge=0)
