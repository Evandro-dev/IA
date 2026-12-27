"""Prova de persistência no projeto Compose ia-validation, sem tocar no volume principal."""

import argparse
import http.cookiejar
import json
import secrets
import subprocess
import time
import urllib.request
from uuid import uuid4

from backup import ROOT, TEST

origin = "http://127.0.0.1:48081"
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
headers = {"Origin": "http://localhost:8000"}


def call(path, data=None, method=None):
    request = urllib.request.Request(origin + "/api/v1/" + path, headers=headers, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps(data).encode()
    with client.open(request, timeout=15) as reply:
        return reply.read()


def sample(chat):
    names = ["ia-validation-" + s + "-1" for s in ("api", "worker", "postgres", "redis")]
    args = [
        "docker",
        "stats",
        "--no-stream",
        "--format",
        "{{.Name}} {{.CPUPerc}} {{.MemUsage}}",
        *names,
    ]
    path = "conversations/" + chat
    call("memory/sempre_teste?id=" + chat, {"text": "Exemplo para medição"}, "PUT")
    for _ in range(3):
        with subprocess.Popen(args, stdout=subprocess.PIPE, text=True) as proc:
            for _ in range(3):
                events = call(
                    path + "/responses", {"text": "/contexto medicao", "request_id": str(uuid4())}
                )
                assert b"event: completed" in events
                assert json.loads(call("conversations?q=medicao"))[0]["id"] == chat
                assert json.loads(call(path + "/messages?limit=10"))
            output, _ = proc.communicate(timeout=15)
            if proc.returncode:
                raise RuntimeError("Estatísticas indisponíveis")
            print(output)
    subprocess.run(
        TEST + ["exec", "-T", "api", "du", "-sk", "/srv/backend/data/objects"], cwd=ROOT, check=True
    )
    print("9 respostas, 9 buscas, 9 páginas de histórico e memória manual.")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--sample", action="store_true")
    options = cli.parse_args()
    name = "smoke" + secrets.token_hex(6)
    password = secrets.token_urlsafe(24)
    subprocess.run(
        TEST + ["exec", "-T", "api", "python", "-m", "app.manage", name],
        cwd=ROOT,
        input=(password + "\n" + password + "\n").encode(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    headers["X-CSRF-Token"] = json.loads(
        call("auth/login", {"username": name, "password": password})
    )["csrf"]
    if not __debug__ or json.loads(call("capabilities"))["provider"] != "mock":
        raise RuntimeError("Este teste exige validação ativa e o provedor simulado.")
    output = call("conversations/responses", {"text": "/artefato", "request_id": str(uuid4())})
    events = [json.loads(line[6:]) for line in output.splitlines() if line.startswith(b"data: ")]
    chat = events[0]["conversation_id"]
    asset = events[-1]["files"][0]["id"]
    call("conversations/" + chat, {"pinned": True, "archived": True}, "PATCH")
    original = call("files/" + asset + "/content")
    assert b"Artefato de teste" in original
    subprocess.run(
        TEST + ["restart", "--timeout", "100", "api", "worker", "redis", "postgres"],
        cwd=ROOT,
        check=True,
    )
    for _ in range(90):
        try:
            with urllib.request.urlopen(origin + "/health/ready", timeout=3) as result:
                if result.status == 200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise TimeoutError("Serviços indisponíveis")
    assert call("files/" + asset + "/content") == original
    row = json.loads(call("conversations/" + chat))
    assert row["pinned"] and row["archived"]
    assert len(json.loads(call("conversations/" + chat + "/messages"))) == 2
    print("Persistência validada após reinício de PostgreSQL, Redis, API e worker.")
    if options.sample:
        sample(chat)


if __name__ == "__main__":
    main()
