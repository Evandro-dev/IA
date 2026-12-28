"""Provision a single OAuth app locally without exposing credentials in arguments or logs."""

import argparse
import getpass
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / ".secrets" / "oauth"
CERT = ROOT / ".secrets" / "https" / "server.crt"
ORIGIN = "https://localhost:8443"
HOSTS = {
    "google": "accounts.google.com",
    "microsoft": "login.microsoftonline.com",
    "github": "github.com",
}
COMPOSE = [
    "docker",
    "compose",
    "--env-file",
    "backend/.env.example",
    "-p",
    "ia",
    "-f",
    "compose.yaml",
    "-f",
    "ops/compose.social.yaml",
]


def route(name):
    return "/api/v1/auth/" + ("oauth" if name == "github" else "oidc") + "/" + name


def credentials(name, client, secret):
    if not re.fullmatch(r"[A-Za-z0-9._-]{6,256}", client):
        raise ValueError("O ID deve ser o do aplicativo.")
    if name == "google" and not client.endswith(".apps.googleusercontent.com"):
        raise ValueError("Use um cliente Web do Google.")
    if name == "microsoft":
        UUID(client)
    if not re.fullmatch(r"[!-~]{16,512}", secret) or client == secret:
        raise ValueError("Informe o valor do segredo de aplicativo.")
    return {name + "_client_id": client, name + "_client_secret": secret}


def check(name=None):
    context = ssl.create_default_context(cafile=str(CERT))
    agent = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context)
    )
    with agent.open(ORIGIN + "/api/v1/auth/options", timeout=10) as response:
        configured = json.load(response)["providers"]
    if name and name not in configured:
        raise RuntimeError("O serviço não carregou o aplicativo informado.")
    for key, host in HOSTS.items():
        if key not in configured:
            print(key, "· aguardando o registro do aplicativo")
            continue
        request = urllib.request.Request(
            ORIGIN + route(key) + "/start",
            data=b'{"action":"login"}',
            headers={"Content-Type": "application/json", "Origin": ORIGIN},
        )
        with agent.open(request, timeout=15) as response:
            target = urlsplit(json.load(response)["url"])
        args = parse_qs(target.query)
        if (
            target.scheme != "https"
            or target.netloc != host
            or args.get("redirect_uri") != [ORIGIN + route(key) + "/callback"]
            or args.get("code_challenge_method") != ["S256"]
            or not args.get("state")
            or "client_secret" in args
        ):
            raise RuntimeError("Destino de autorização inválido.")
        print(key, "· início e retorno configurados. Conclua o consentimento no navegador.")


def save(directory, values):
    if not directory.is_dir() or directory.is_symlink() or directory.is_junction():
        raise ValueError("Configure um diretório privado para o OAuth.")
    files = [directory / k for k in values]
    if any(path.exists() or path.is_symlink() for path in files):
        raise ValueError("Credencial já cadastrada. Nenhum arquivo substituído.")
    written = []
    try:
        for path, value in zip(files, values.values(), strict=True):
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            written.append(path)
            with os.fdopen(fd, "w", encoding="utf8") as file:
                file.write(value)
    except OSError:
        for path in written:
            path.unlink(missing_ok=True)
        raise


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("provider", choices=[*HOSTS, "check"])
    key = cli.parse_args().provider
    if key == "check":
        check()
        return
    if not sys.stdin.isatty() or not CERT.is_file():
        raise ValueError("Use o terminal local com o perfil HTTPS configurado.")
    print("Orion ·", key, "· Aplicativo Web")
    print("Retorno", ORIGIN + route(key) + "/callback")
    print("Use os dados do aplicativo. Nunca informe sua senha pessoal.")
    client = input("ID do aplicativo > ").strip()
    secret = getpass.getpass("Segredo do aplicativo (oculto) > ").strip()
    values = credentials(key, client, secret)
    if input("Gravar e reiniciar apenas a API local? [s/N] ").strip().lower() != "s":
        return
    save(FOLDER, values)
    subprocess.run(
        [
            *COMPOSE,
            "up",
            "-d",
            "--no-build",
            "--no-deps",
            "--force-recreate",
            "--wait",
            "--wait-timeout",
            "150",
            "api",
        ],
        cwd=ROOT,
        check=True,
    )
    check(key)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError, KeyError):
        raise SystemExit(
            "Configuração não confirmada. Verifique o perfil HTTPS, o registro e os arquivos privados. Não há troca automática de credenciais."
        ) from None
