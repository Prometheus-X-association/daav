"""
DAAV component-level tests, run through the HTTP API of a running DAAV backend (see conftest.py).

They automate the test cases of docs/design-document.md ("Testing Independent Features"):
    TC0 backend health, TC1 API documentation, TC2 authentication, TC3 dataset creation,
    TC4 dataset content, TC6 workflow creation, TC7 workflow execution,
plus the publication of the workflow result through the API output, and the isolation between users.
TC5 (connection of two nodes in the visual editor) is a user interface action: it is covered by the
frontend tests and the manual scenarios.
"""
import io
import secrets
import uuid

import pytest

from conftest import requires_daav

pytestmark = requires_daav

ROWS = [
    {"id": 1, "name": "Alice", "city": "Paris", "score": 12},
    {"id": 2, "name": "Bob", "city": "Lyon", "score": 15},
    {"id": 3, "name": "Chloe", "city": "Paris", "score": 18},
]
CSV = "id,name,city,score\n" + "".join(f"{r['id']},{r['name']},{r['city']},{r['score']}\n" for r in ROWS)
COMPLETE, VALID = 2, 3  # StatusNode: the editor saves a configured node as Complete


def create_file_dataset(client, name):
    """Upload a CSV file and declare it as a file dataset; return the stored dataset."""
    upload = client.post("/datasets/uploadFile", files={"file": (f"{name}.csv", io.BytesIO(CSV.encode()), "text/csv")})
    assert upload.status_code == 200, upload.text
    file_path = upload.json()[0]["filepath"]

    response = client.post("/datasets/", json={
        "type": "file", "name": name, "inputType": "file",
        "filePath": file_path, "csvHeader": "0", "csvDelimiter": ",",
    })
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "Connection added"

    datasets = client.get("/datasets/").json()
    return next(d for d in datasets if d["name"] == name)


def port(name):
    return {"id": uuid.uuid4().hex[:16], "label": name, "socket": {"name": "FlatObjectSocket"}}


def file_to_api_workflow(name, dataset_id, url, token):
    """Workflow of two nodes: the file dataset (DataFileBlock) published on /api/<url> (ApiOutput)."""
    return {
        "name": name,
        "schema": {
            "nodes": [
                {
                    "id": "input-node", "type": "DataFileBlock", "label": "File input",
                    "inputs": {}, "outputs": {"out": port("Data")}, "controls": {},
                    "data": {"status": COMPLETE, "selectDataSource": {"value": dataset_id}},
                },
                {
                    "id": "api-output-node", "type": "ApiOutput", "label": "API output",
                    "inputs": {"in": port("Data")}, "outputs": {}, "controls": {},
                    "data": {
                        "status": COMPLETE, "nameInput": {"value": name},
                        "urlInput": {"value": url}, "tokenInput": {"value": token},
                    },
                },
            ],
            "connections": [{
                "id": "connection", "sourceNode": "input-node", "targetNode": "api-output-node",
                "sourcePort": "out", "targetPort": "in",
            }],
        },
    }


@pytest.fixture(scope="module")
def dataset(user):
    client, _ = user
    stored = create_file_dataset(client, f"ct-dataset-{secrets.token_hex(4)}")
    yield stored
    client.delete(f"/datasets/{stored['id']}")


@pytest.fixture(scope="module")
def workflow(user, dataset):
    client, _ = user
    url, token = f"ct-{secrets.token_hex(4)}", secrets.token_urlsafe(24)
    response = client.post("/workflows/", json=file_to_api_workflow(f"ct-workflow-{url}", dataset["id"], url, token))
    assert response.status_code == 201, response.text
    created = response.json()
    yield {**created, "url": url, "token": token}
    client.delete(f"/workflows/{created['id']}")


# TC0 - Backend health check
def test_tc0_backend_is_healthy(anonymous):
    response = anonymous.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# TC1 - API documentation
def test_tc1_api_documentation_is_served(anonymous):
    docs = anonymous.get("/docs")
    assert docs.status_code == 200
    assert "swagger" in docs.text.lower()

    paths = anonymous.get("/openapi.json").json()["paths"]
    for path in ("/auth/login", "/datasets/", "/workflows/", "/workflows/execute/{id}", "/api/{custom_path}"):
        assert path in paths


# TC2 - Authentication
def test_tc2_wrong_password_is_refused(anonymous, user):
    _, info = user
    response = anonymous.post("/auth/login", json={"username": info["username"], "password": "Wrong-password-1!"})
    assert response.status_code == 401


