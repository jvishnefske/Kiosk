from urllib.parse import urlsplit

import pytest

from conftest import csrf_token
from kiosk.redirects import is_local_path

OFF_SITE_TARGETS = [
    "https://evil.example/",
    "http://evil.example",
    "//evil.example",
    "///evil.example",
    "/\\evil.example",
    "\\\\evil.example",
    "/\t/evil.example",
    "/\n/evil.example",
    "javascript:alert(1)",
    "evil.example",
    "",
    None,
]


@pytest.mark.parametrize("target", ["/", "/account", "/account?tab=1", "/about#top"])
def test_local_paths_are_accepted(target):
    assert is_local_path(target)


@pytest.mark.parametrize("target", OFF_SITE_TARGETS)
def test_off_site_targets_are_rejected(target):
    assert not is_local_path(target)


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/account", "/account"),
        ("/account?tab=1", "/account"),
        ("/about", "/about"),
        ("/no-such-page", "/home"),
        ("/static/main.css", "/home"),
        ("/logout/", "/home"),
    ]
    + [(target, "/home") for target in OFF_SITE_TARGETS],
)
def test_next_page_url_stays_on_known_pages(app, target, expected):
    from kiosk.routes import next_page_url

    with app.test_request_context():
        assert next_page_url(target) == expected


def log_in(client, email, password, next_target):
    token = csrf_token(client, "/login")
    return client.post(
        "/login",
        query_string={"next": next_target},
        data={"email": email, "password": password, "csrf_token": token},
    )


@pytest.mark.parametrize("next_target", ["https://evil.example/", "//evil.example", "/\\evil.example"])
def test_login_never_redirects_off_site(client, member, next_target):
    response = log_in(client, *member, next_target)
    assert response.status_code == 302
    location = urlsplit(response.headers["Location"])
    assert location.netloc in ("", "localhost")
    assert location.path == "/home"


def test_login_follows_a_local_next_page(client, member):
    response = log_in(client, *member, "/account")
    assert response.status_code == 302
    assert response.headers["Location"] == "/account"
