import pytest

INVALID_KEY_DETAIL = "Invalid or missing API key"


def test_missing_api_key_returns_401(anonymous_client):
    response = anonymous_client.get("/tasks")
    assert response.status_code == 401
    assert response.json() == {"detail": INVALID_KEY_DETAIL}
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_valid_api_key_returns_200(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_wrong_api_key_returns_401(anonymous_client):
    response = anonymous_client.get("/tasks", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401
    assert response.json() == {"detail": INVALID_KEY_DETAIL}
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_health_is_public(anonymous_client, monkeypatch):
    monkeypatch.delenv("TASKBOARD_API_KEY", raising=False)
    response = anonymous_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("server_key", [None, ""], ids=["missing", "empty"])
def test_server_without_api_key_fails_closed(client, monkeypatch, server_key):
    if server_key is None:
        monkeypatch.delenv("TASKBOARD_API_KEY", raising=False)
    else:
        monkeypatch.setenv("TASKBOARD_API_KEY", server_key)
    response = client.get("/tasks")
    assert response.status_code == 503
    assert response.json() == {"detail": "Server misconfigured"}
