import socket
import sys
from http.client import HTTPResponse
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "path, expected",
    [
        ("/about:blank", 404),
        ("/countries/BRA/about:blank?frame=1", 404),
        ("/nested/about%3Ablank", 404),
        ("/about:blanket", 200),
        ("/v1.2/about.html", 200),
        ("/missing.js", 404),
    ],
)
def test_spa_fallback(tmp_path, monkeypatch, path, expected):
    monkeypatch.syspath_prepend(Path(__file__).resolve().parents[1] / "scripts/web")
    from serving.static_handler import CORSHandler

    home = b'<iframe src="/about:blank"></iframe>'
    (tmp_path / "index.html").write_bytes(home)
    monkeypatch.setattr(sys, "argv", ["static_handler.py", "0", str(tmp_path)])

    client, server = socket.socketpair()
    with client, server:
        client.settimeout(5)
        server.settimeout(5)
        client.sendall(f"GET {path} HTTP/1.0\r\n\r\n".encode("ascii"))
        CORSHandler(server, ("127.0.0.1", 0), None)
        with HTTPResponse(client) as response:
            response.begin()
            assert response.status == expected
            if expected == 200:
                assert response.read() == home
