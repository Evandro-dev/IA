from app.domain.types import Mode
from app.schemas.common import Input


class Preferences(Input):
    mode: Mode = "auto"
