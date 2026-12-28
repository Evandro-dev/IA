from sqlalchemy.orm import Mapped

from app.db.base import Owned


class Project(Owned):
    __tablename__ = "projects"
    title: Mapped[str]
