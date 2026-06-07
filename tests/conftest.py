import pytest
from fastapi.testclient import TestClient
from app.main import ARTIFACTS, DOWNLOAD_LOG, PROJECTS, TOKENS, app


@pytest.fixture(autouse=True)
def reset_state():
    TOKENS.clear(); PROJECTS.clear(); ARTIFACTS.clear(); DOWNLOAD_LOG.clear()
    yield
    TOKENS.clear(); PROJECTS.clear(); ARTIFACTS.clear(); DOWNLOAD_LOG.clear()


@pytest.fixture
def client():
    return TestClient(app)


def do_login(client, username, password):
    response = client.post(f"/auth/login?username={username}&password={password}")
    assert response.status_code == 200, f"Login failed for {username}: {response.text}"
    return response.json()["token"]


@pytest.fixture
def albert_token(client):
    return do_login(client, "albert", "pass-albert")


@pytest.fixture
def celine_token(client):
    return do_login(client, "celine", "pass-celine")


@pytest.fixture
def byrone_token(client):
    return do_login(client, "byrone", "pass-byrone")


@pytest.fixture
def admin_token(client):
    return do_login(client, "admin", "pass-admin")


@pytest.fixture
def foreign_admin_token(client):
    return do_login(client, "foreign_admin", "pass-foreign-admin")


def auth(token):
    return {"Authorization": f"Bearer {token}"}
