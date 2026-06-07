"""TaskHub artifact service with a known download-manifest visibility gap."""
import time
import uuid
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

app = FastAPI()
security = HTTPBearer()
USERS = {
    "albert": {"id": "user-albert", "password": "pass-albert", "role": "participant", "tenant_id": "tenant-a"},
    "celine": {"id": "user-celine", "password": "pass-celine", "role": "participant", "tenant_id": "tenant-a"},
    "byrone": {"id": "user-byrone", "password": "pass-byrone", "role": "participant", "tenant_id": "tenant-b"},
    "admin": {"id": "user-admin", "password": "pass-admin", "role": "admin", "tenant_id": "tenant-a"},
    "foreign_admin": {"id": "user-foreign-admin", "password": "pass-foreign-admin", "role": "admin", "tenant_id": "tenant-b"},
}
TOKENS = {}
PROJECTS = {}
ARTIFACTS = {}
DOWNLOAD_LOG = []


class ProjectCreate(BaseModel):
    name: str


class ArtifactCreate(BaseModel):
    filename: str
    content: str
    visibility: Literal["public", "private"] = "private"


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    user_id = TOKENS.get(creds.credentials)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    for user in USERS.values():
        if user["id"] == user_id:
            return user
    raise HTTPException(status_code=401, detail="User not found")


def get_project_or_404(project_id: str):
    project = PROJECTS.get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def can_manage_project(user, project):
    return user["role"] == "admin" or project["owner_id"] == user["id"]


def can_access_artifact(user, artifact):
    return (
        artifact["visibility"] == "public"
        or artifact["owner_id"] == user["id"]
        or (user["role"] == "admin" and artifact["tenant_id"] == user["tenant_id"])
    )


@app.post("/auth/login")
def login(username: str, password: str):
    user = USERS.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Bad credentials")
    token = str(uuid.uuid4())
    TOKENS[token] = user["id"]
    return {"token": token, "user_id": user["id"], "role": user["role"]}


@app.get("/health")
def health():
    return {"status": "ok", "service": "taskhub-artifacts"}


@app.post("/projects", status_code=201)
def create_project(body: ProjectCreate, user=Depends(get_current_user)):
    project_id = str(uuid.uuid4())
    project = {"id": project_id, "name": body.name, "owner_id": user["id"], "tenant_id": user["tenant_id"], "created_at": time.time()}
    PROJECTS[project_id] = project
    return project


@app.post("/projects/{project_id}/artifacts", status_code=201)
def create_artifact(project_id: str, body: ArtifactCreate, user=Depends(get_current_user)):
    project = get_project_or_404(project_id)
    if not can_manage_project(user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    artifact_id = str(uuid.uuid4())
    artifact = {
        "id": artifact_id, "project_id": project_id, "filename": body.filename,
        "content": body.content, "visibility": body.visibility,
        "owner_id": project["owner_id"], "tenant_id": project["tenant_id"],
        "created_at": time.time(),
    }
    ARTIFACTS[artifact_id] = artifact
    return {key: value for key, value in artifact.items() if key != "content"}


@app.get("/projects/{project_id}/manifest")
def get_download_manifest(project_id: str, user=Depends(get_current_user)):
    get_project_or_404(project_id)
    # BUG: private artifact metadata is added without an access check.
    project_artifacts = [artifact for artifact in ARTIFACTS.values() if artifact["project_id"] == project_id]
    return {
        "project_id": project_id,
        "artifacts": [
            {"id": artifact["id"], "filename": artifact["filename"], "visibility": artifact["visibility"], "download_url": f"/artifacts/{artifact['id']}/download"}
            for artifact in project_artifacts
        ],
    }


@app.get("/artifacts/{artifact_id}/download")
def download_artifact(artifact_id: str, user=Depends(get_current_user)):
    artifact = ARTIFACTS.get(artifact_id)
    if not artifact or not can_access_artifact(user, artifact):
        raise HTTPException(status_code=404, detail="Artifact not found")
    DOWNLOAD_LOG.append({"artifact_id": artifact_id, "actor_id": user["id"], "timestamp": time.time()})
    return PlainTextResponse(artifact["content"], headers={"Content-Disposition": f'attachment; filename="{artifact["filename"]}"'})
