"""Fuzz the post-login ``next`` handling: it must never leave the site."""

import os
import secrets
import sys
from urllib.parse import urljoin, urlsplit

import atheris

os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))
os.environ.setdefault("KIOSK_DATABASE_URI", "sqlite:///:memory:")

with atheris.instrument_imports():
    from kiosk import app
    from kiosk.redirects import is_local_path
    from kiosk.routes import next_page_url

BASE = "https://kiosk.invalid/login"
KNOWN_PAGES = {"/", "/home", "/about", "/register", "/login", "/logout", "/account"}


def test_one_input(data):
    target = data.decode("utf-8", errors="replace")
    if is_local_path(target):
        joined = urlsplit(urljoin(BASE, target))
        if joined.netloc != "kiosk.invalid" or joined.scheme != "https":
            raise AssertionError(f"accepted {target!r} resolves to {joined.geturl()!r}")
    with app.test_request_context():
        url = next_page_url(target)
    if url not in KNOWN_PAGES:
        raise AssertionError(f"next={target!r} produced {url!r}")


def main():
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
