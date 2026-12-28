from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PolicyPreviewBody(BaseModel):
    model_config = ConfigDict(str_max_length=4000, extra="forbid")
    kind: Literal["web", "ci"] = Field(description="Policy family to evaluate locally.")
    input: str | None = Field(default=None, description="Current user text.")
    context: str | None = Field(default=None, description="Short recent context for policy only.")
    attachment_hints: list[dict[str, Any]] | None = Field(default=None)
    previous_container_id: str | None = Field(default=None)


class PolicyFeedbackBody(BaseModel):
    model_config = ConfigDict(str_max_length=4000, extra="forbid")
    kind: Literal["web", "ci"]
    label: str
    input: str
