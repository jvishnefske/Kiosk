"""Validation of the ``next`` target used after logging in."""

from urllib.parse import urlsplit


def is_local_path(target):
    """Return True when ``target`` is a path on this site and nothing else.

    Accepts only strings that start with a single "/" and carry no scheme,
    host, backslash or control character, since browsers treat a backslash as
    a slash and drop tabs and newlines, which would turn "/\\evil.example" or
    "/\\t/evil.example" into a link to another site.
    """
    if not isinstance(target, str) or not target.startswith("/") or target.startswith("//"):
        return False
    if "\\" in target or any(ord(char) < 0x20 or ord(char) == 0x7F for char in target):
        return False
    parts = urlsplit(target)
    return not parts.scheme and not parts.netloc
