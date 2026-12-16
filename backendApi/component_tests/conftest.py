"""
Component-level tests: DAAV is tested as a black box, through its HTTP API, while it runs
(docker-compose stack or local installation). Nothing of the application is imported or mocked.

Configuration (environment variables):
    DAAV_URL                  Backend URL, e.g. http://localhost:8081. The tests are skipped when it is not set.
    DAAV_ADMIN_USER           Admin username (default: admin)
    DAAV_ADMIN_PASSWORD       Admin password. Default: the content of DAAV_ADMIN_PASSWORD_FILE
    DAAV_ADMIN_PASSWORD_FILE  File holding the admin password (default: <repository>/secrets/admin_firstlaunch)
    DAAV_ADMIN_NEW_PASSWORD   Password set when the admin must change the initial password (first login).
                              The next runs log in with it, so the same command works on every run.

The admin creates two temporary users; the scenarios run as these users, and the users are deleted at the end.
"""
import os
import secrets
from pathlib import Path

import httpx
import pytest

DAAV_URL = os.environ.get("DAAV_URL", "").rstrip("/")
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
TIMEOUT = httpx.Timeout(60.0)


requires_daav = pytest.mark.skipif(not DAAV_URL, reason="DAAV_URL is not set (URL of a running DAAV backend)")


def strong_password() -> str:
    """A random password that meets the DAAV password policy."""
    return secrets.token_urlsafe(12) + "-Aa1!"


def _initial_admin_password() -> str:
    password = os.environ.get("DAAV_ADMIN_PASSWORD")
    if password:
        return password
    password_file = Path(os.environ.get("DAAV_ADMIN_PASSWORD_FILE", REPOSITORY_ROOT / "secrets" / "admin_firstlaunch"))
    if not password_file.is_file():
        pytest.fail(f"Set DAAV_ADMIN_PASSWORD, or DAAV_ADMIN_PASSWORD_FILE ({password_file} does not exist)")
    return password_file.read_text().strip()


def login(client: httpx.Client, username: str, password: str) -> httpx.Response:
    return client.post("/auth/login", json={"username": username, "password": password})


def authenticated_client(token: str) -> httpx.Client:
    return httpx.Client(base_url=DAAV_URL, timeout=TIMEOUT, headers={"Authorization": f"Bearer {token}"})


@pytest.fixture(scope="session")
def anonymous():
    with httpx.Client(base_url=DAAV_URL, timeout=TIMEOUT) as client:
        yield client


@pytest.fixture(scope="session")
def admin(anonymous):
    """Client authenticated as the admin. Changes the initial password on the first login."""
    username = os.environ.get("DAAV_ADMIN_USER", "admin")
    password = _initial_admin_password()
    new_password = os.environ.get("DAAV_ADMIN_NEW_PASSWORD")

    response = login(anonymous, username, password)
    if response.status_code == 401 and new_password:
        response = login(anonymous, username, new_password)
        password = new_password
    assert response.status_code == 200, f"Admin login failed: {response.status_code} {response.text}"
    token = response.json()["access_token"]

    me = anonymous.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    if me.get("must_change_password"):
        if not new_password:
            pytest.fail("The admin must change the initial password: set DAAV_ADMIN_NEW_PASSWORD")
        response = anonymous.post(
            "/auth/change-password",
            json={"current_password": password, "new_password": new_password},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, f"Password change failed: {response.status_code} {response.text}"
        token = response.json()["access_token"]

    with authenticated_client(token) as client:
        yield client


@pytest.fixture(scope="session")
def make_user(admin, anonymous):
    """Factory: create a temporary user and return (client, user info). The users are deleted at the end."""
    created = []

    def _make_user(prefix: str = "daav_ct"):
        username = f"{prefix}_{secrets.token_hex(4)}"
        password = strong_password()
        response = admin.post("/auth/register", json={
            "username": username, "email": f"{username}@example.com",
            "full_name": "DAAV component test", "password": password,
        })
        assert response.status_code == 201, f"User creation failed: {response.status_code} {response.text}"
        user = response.json()
        created.append(user["id"])
        token = login(anonymous, username, password).json()["access_token"]
        client = authenticated_client(token)
        clients.append(client)
        return client, {**user, "password": password}

    clients = []
    yield _make_user
    for client in clients:
        client.close()
    for user_id in created:
        admin.delete(f"/auth/users/{user_id}")


@pytest.fixture(scope="session")
def user(make_user):
    """Client of the user who runs the scenarios, and the user info."""
    return make_user()
