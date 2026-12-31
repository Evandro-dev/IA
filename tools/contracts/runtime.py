"""Shared paths and isolated command execution."""

import os
import subprocess
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[1]
BACKEND = ROOT / "backend"
CACHE = ROOT / ".tools" / "contracts"


class AuditError(Exception):
    """Operational error. Messages must contain only controlled text."""


def isolated_env():
    keys = ("SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR", "PATH", "SystemDrive")
    return {key: os.environ[key] for key in keys if key in os.environ} | {
        "WORK_MODE": "test",
        "IA_INTEGRATION": "0",
        "OPENAI_ENABLED": "false",
        "AI_PROVIDER": "disabled",
        "PYTHONUTF8": "1",
    }


def execute(args, cwd, failure, *, timeout=90, limits=None, payload=None):
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            env=isolated_env() | (limits or {}),
            check=False,
            stdin=subprocess.DEVNULL if payload is None else None,
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise AuditError(failure) from exc


def run(args, cwd, failure, **options):
    result = execute(args, cwd, failure, **options)
    if result.returncode:
        raise AuditError(failure)
    return result.stdout
