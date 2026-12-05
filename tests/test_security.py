from __future__ import annotations

from starlette.requests import Request

from harborvision.security import hash_password, request_token, verify_password


def test_password_hash_uses_salt_and_pbkdf2():
    first = hash_password("a secure password")
    second = hash_password("a secure password")
    assert first.startswith("pbkdf2_sha256$")
    assert first != second
    assert verify_password("a secure password", first)
    assert not verify_password("wrong", first)


def test_query_string_tokens_are_not_accepted_for_stream_authentication():
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/events/stream",
            "headers": [],
            "query_string": b"token=secret",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
        }
    )
    assert request_token(request) is None
