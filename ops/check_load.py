"""Compare two local API images on separate synthetic databases without publishing ports."""

import argparse
import re
import subprocess
from uuid import uuid4

from backup import COMPOSE, PG, ROOT, TEST


def image(compose):
    container = subprocess.check_output(
        compose + ["ps", "-q", "api"], cwd=ROOT, text=True
    ).strip()
    if not re.fullmatch("[a-f0-9]{12,64}", container):
        raise RuntimeError("API indisponível")
    return subprocess.check_output(
        ["docker", "inspect", "-f", "{{.Image}}", container], text=True
    ).strip()


def probe(tag):
    if not re.fullmatch("sha256:[a-f0-9]{64}", tag):
        raise ValueError("Use o ID de uma imagem local")
    name = "ia_bench_" + uuid4().hex[:12]
    admin = 'export PGPASSWORD="$(cat /run/secrets/postgres_password)" && exec '
    subprocess.run(
        TEST + PG + [admin + "createdb -U postgres -O ia " + name], cwd=ROOT, check=True
    )
    cmd = [
        "docker",
        "run",
        "-i",
        "--rm",
        "--pull=never",
        "--network",
        "ia-validation_data",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=1.5",
        "--memory=768m",
        "--tmpfs",
        "/tmp:size=600m,noexec,nosuid,mode=1777",
        "--env",
        "WORK_MODE=test",
        "--env",
        "AI_PROVIDER=mock",
        "--env",
        "OPENAI_ENABLED=false",
        "--env",
        "OBJECTS_DIR=/tmp/objects",
        "--env",
        "OPENAI_POLICY_DATA_DIR=/tmp/policy",
    ]
    for key in ("database_url", "redis_url"):
        f = ROOT / ".tools" / "validation" / key
        cmd += ["--mount", f"type=bind,source={f},target=/run/secrets/{key},readonly"]
    script = (
        'url=$(cat /run/secrets/database_url); export DATABASE_URL="${url%/*}/'
        + name
        + '"; export REDIS_URL="$(cat /run/secrets/redis_url)"; alembic upgrade head; exec python -'
    )
    print(tag[:19], name, flush=True)
    subprocess.run(
        cmd + [tag, "sh", "-ec", script],
        cwd=ROOT,
        check=True,
        input=(ROOT / "ops" / "sample_asgi.py").read_bytes(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline")
    args = parser.parse_args()
    probe(args.baseline or image(COMPOSE))
    probe(image(TEST))
