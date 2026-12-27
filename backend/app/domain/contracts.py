from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Username = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_.-]{3,64}$")]
Mode = Literal["auto", "thinking", "fast"]


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    username: Username | None = None
    identifier: str | None = Field(None, min_length=1, max_length=254)

    @model_validator(mode="after")
    def single_identifier(self):
        if (self.username is None) == (self.identifier is None):
            raise ValueError("Informe um identificador.")
        return self

    password: SecretStr = Field(min_length=1, max_length=256)


class Identity(BaseModel):
    id: UUID | None = None
    display_name: str | None = None
    expires_at: datetime | None = None
    method: str = "password"
    has_password: bool = True
    username: str
    admin: bool
    csrf: str


class Title(Input):
    title: str = Field(min_length=1, max_length=120)


class NewConversation(Title):
    project_id: UUID | None = None
    remote_thread: bool = False


class Turn(Input):
    text: str = Field(default="", max_length=24000)
    attachments: list[UUID] = Field(default_factory=list, max_length=10)
    mode: Mode = "auto"
    web: bool = False
    code: bool = False
    image: bool = False
    file_search: bool = False
    request_id: UUID

    @model_validator(mode="after")
    def valid_content(self):
        if not (self.text or self.attachments) or len(set(self.attachments)) != len(
            self.attachments
        ):
            raise ValueError("Conteúdo ausente ou anexos repetidos")
        return self


class FirstTurn(Turn):
    project_id: UUID | None = None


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


class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str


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


class FileView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    size: int
    mime: str


class TaskInput(Input):
    kind: Literal["policy_eval", "tool_plan"]
    goal: str = Field(default="", max_length=2000)
    project_id: UUID | None = None


class TaskAction(Input):
    action: Literal["approve", "cancel", "resume"]


class Fault(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message
        super().__init__(code)


def missing():
    return Fault(404, "not_found", "Recurso não encontrado.")


def unavailable():
    return Fault(503, "unavailable", "Serviço indisponível. Verifique a configuração do servidor.")
