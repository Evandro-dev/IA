"""Online commands only. Public, bounded downloads without local credentials."""

import os
import platform
import re
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from . import snapshots
from .runtime import CACHE, AuditError, execute
from .snapshots import (
    MAX_SPEC,
    RAW,
    decode,
    digest,
    encode,
    load,
    read,
    require,
    revision,
    snapshot,
)

GITHUB = "https://api.github.com/repos/openai/openai-openapi"
VERSION = "1.46.0"
MAX_ARCHIVE = 32 * 1024**2
ARCHIVES = {
    "windows_amd64": "972b2ebd524e16100839f1e476f4844df4fa2e3ed88ccbabc3e5406eb48a5474",
    "windows_arm64": "0822efec1fb459aef147a976988e7b8c51d680c74af722416115b5ad229af6cd",
    "linux_amd64": "f426537c8798109d096d2b72e63b02bfcc1de03f3b732c215032b872f76b39c9",
    "linux_arm64": "10b4eaab5e1f43021a9963b9087710b0603c430cb14b24c5897568cffce275a9",
}


class DownloadError(AuditError):
    """Include only the stage and numeric codes. No URLs, response text or headers."""

    def __init__(self, status: int, code: int, *, metadata: bool, release: bool):
        stage = "metadados" if metadata else "comparador" if release else "referência"
        super().__init__(f"Coleta de {stage} indisponível (HTTP {status}, curl {code}).")


def download(url, size, *, release=False):
    curl = shutil.which("curl.exe" if os.name == "nt" else "curl")
    require(curl, "Instale curl para obter referências públicas.")
    with tempfile.TemporaryDirectory() as tmp:
        args = [
            curl,
            "-q",
            "--silent",
            "--fail",
            "--proto",
            "=https",
            "--connect-timeout",
            "10",
            "--max-time",
            "60",
            "--retry",
            "2",
            "--retry-max-time",
            "15",
            "--max-filesize",
            str(size),
            "--output",
            "payload",
            "--write-out",
            "%{http_code}",
        ]
        if release:
            args.extend(["--location", "--proto-redir", "=https", "--max-redirs", "3"])
        metadata = bool(
            not release and re.fullmatch(re.escape(GITHUB) + r"/commits/(main|[0-9a-f]{40})", url)
        )
        payload = None
        if metadata and os.getenv("GITHUB_ACTIONS") == "true":
            token = os.getenv("ORION_REFERENCE_TOKEN")
            if token:
                require(
                    re.fullmatch(r"[A-Za-z0-9._-]{1,4096}", token), "Token de execução inválido."
                )
                # A read-only job token is passed via stdin to this exact API endpoint only.
                # Do not follow redirects or propagate it to any other subprocess.
                args.extend(["--header", "@-"])
                payload = f"Authorization: Bearer {token}\n".encode("ascii")
        result = execute([*args, url], tmp, "Coleta pública indisponível.", payload=payload)
        if result.returncode or result.stdout != b"200":
            status = int(result.stdout) if re.fullmatch(rb"[0-9]{3}", result.stdout) else 0
            raise DownloadError(status, result.returncode, metadata=metadata, release=release)
        return read(Path(tmp) / "payload", size)


def sync(commit=None, *, skip_sha=None):
    if commit is not None and (snapshots.CANDIDATES / revision(commit)).exists():
        return load(commit)
    data = decode(download(f"{GITHUB}/commits/{commit or 'main'}", 4 * 1024**2))
    sha = revision(data["sha"])
    require(commit is None or commit == sha, "Revisão divergente no GitHub.")
    if skip_sha is not None and sha == revision(skip_sha):
        return None
    directory = snapshots.CANDIDATES / sha
    if directory.exists():
        return load(sha)
    raw = download(f"{RAW}/{sha}/openapi.json", MAX_SPEC)
    license_data = download(f"{RAW}/{sha}/LICENSE", 8192)
    require(digest(license_data) == snapshots.LICENSE_SHA, "Revisar a licença antes de continuar.")
    result = snapshot(
        raw,
        sha,
        data["commit"]["committer"]["date"],
        datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    directory.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
        staging = Path(tmp)
        (staging / "openapi.json").write_bytes(raw)
        (staging / "LICENSE").write_bytes(license_data)
        (staging / "manifest.json").write_bytes(encode(result.manifest))
        if not directory.exists():
            staging.rename(directory)
    return load(sha)


def archive(*, install=False):
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(machine, machine)
    target = f"{platform.system().lower()}_{arch}"
    require(target in ARCHIVES, "Comparador indisponível nesta plataforma.")
    name = f"oasdiff_{VERSION}_{target}.tar.gz"
    path = CACHE / "bin" / name
    if install and not path.exists():
        url = f"https://github.com/oasdiff/oasdiff/releases/download/v{VERSION}/{name}"
        raw = download(url, MAX_ARCHIVE, release=True)
        require(digest(raw) == ARCHIVES[target], "Hash inesperado na distribuição do oasdiff.")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            staging = Path(tmp) / name
            staging.write_bytes(raw)
            staging.rename(path)
    if not path.is_file():
        raise AuditError("Comparador indisponível. Execute setup antes de comparar.")
    raw = read(path, MAX_ARCHIVE)
    require(digest(raw) == ARCHIVES[target], "Integridade do oasdiff comprometida.")
    return raw
