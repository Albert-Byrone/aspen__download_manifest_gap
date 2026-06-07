"""Smoke coverage for the TaskHub artifact API."""
from tests.conftest import auth


def create_artifact(client, token, visibility, content):
    project = client.post("/projects", json={"name": "Release"}, headers=auth(token)).json()
    response = client.post(
        f"/projects/{project['id']}/artifacts",
        json={"filename": f"{visibility}.txt", "content": content, "visibility": visibility},
        headers=auth(token),
    )
    assert response.status_code == 201
    return response.json()


def test_health_identifies_taskhub_artifact_service(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "taskhub-artifacts"}


def test_owner_can_create_project_and_private_artifact(client, albert_token):
    artifact = create_artifact(client, albert_token, "private", "private release notes")
    assert artifact["visibility"] == "private"
    assert "content" not in artifact


def test_public_artifact_can_be_downloaded_by_another_user(client, albert_token, byrone_token):
    artifact = create_artifact(client, albert_token, "public", "public build notes")
    response = client.get(f"/artifacts/{artifact['id']}/download", headers=auth(byrone_token))
    assert response.status_code == 200
    assert response.text == "public build notes"


def test_foreign_user_cannot_download_private_artifact(client, albert_token, byrone_token):
    artifact = create_artifact(client, albert_token, "private", "not for other tenants")
    response = client.get(f"/artifacts/{artifact['id']}/download", headers=auth(byrone_token))
    assert response.status_code == 404
    assert "not for other tenants" not in response.text
