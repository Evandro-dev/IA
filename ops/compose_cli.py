"""Select Docker Compose settings without sending the host env file into containers."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = "backend/.env.example"


def compose_args(root: Path, *, validation: bool = False) -> list[str]:
    local = "backend/.env"
    env_file = EXAMPLE if validation or not (root / local).is_file() else local
    args = ["docker", "compose", "--env-file", env_file]
    if validation:
        args.extend(["-p", "ia-validation", "-f", "compose.yaml", "-f", "ops/compose.test.yaml"])
    return args


COMPOSE = compose_args(ROOT)
TEST = compose_args(ROOT, validation=True)
SOCIAL = COMPOSE + ["-p", "ia", "-f", "compose.yaml", "-f", "ops/compose.social.yaml"]
