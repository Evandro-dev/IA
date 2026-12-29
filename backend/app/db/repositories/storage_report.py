"""Summarize physical storage separately from user-visible references."""

from typing import Literal
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Resource
from app.db.repositories.ownership import visible_resources
from app.db.repositories.storage import available_local

Category = Literal["files", "images"]
PAGE = 50


def objects(owner: UUID):
    visible = Resource.deleting.is_(False) & visible_resources() & available_local()
    # A saved copy may have a different type. Classify all links to the same
    # content together, using only visible metadata from the authenticated owner.
    image = (Resource.kind == "image") | Resource.mime.startswith("image/")
    return (
        select(
            Resource.digest.label("digest"),
            func.max(Resource.size).label("size"),
            func.count().filter(visible).label("links"),
            case((func.bool_or(image).filter(visible), "images"), else_="files").label("category"),
        )
        .where(Resource.owner == owner, Resource.digest.is_not(None))
        .group_by(Resource.digest)
        .cte("owned_objects")
    )


def reference(r: Resource):
    return {
        "id": r.id,
        "name": r.name,
        "size": r.size,
        "conversation_id": r.conversation_id,
        "project_id": r.project_id,
        "state": "project"
        if r.project_id
        else "library"
        if r.saved
        else "permanent"
        if r.conversation_id
        else "temporary",
        "expires_at": r.expires_at,
        "remote_expires_at": r.remote_expires_at,
    }


async def report(db: AsyncSession, owner: UUID, offset: int, category: Category | None):
    grouped = objects(owner)
    summary = {key: {"count": 0, "bytes": 0, "links": 0} for key in ("files", "images")}
    used = pending = 0
    live = (grouped.c.links > 0).label("visible")
    rows = await db.execute(
        select(
            grouped.c.category,
            live,
            func.count(),
            func.sum(grouped.c.size),
            func.sum(grouped.c.links),
        ).group_by(grouped.c.category, live)
    )
    for key, visible, count, size, links in rows:
        used += int(size)
        if visible:
            summary[key] = {"count": count, "bytes": int(size), "links": int(links)}
        else:
            pending += int(size)
    query = select(Resource).where(
        Resource.owner == owner,
        Resource.digest.is_not(None),
        Resource.deleting.is_(False),
        visible_resources(),
        available_local(),
    )
    if category:
        query = query.join(grouped, Resource.digest == grouped.c.digest).where(
            grouped.c.category == category
        )
    files = (
        await db.scalars(
            query.order_by(Resource.created_at.desc(), Resource.id).offset(offset).limit(PAGE + 1)
        )
    ).all()
    return {
        "used": used,
        "pending": pending,
        "categories": summary,
        "has_more": len(files) > PAGE,
        "files": [reference(r) for r in files[:PAGE]],
    }
