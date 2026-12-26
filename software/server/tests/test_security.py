import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import csrf_token

SERVER_DIR = Path(__file__).resolve().parent.parent


def test_post_without_csrf_token_is_rejected(client, member):
    email, password = member
    response = client.post("/login", data={"email": email, "password": password})
    assert response.status_code == 400
    assert b"CSRF" in response.data


def test_post_with_wrong_csrf_token_is_rejected(client, member):
    email, password = member
    csrf_token(client, "/login")
    response = client.post("/login", data={"email": email, "password": password, "csrf_token": "forged"})
    assert response.status_code == 400


def test_every_form_carries_a_csrf_token(client):
    for path in ("/login", "/register"):
        assert csrf_token(client, path)


@pytest.mark.parametrize("secret_key", [None, "", "too-short"])
def test_app_refuses_to_start_without_a_secret_key(secret_key):
    env = {key: value for key, value in os.environ.items() if key != "SECRET_KEY"}
    if secret_key is not None:
        env["SECRET_KEY"] = secret_key
    result = subprocess.run(
        [sys.executable, "-c", "import kiosk"],
        cwd=SERVER_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode != 0
    assert "SECRET_KEY must be set" in result.stderr


def test_load_secret_key_returns_the_configured_value(app):
    from kiosk import load_secret_key

    key = secrets.token_hex(20)
    assert load_secret_key({"SECRET_KEY": key}) == key
    with pytest.raises(RuntimeError, match="SECRET_KEY must be set"):
        load_secret_key({})
