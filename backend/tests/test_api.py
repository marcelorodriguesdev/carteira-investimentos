import socket

import pytest
from pytest_socket import SocketBlockedError

from scripts.seed import seed_categories


def test_network_blocked_in_tests():
    with pytest.raises(SocketBlockedError):
        socket.socket(socket.AF_INET)


def test_lists_categories_with_decimal_as_text(client, session):
    seed_categories(session)
    session.commit()
    body = client.get("/api/categories").json()
    assert [(c["slug"], c["target_percent"]) for c in body] == [
        ("stocks", "35.00"), ("br-fixed-income", "60.00"), ("crypto", "5.00"), ("br-stocks", "0.00"),
    ]


def test_serves_frontend(client):
    assert "front" in client.get("/").text
    assert "front" in client.get("/targets").text
    assert "immutable" in client.get("/assets/a.js").headers["cache-control"]
    assert client.get("/assets/old.js").status_code == 404


def test_unknown_api_route_does_not_return_frontend(client):
    assert client.get("/api/nada").status_code == 404


def test_does_not_serve_files_outside_build(client):
    response = client.get("/..%2fteste.db")
    assert "SQLite" not in response.text


def test_rejects_unknown_host(client):
    assert client.get("/api/health", headers={"host": "malicioso.com"}).status_code == 400
