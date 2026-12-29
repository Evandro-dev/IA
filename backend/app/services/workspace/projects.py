from uuid import UUID

from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Project
from app.db.repositories import projects as project_store
from app.db.repositories.audit import notice
from app.db.repositories.ownership import owned
from app.db.repositories.projects import remove_project
from app.domain.exceptions import Fault
from app.schemas.common import Item, Title


async def projects(rt: Runtime, user: Principal, limit: int = 50, offset: int = 0) -> list[Item]:
    async with rt.db() as db:
        rows = await project_store.list_owned(db, user.id, limit, offset)
        return [Item.model_validate(x) for x in rows]


async def create_project(rt: Runtime, user: Principal, body: Title) -> Item:
    async with rt.db.begin() as db:
        row = await project_store.create(db, user.id, body.title)
        notice(db, row, "project.created")
        return Item.model_validate(row)


async def delete_project(rt: Runtime, user: Principal, id: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Project, user.id, id, lock=True)
        if await project_store.has_links(db, id):
            raise Fault(409, "in_use", "O projeto ainda possui vínculos.")
        notice(db, row, "project.deleted")
        await remove_project(db, row)


async def project_detail(id: UUID, rt: Runtime, user: Principal) -> Item:
    async with rt.db() as db:
        return Item.model_validate(await owned(db, Project, user.id, id))
