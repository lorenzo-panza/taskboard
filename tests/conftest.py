import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import tasks

TEST_API_KEY = "test-key-not-a-secret"


@pytest.fixture(autouse=True)
def clean_storage():
    tasks.reset_storage()
    yield
    tasks.reset_storage()


@pytest.fixture(autouse=True)
def api_key_env(monkeypatch):
    monkeypatch.setenv("TASKBOARD_API_KEY", TEST_API_KEY)


@pytest.fixture
def client():
    return TestClient(app, headers={"X-API-Key": TEST_API_KEY})


@pytest.fixture
def anonymous_client():
    return TestClient(app)
