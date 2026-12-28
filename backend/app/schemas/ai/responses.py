from uuid import UUID

from pydantic import Field, model_validator

from app.domain.types import Mode
from app.schemas.common import Input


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
