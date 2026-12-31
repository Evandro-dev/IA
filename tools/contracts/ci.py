"""CI adapters. Summaries include only fixed labels, verified revisions and counts."""

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from . import report, sources
from .__main__ import main as cli
from .runtime import ROOT, AuditError, run
from .snapshots import decode, load, read, require, revision


def private_name(name):
    path = Path(name.lower().replace("\\", "/"))
    return (
        ".secrets" in path.parts
        or (path.name.startswith(".env") and path.name != ".env.example")
        or path.suffix in {".pem", ".key", ".pfx", ".p12", ".dump"}
    )


def guard_index():
    files = run(["git", "ls-files", "-z"], ROOT, "Não foi possível inspecionar o índice.")
    require(
        not any(private_name(os.fsdecode(path)) for path in files.split(b"\0") if path),
        "O índice contém arquivos privados. Revise os caminhos antes de continuar.",
    )


def summarize(message):
    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    line = f"Orion · {stamp} · {message}"
    print(line)
    if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as output:
            output.write(line + "\n")


def check():
    code = cli(["check", "--offline"])
    if code == 2:
        summarize("Erro operacional. Verificação inconclusiva.")
        return code
    data = decode(read(report.folder(None) / "report.json", 8 * 1024**2))
    empty = sum(not ok for ok in data["safeguards"].values())
    summarize(f"{report.summary(data)} · controles com falha {empty}")
    return code


def watch():
    approved = load().manifest["commit"]
    candidate = sources.sync(skip_sha=approved)
    if candidate is None:
        summarize(f"Revisão oficial inalterada · {approved}")
        return 0
    sha = revision(candidate.manifest["commit"])
    sources.archive(install=True)
    if cli(["audit", "--offline", "--candidate", sha]) != 0:
        raise AuditError("Comparação inconclusiva.")
    result = decode(read(report.folder(sha) / "report.json", 8 * 1024**2))
    changes = result["comparison"]["changes"]
    blocks = sum(c["decision"] == "block" for c in changes)
    summarize(f"Candidata {sha} · registros {len(changes)} · novos bloqueios {blocks}")
    print("::warning::Nova referência disponível para revisão manual. A base foi preservada.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["guard", "check", "watch"])
    args = parser.parse_args(argv)
    try:
        if args.command == "guard":
            guard_index()
            return 0
        return watch() if args.command == "watch" else check()
    except sources.DownloadError as exc:
        summarize(f"Erro operacional. {exc}")
        return 2
    except AuditError, OSError, ValueError, TypeError, KeyError, AttributeError, IndexError:
        summarize("Erro operacional. Verifique a integridade, a rede e o provisionamento.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
