import os
import re
import secrets

import pytest

# The app reads its configuration when the kiosk package is first imported,
# so the environment is set here and the package is imported in the fixtures.
os.environ["SECRET_KEY"] = secrets.token_hex(32)
os.environ["KIOSK_DATABASE_URI"] = "sqlite:///:memory:"

CSRF_FIELD = re.compile(r'name="csrf_token" type="hidden" value="([^"]+)"')


@pytest.fixture()
def app():
    from kiosk import app as kiosk_app
    from kiosk import db

    kiosk_app.config.update(TESTING=True, BCRYPT_LOG_ROUNDS=4)
    with kiosk_app.app_context():
        db.drop_all()
        db.create_all()
        yield kiosk_app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def member(app):
    from kiosk import bcrypt, db
    from kiosk.models import User

    password = secrets.token_urlsafe(16)
    user = User(
        username="member",
        email="member@example.com",
        password=bcrypt.generate_password_hash(password).decode("utf-8"),
    )
    db.session.add(user)
    db.session.commit()
    return user.email, password


def csrf_token(client, path):
    page = client.get(path)
    match = CSRF_FIELD.search(page.get_data(as_text=True))
    assert match, f"no csrf_token field on {path}"
    return match.group(1)
