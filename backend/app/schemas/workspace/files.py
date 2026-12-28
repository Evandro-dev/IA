from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FileView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    size: int
    mime: str
