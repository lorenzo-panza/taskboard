import os
import secrets

from fastapi import Header, HTTPException


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Reject /tasks requests without the configured API key (SR-1)."""
    expected = os.environ.get("TASKBOARD_API_KEY")
    if not expected:
        raise HTTPException(status_code=503, detail="Server misconfigured")

    if x_api_key is None or not secrets.compare_digest(
        x_api_key.encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
