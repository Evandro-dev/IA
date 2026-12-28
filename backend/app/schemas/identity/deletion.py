from typing import Literal

from app.schemas.identity.base import Strict


class Confirm(Strict):
    confirmation: Literal["EXCLUIR"]
