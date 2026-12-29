import secrets

from starlette.datastructures import MutableHeaders

from app.domain.exceptions import Fault


def apply_headers(h: MutableHeaders, rid: str, correlation: str, *, production: bool):
    h.update(
        {
            "X-Request-ID": rid,
            "X-Correlation-ID": correlation,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(self), geolocation=(), payment=()",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )

    if production:
        h["Strict-Transport-Security"] = "max-age=31536000"


def check_csrf(expected: str, received: str):
    if not secrets.compare_digest(expected.encode(), received.encode()):
        raise Fault(403, "csrf", "Sessão inválida. Atualize a página.")
