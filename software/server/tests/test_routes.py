"""Page, account and form behaviour of the kiosk web app."""
import io
import runpy
from pathlib import Path

import pytest
from PIL import Image

from conftest import csrf_token

SERVER_DIR = Path(__file__).resolve().parent.parent


def log_in(client, email, password):
    token = csrf_token(client, "/login")
    return client.post("/login", data={"email": email, "password": password, "csrf_token": token})


def register(client, username, email, password="correct horse battery"):
    token = csrf_token(client, "/register")
    return client.post(
        "/register",
        data={
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": token,
        },
    )


@pytest.mark.parametrize("path", ["/", "/home"])
def test_home_lists_the_posts(client, path):
    response = client.get(path)
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Blog Post 1" in page
    assert "Blog Post 2" in page


def test_about_page(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert "About" in response.get_data(as_text=True)


def test_register_creates_a_user_with_a_hashed_password(app, client):
    from kiosk import bcrypt
    from kiosk.models import User

    response = register(client, "newbie", "newbie@example.com")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    user = User.query.filter_by(email="newbie@example.com").one()
    assert user.username == "newbie"
    assert user.password != "correct horse battery"
    assert bcrypt.check_password_hash(user.password, "correct horse battery")
    assert user.image_file == "default.jpg"


@pytest.mark.parametrize(
    ("username", "email", "message"),
    [
        ("member", "other@example.com", "That username is taken"),
        ("other", "member@example.com", "That email is taken"),
    ],
)
def test_register_rejects_taken_username_or_email(client, member, username, email, message):
    from kiosk.models import User

    response = register(client, username, email)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert User.query.count() == 1


def test_register_rejects_mismatched_passwords(client):
    from kiosk.models import User

    token = csrf_token(client, "/register")
    response = client.post(
        "/register",
        data={
            "username": "newbie",
            "email": "newbie@example.com",
            "password": "one password",
            "confirm_password": "another password",
            "csrf_token": token,
        },
    )
    assert response.status_code == 200
    assert User.query.count() == 0


def test_wrong_password_is_refused(client, member):
    email, _password = member
    response = log_in(client, email, "not the password")
    assert response.status_code == 200
    assert "Login Unsuccessful" in response.get_data(as_text=True)
    assert client.get("/account").status_code == 302


def test_unknown_email_is_refused(client, member):
    response = log_in(client, "nobody@example.com", "whatever")
    assert "Login Unsuccessful" in response.get_data(as_text=True)


@pytest.mark.parametrize("path", ["/login", "/register"])
def test_logged_in_users_are_sent_home(client, member, path):
    log_in(client, *member)
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"] == "/home"


def test_logout_ends_the_session(client, member):
    log_in(client, *member)
    assert client.get("/account").status_code == 200
    response = client.get("/logout")
    assert response.headers["Location"] == "/home"
    account = client.get("/account")
    assert account.status_code == 302
    assert account.headers["Location"].startswith("/login")


def test_account_page_shows_the_current_details(client, member):
    log_in(client, *member)
    page = client.get("/account").get_data(as_text=True)
    assert 'value="member"' in page
    assert 'value="member@example.com"' in page
    assert "/static/profile_pics/default.jpg" in page


def update_account(client, **fields):
    token = csrf_token(client, "/account")
    data = {"username": "member", "email": "member@example.com", "csrf_token": token}
    data.update(fields)
    return client.post("/account", data=data, content_type="multipart/form-data")


def test_account_update_changes_name_and_email(client, member):
    from kiosk.models import User

    log_in(client, *member)
    response = update_account(client, username="renamed", email="renamed@example.com")
    assert response.status_code == 302
    assert response.headers["Location"] == "/account"
    user = User.query.one()
    assert (user.username, user.email) == ("renamed", "renamed@example.com")


def test_account_update_keeping_own_details_is_allowed(client, member):
    log_in(client, *member)
    assert update_account(client).status_code == 302


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("username", "taken", "That username is taken"),
        ("email", "taken@example.com", "That email is taken"),
    ],
)
def test_account_update_rejects_another_users_details(app, client, member, field, value, message):
    from kiosk import db
    from kiosk.models import User

    db.session.add(User(username="taken", email="taken@example.com", password="x"))
    db.session.commit()
    log_in(client, *member)
    response = update_account(client, **{field: value})
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert User.query.filter_by(username="member").one().email == "member@example.com"


def _png(size):
    data = io.BytesIO()
    Image.new("RGB", size, "red").save(data, format="PNG")
    data.seek(0)
    return data


def test_profile_picture_is_saved_as_a_thumbnail(app, client, member):
    from kiosk.models import User

    log_in(client, *member)
    response = update_account(client, picture=(_png((400, 200)), "me.png"))
    assert response.status_code == 302
    image_file = User.query.one().image_file
    assert image_file.endswith(".png")
    assert image_file != "me.png"
    saved_path = Path(app.root_path) / "static" / "profile_pics" / image_file
    try:
        with Image.open(saved_path) as saved:
            assert saved.size == (125, 63)
    finally:
        saved_path.unlink()


def test_profile_picture_must_be_jpg_or_png(client, member):
    log_in(client, *member)
    response = update_account(client, picture=(io.BytesIO(b"GIF89a"), "me.gif"))
    assert response.status_code == 200
    assert "File does not have an approved extension" in response.get_data(as_text=True)


def test_model_reprs(app, member):
    from kiosk import db
    from kiosk.models import Post, User, load_user

    user = User.query.one()
    assert repr(user) == "User('member', 'member@example.com', 'default.jpg')"
    post = Post(title="Hello", content="Body", author=user)
    db.session.add(post)
    db.session.commit()
    assert repr(post).startswith("Post('Hello', '")
    assert user.posts == [post]
    assert load_user(str(user.id)) == user
    assert load_user("999") is None


def test_run_py_starts_the_app(monkeypatch):
    from kiosk import app

    calls = []
    monkeypatch.setattr(app, "run", lambda **kwargs: calls.append(kwargs))
    runpy.run_path(str(SERVER_DIR / "run.py"), run_name="__main__")
    assert calls == [{}]
