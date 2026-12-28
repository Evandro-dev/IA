"""Bounded extractive context. No generated instructions or paid summarization."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.catalog import MODES
from app.core.config import Settings
from app.db.models import Conversation, Message, Project, Resource, Run, Summary
from app.schemas.ai.responses import Turn
from app.services.memory import retrieve

VERSION = 2
RECENT = 16


@dataclass(frozen=True)
class Context:
    messages: list[tuple[Literal["user", "assistant"], str]]
    notes: str
    summary: str
    budget: int

    @property
    def policy(self):
        return "\n".join(m[:512] for _, m in self.messages[-4:])


def clip(value: str, limit: int):
    # UTF-8 bytes are a conservative bound for byte-based tokenizers.
    return value.encode()[: max(0, limit)].decode(errors="ignore")


def historical_text(message: Message, provider: str) -> str:
    # The diagnostic mock can echo scoped notes. Never reinject those into a new scope.
    if provider == "mock" and message.role == "assistant":
        return "Resposta simulada localmente."
    return message.text


def history(chat: Conversation, provider: str):
    return (
        select(Message)
        .outerjoin(Run, Message.run_id == Run.id)
        .where(
            Message.conversation_id == chat.id,
            or_(
                (Run.status == "done") & (Run.provider == provider),
                (Message.run_id.is_(None)) & (provider == "openai"),
            ),
        )
    )


async def compact(db: AsyncSession, chat: Conversation, boundary: Message, provider: str):
    summary = await db.scalar(select(Summary).where(Summary.conversation_id == chat.id))
    version = VERSION if provider == "openai" else -VERSION
    if summary and (
        summary.version != version
        or not summary.text
        or not await db.scalar(
            select(Message.id).where(
                Message.id == summary.last_id,
                Message.conversation_id == chat.id,
                Message.created_at == summary.last_at,
            )
        )
    ):
        await db.delete(summary)
        await db.flush()
        summary = None
    key = tuple_(Message.created_at, Message.id)
    base = history(chat, provider).where(key < tuple_(boundary.created_at, boundary.id))
    if summary:
        base = base.where(key > tuple_(summary.last_at, summary.last_id))
    older = list(await db.scalars(base.order_by(Message.created_at, Message.id).limit(64)))
    if older:
        if not summary:
            summary = Summary(
                conversation_id=chat.id, first_id=older[0].id, version=version, text=""
            )
            db.add(summary)
        fragments = summary.text.splitlines()
        for m in older:
            fragment = " ".join(historical_text(m, provider).split())
            fragments.append(f"{m.role}: {clip(fragment, 240)}")
        key_lines = [
            s
            for s in fragments
            if any(
                k in s.casefold() for k in ("decid", "requisito", "defini", "acordado", "prefer")
            )
        ][-6:]
        summary.text = "\n".join(dict.fromkeys([*key_lines, *fragments[-12:]]))
        summary.last_id = older[-1].id
        summary.last_at = older[-1].created_at
        summary.updated_at = datetime.now(UTC)
    return summary.text if summary else ""


async def build(
    db: AsyncSession, chat: Conversation, body: Turn, cfg: Settings, files: list[Resource]
) -> Context:
    model = MODES[body.mode][0]
    # Reserve output, tools, attachments, framing and a fixed safety margin.
    budget = max(
        0,
        min(
            cfg.context_budget,
            model.window
            - cfg.openai_max_output_tokens
            - 8192
            - 2048 * cfg.openai_max_tool_calls
            - len(body.text.encode())
            - sum(
                2048 if body.code and not f.mime.startswith("image/") else max(f.size, 2048)
                for f in files
            ),
        ),
    )
    provider = "mock" if cfg.simulated else "openai"
    recent = list(
        await db.scalars(
            history(chat, provider)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(RECENT)
        )
    )
    summary = await compact(db, chat, recent[-1], provider) if len(recent) == RECENT else ""
    project = (
        await db.scalar(
            select(Project.title).where(Project.owner == chat.owner, Project.id == chat.project_id)
        )
        if chat.project_id
        else None
    )
    notes = await retrieve(db, chat, body.text)
    if project:
        notes.insert(0, f"Projeto: {project}")
    saved = clip("\n".join(notes), budget // 4)
    abstract = clip(summary, budget // 5)
    remaining = budget - len((saved + abstract).encode())
    messages: list[tuple[Literal["user", "assistant"], str]] = []
    for m in recent:
        if remaining <= 32:
            break
        names = [
            str(f.get("name", ""))[:180] for f in m.details.get("files", []) if isinstance(f, dict)
        ]
        content = historical_text(m, provider) + ("\nAnexos: " + ", ".join(names) if names else "")
        part = clip(content, min(remaining - 32, max(512, budget // 4)))
        if part:
            messages.append(("assistant" if m.role == "assistant" else "user", part))
            remaining -= len(part.encode()) + 32
    return Context(list(reversed(messages)), saved, abstract, budget)
