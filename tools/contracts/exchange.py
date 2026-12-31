"""Round-trip Pydantic outputs and frontend requests in isolated processes."""

from unittest.mock import MagicMock

from app.core.config import settings
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.schemas.ai.responses import FirstTurn, Turn
from app.schemas.identity.auth import Identity
from app.schemas.identity.preferences import Preferences
from app.schemas.workspace.conversations import ChatView, MessageView
from app.schemas.workspace.files import FileView
from app.services.ai.usage import capabilities
from pydantic import ValidationError

from .internal import CONTRACTS, FRONTEND, node
from .runtime import run
from .samples import MIB, documents
from .snapshots import decode, encode, require
from .streaming import ID, RUN, scenarios


def responses():
    account = Identity(id=ID, username="fixture", admin=False, csrf="synthetic")
    user = Principal(ID, RUN, account)
    chat = ChatView(id=ID, title="Exemplo", project_id=None, pinned=False, archived=False)
    file = FileView(id=ID, name="sample.pdf", size=40 * MIB, mime="application/pdf")
    message = MessageView(
        id=RUN, role="assistant", text="Exemplo", details={"files": [file.model_dump(mode="json")]}
    )
    return {
        "identity": account.model_dump(mode="json"),
        "withoutId": account.model_dump(mode="json", exclude={"id"}),
        "nullId": account.model_dump(mode="json") | {"id": None},
        "file": file.model_dump(mode="json"),
        "message": message.model_dump(mode="json"),
        "chat": chat.model_dump(mode="json"),
        "settings": Preferences().model_dump(mode="json"),
        "capabilities": capabilities(Runtime(settings, None, None, None), user),
    }


def frontend(payload):
    allowed = [FRONTEND / "node_modules", FRONTEND / "src", CONTRACTS]
    raw = run(
        [
            node(),
            "--permission",
            *[f"--allow-fs-read={path}" for path in allowed],
            "--import",
            "./contracts/loader.mjs",
            "contracts/probe.ts",
        ],
        FRONTEND,
        "Falha na sonda TypeScript.",
        payload=encode(payload),
    )
    return decode(raw)


def request_valid(mode, payload):
    try:
        body = (Turn if mode == "next" else FirstTurn).model_validate(payload)
    except ValidationError:
        return False
    return (
        body.web
        and body.text == "Ação 🌎"
        and body.attachments == [ID]
        and (not isinstance(body, FirstTurn) or body.project_id == ID)
    )


def validate_client(result):
    observed = {}
    for mode, sample in result.items():
        payload = sample.pop("sent", None)
        lookup = sample.pop("lookup")
        valid = request_valid(mode, payload) and sample["settled"]
        if mode == "reconcile":
            valid = (
                valid
                and sample["recovered"]
                and not sample["failed"]
                and lookup == "/runs/" + payload["request_id"]
                and not sample["accepted"]
                and not sample["answers"]
                and not sample["accepts"]
            )
        elif mode in {"normal", "next"}:
            valid = valid and sample["accepted"] and sample["answers"] == sample["accepts"] == 1
        elif mode in {"noReady", "doubleReady", "noTerminal", "doubleTerminal", "quota", "abort"}:
            valid = valid and not sample["accepted"] and not sample["answers"] and sample["failed"]
        else:
            valid = valid and sample["answers"] <= 1 and sample["accepts"] <= 1
        observed[mode] = {**sample, "valid": valid}
    return observed


async def exchange():
    frames, producer = await scenarios()
    payload = responses()
    acceptance = {}
    for key in ("identity", "withoutId", "nullId"):
        try:
            Identity.model_validate(payload[key])
            acceptance[key] = True
        except ValidationError:
            acceptance[key] = False
    result = frontend({"streams": frames, **payload})
    parser = result["parser"]
    coordinator = validate_client(result["coordinator"])
    require(
        set(parser)
        == set(producer)
        | {"noReady", "doubleReady", "noTerminal", "doubleTerminal", "malformed", "unknown"}
    )
    require(
        set(coordinator)
        == {
            "normal",
            "next",
            "reconcile",
            "abort",
            "noReady",
            "doubleReady",
            "noTerminal",
            "doubleTerminal",
            "quota",
        }
    )
    for name, sample in producer.items():
        parsed = parser[name]
        sample["consumed"] = (
            parsed["starts"] == 1
            and parsed["completed"] == (sample["status"] == "done")
            and (name != "normal" or parsed["unicode"] and parsed["activities"] == 1)
            and (name != "refusal" or parsed["refusal"])
            and (name != "recovery" or parsed["activities"] == 1)
        )
    # A mixed new + reused size is checked before the transport would be invoked.
    server = await documents(MagicMock(), [30 * MIB, 40 * MIB], mixed=True)
    return {
        "pydantic": acceptance,
        "zod": result["zod"],
        "producer": producer,
        "parser": parser,
        "coordinator": coordinator,
        "mixed": {"client": result["combinedAllowed"], "server": server},
    }
