from typing import Annotated, Literal

from pydantic import StringConstraints

Username = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_.-]{3,64}$")]

Mode = Literal["auto", "thinking", "fast"]
