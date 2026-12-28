from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import Input, Item, Title


class NewConversation(Title):
    project_id: UUID | None = None
    remote_thread: bool = False


class EditChat(Input):
    title: str | None = Field(None, min_length=1, max_length=120)
    pinned: bool | None = None
    archived: bool | None = None
    project_id: UUID | None = None

    @model_validator(mode="after")
    def changes(self):
        if not self.model_fields_set or any(
            getattr(self, key) is None for key in self.model_fields_set - {"project_id"}
        ):
            raise ValueError("Indique as alterações")
        return self


class ChatView(Item):
    project_id: UUID | None
    pinned: bool
    archived: bool
    state: str | None = None


class MessageView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    role: Literal["user", "assistant"]
    text: str
    details: dict[str, object]
    state: str | None = None
