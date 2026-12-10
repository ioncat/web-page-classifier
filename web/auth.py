"""HTTP Basic Auth для Web UI: включается, когда задан WEB_PASSWORD."""
import os
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

security = HTTPBasic(auto_error=False)

WEB_USER     = os.getenv("WEB_USER", "admin")
WEB_PASSWORD = os.getenv("WEB_PASSWORD", "")


def verify_auth(credentials: HTTPBasicCredentials | None = Depends(security)) -> str | None:
    if not WEB_PASSWORD:
        return None  # пароль не задан: UI открыт, сервер слушает только localhost
    ok_user = credentials is not None and secrets.compare_digest(credentials.username.encode(), WEB_USER.encode())
    ok_pass = credentials is not None and secrets.compare_digest(credentials.password.encode(), WEB_PASSWORD.encode())
    if not (ok_user and ok_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учётные данные",
            headers={"WWW-Authenticate": "Basic realm='web-page-classifier'"},
        )
    return credentials.username
