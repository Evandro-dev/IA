from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Problem(BaseModel):
    code: str
    message: str


class Title(Input):
    title: str = Field(min_length=1, max_length=120)


class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
