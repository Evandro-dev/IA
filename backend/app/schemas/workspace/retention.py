from uuid import UUID

from app.schemas.common import Input


class Keep(Input):
    project_id: UUID | None = None
