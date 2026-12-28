from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import Input


class TaskInput(Input):
    kind: Literal["policy_eval", "tool_plan"]
    goal: str = Field(default="", max_length=2000)
    project_id: UUID | None = None


class TaskAction(Input):
    action: Literal["approve", "cancel", "resume"]
