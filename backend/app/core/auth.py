from fastapi.security import APIKeyCookie

COOKIE = "ia_session"

session_cookie = APIKeyCookie(name=COOKIE, auto_error=False)
