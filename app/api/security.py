import secrets
from typing import Annotated

from fastapi import Header, HTTPException

from app.config import get_settings


def require_api_key(x_api_key: Annotated[str, Header()] = "") -> None:
    expected = get_settings().api_key
    if not expected or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid API key")
