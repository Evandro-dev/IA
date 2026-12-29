"""Local HTTPS entry point. The plain HTTP listener only redirects browser navigation."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlsplit

import uvicorn

ORIGIN = "https://localhost:8443"


class Redirect(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *_):
        # Request paths can contain OAuth codes. Do not write access logs.
        pass

    def do_GET(self):
        if self.headers.get("Host") not in {"localhost:8000", "127.0.0.1:8000"}:
            self.send_error(400)
            return
        # Keep only the path. Never replay an insecure callback or forward query parameters.
        path = urlsplit(self.path).path
        if not path.startswith("/") or path.startswith("/api/") or "\\" in path:
            self.send_error(421)
            return
        self.send_response(302)
        self.send_header("Location", ORIGIN + quote(path, safe="/%-._~"))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET


if __name__ == "__main__":
    from app.core.config import settings

    if settings.work_mode != "development" or settings.public_origin != ORIGIN:
        raise SystemExit("Perfil HTTPS exclusivo para desenvolvimento em localhost.")
    with ThreadingHTTPServer(("0.0.0.0", 8000), Redirect) as entry:
        thread = threading.Thread(target=entry.serve_forever, daemon=True)
        thread.start()
        try:
            uvicorn.run(
                "app.entrypoints.main:app",
                host="0.0.0.0",
                port=8443,
                access_log=False,
                ssl_keyfile="/run/https/server.key",
                ssl_certfile="/run/https/server.crt",
                proxy_headers=False,
                timeout_graceful_shutdown=25,
            )
        finally:
            entry.shutdown()
            thread.join()