def test_tc2_protected_routes_require_a_valid_token(anonymous):
    assert anonymous.get("/datasets/").status_code == 401
    assert anonymous.get("/workflows/", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_tc2_logged_in_user_gets_its_profile(user):
    client, info = user
    response = client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["username"] == info["username"]
    assert response.json()["role"] == "user"


def test_tc2_refresh_token_gives_a_new_access_token(anonymous, user):
    _, info = user
    tokens = anonymous.post("/auth/login", json={"username": info["username"], "password": info["password"]}).json()
    response = anonymous.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    assert response.json()["access_token"]


# TC3 - Dataset creation
def test_tc3_created_dataset_is_listed(user, dataset):
    client, _ = user
    assert dataset["type"] == "file"
    assert any(d["id"] == dataset["id"] for d in client.get("/datasets/").json())
    assert client.get(f"/datasets/{dataset['id']}").status_code == 200


def test_tc3_upload_of_a_forbidden_file_type_is_refused(user):
    client, _ = user
    response = client.post("/datasets/uploadFile", files={"file": ("script.sh", io.BytesIO(b"echo 1"), "text/plain")})
    assert response.status_code == 400


# TC4 - Dataset content
def test_tc4_dataset_content_is_returned(user, dataset):
    client, _ = user
    response = client.post("/datasets/getContentDataset", json={
        "dataset": {"id": dataset["id"], "type": "file", "name": dataset["name"]},
        "pagination": {"page": 1, "perPage": 10},
        "datasetParams": {},
    })
    assert response.status_code == 200, response.text
    assert response.json()["data"] == ROWS


# TC6 - Workflow creation
def test_tc6_created_workflow_is_stored(user, workflow):
    client, _ = user
    response = client.get(f"/workflows/{workflow['id']}")
    assert response.status_code == 200
    stored = response.json()
    assert stored["name"] == workflow["name"]
    assert [n["type"] for n in stored["schema"]["nodes"]] == ["DataFileBlock", "ApiOutput"]
    assert any(w["id"] == workflow["id"] for w in client.get("/workflows/").json())


# TC7 - Workflow execution and publication of the result
def test_tc7_workflow_execution_succeeds(user, workflow):
    client, _ = user
    response = client.post(f"/workflows/execute/{workflow['id']}")
    assert response.status_code == 200, response.text
    statuses = {n["id"]: n["data"].get("status") for n in response.json()["schema"]["nodes"]}
    assert statuses == {"input-node": VALID, "api-output-node": VALID}


def test_tc7_workflow_result_is_published_on_the_api_output(anonymous, user, workflow):
    client, _ = user
    client.post(f"/workflows/execute/{workflow['id']}")
    response = anonymous.get(f"/api/{workflow['url']}", headers={"Authorization": f"Bearer {workflow['token']}"})
    assert response.status_code == 200, response.text
    assert response.json() == ROWS


def test_tc7_api_output_filters_the_result(anonymous, workflow):
    response = anonymous.get(
        f"/api/{workflow['url']}?filter[c][condition][path]=city&filter[c][condition][value]=Paris",
        headers={"Authorization": f"Bearer {workflow['token']}"},
    )
    assert response.status_code == 200, response.text
    assert [row["name"] for row in response.json()] == ["Alice", "Chloe"]


def test_tc7_api_output_requires_the_node_token(anonymous, workflow):
    assert anonymous.get(f"/api/{workflow['url']}").status_code == 403
    response = anonymous.get(f"/api/{workflow['url']}", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 403


# Isolation between users and deletion
def test_datasets_and_workflows_of_a_user_are_not_visible_to_another_user(make_user, dataset, workflow):
    other, _ = make_user()
    assert all(d["id"] != dataset["id"] for d in other.get("/datasets/").json())
    assert all(w["id"] != workflow["id"] for w in other.get("/workflows/").json())
    assert other.post(f"/workflows/execute/{workflow['id']}").status_code in (403, 404)


def test_deleted_dataset_and_workflow_are_gone(user):
    client, _ = user
    stored = create_file_dataset(client, f"ct-deleted-{secrets.token_hex(4)}")
    created = client.post("/workflows/", json=file_to_api_workflow(
        f"ct-deleted-{secrets.token_hex(4)}", stored["id"], f"ct-{secrets.token_hex(4)}", "token")).json()

    assert client.delete(f"/workflows/{created['id']}").status_code == 204
    assert client.get(f"/workflows/{created['id']}").status_code == 404
    assert client.delete(f"/datasets/{stored['id']}").status_code == 200
    assert all(d["id"] != stored["id"] for d in client.get("/datasets/").json())
