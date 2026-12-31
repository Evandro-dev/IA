"""PowerShell entry point. Network access is opt-in via setup or sync."""

import argparse
import sys
import tarfile

from . import report, sources
from .audit import audit
from .internal import generate
from .runtime import ROOT, AuditError
from .snapshots import revision


def arguments(argv):
    parser = argparse.ArgumentParser(prog="python -m tools.contracts", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="Obter a versão fixada do oasdiff")
    types = sub.add_parser(
        "generate", help="Derivar tipos internos de desenvolvimento", allow_abbrev=False
    )
    types.add_argument("--internal", action="store_true", required=True)
    sync = sub.add_parser("sync", help="Receber uma candidata pública", allow_abbrev=False)
    sync.add_argument("--candidate", action="store_true", required=True)
    sync.add_argument("--commit", metavar="SHA")
    for command, help_text in [
        ("audit", "Auditar localmente"),
        ("check", "Verificar bloqueios"),
        ("report", "Renderizar uma execução salva"),
    ]:
        action = sub.add_parser(command, help=help_text, allow_abbrev=False)
        action.add_argument("--candidate", metavar="SHA")
        if command == "report":
            action.add_argument("--format", default="json,md,html")
        else:
            action.add_argument("--offline", action="store_true", help="Padrão. Nunca sincroniza.")
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    try:
        if args.command == "generate":
            print("Declarações em " + generate().relative_to(ROOT).as_posix())
            return 0
        if args.command == "setup":
            sources.archive(install=True)
            print(f"oasdiff {sources.VERSION} verificado no cache local.")
            return 0
        if args.command == "sync":
            candidate = sources.sync(args.commit)
            print("Candidata verificada sem promoção · " + candidate.manifest["commit"])
            return 0
        if args.candidate is not None:
            revision(args.candidate)
        code = 0
        if args.command == "report":
            directory = report.render(args.candidate, args.format.split(","))
        else:
            result = audit(args.candidate)
            directory = report.render(args.candidate, ["json", "md", "html"], result)
            print(report.summary(result))
            for row in result["checks"]:
                print(f"{row['id']} · {report.STATUS[row['status']]} · {row['title']}")
            if result["comparison"]:
                changes = result["comparison"]["changes"]
                print(
                    f"Candidata · {len(changes)} registros · "
                    f"{sum(c['decision'] == 'block' for c in changes)} bloqueios adicionais"
                )
            if args.command == "check" and result["blocked"]:
                code = 1
        print("Relatórios em " + directory.relative_to(ROOT).as_posix())
        return code
    except AuditError as exc:
        message = str(exc)
    except FileNotFoundError:
        message = (
            "Arquivo ausente. Confira a referência, o cache da candidata ou o relatório salvo."
        )
    except OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, tarfile.TarError:
        message = "Falha de leitura ou estrutura inesperada. Confira as referências e o ambiente."
    print(f"Erro operacional · {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
