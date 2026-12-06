"""Fehlerpfade des einzigen Netzbefehls: `quellen --pruefen`.

Geprüft werden die vier Formen, in denen eine Quelle „nicht gefunden“ sein kann:
HTTP 404, HTTP 410, 302-Redirect auf die Startseite und HTTP 200 mit falschem
Inhaltstyp (text/plain beziehungsweise application/json statt text/html).
Jede Form muss Exit 1 mit „nicht gefunden“ und einem nächsten Schritt liefern,
nie Exit 0 und nie einen Traceback. Ein Netzwerkfehler endet mit Exit 3.
"""

from __future__ import annotations

import socket
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli_subprocess import run_cli  # noqa: E402

HTML = b"<html><body><h1>BEEG</h1><p>67 Prozent</p></body></html>"
START = b"<html><body><h1>Startseite</h1></body></html>"


@contextmanager
def _server(
    status: int = 200,
    content_type: str = "text/html; charset=utf-8",
    body: bytes = HTML,
    location: str | None = None,
):
    """Lokaler Server; ``location`` macht aus dem ersten Treffer einen Redirect."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # noqa: D401 - leise
            return

        def do_GET(self):  # noqa: N802 - http.server-API
            if location is not None and self.path.rstrip("/") == "/start":
                payload = START
                ctype = "text/html; charset=utf-8"
                self.send_response(200)
            else:
                payload = body
                ctype = content_type
                self.send_response(status)
                if location is not None:
                    self.send_header("Location", location)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _closed_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _gesamt(res) -> str:
    return (res.stdout or "") + (res.stderr or "")


def _hat_naechsten_schritt(text: str) -> bool:
    klein = text.lower()
    return any(
        wort in klein
        for wort in ("elterngeld_base_url", "prüf", "später", "versuch", "seite")
    )


@pytest.mark.parametrize(
    ("status", "content_type", "location"),
    [
        pytest.param(404, "text/html; charset=utf-8", None, id="404-nicht-gefunden"),
        pytest.param(410, "text/html; charset=utf-8", None, id="410-weggefallen"),
        pytest.param(302, "text/html; charset=utf-8", "/start", id="302-redirect-startseite"),
        pytest.param(200, "text/plain; charset=utf-8", None, id="200-text-plain-statt-text-html"),
        pytest.param(200, "application/json", None, id="200-json-statt-text-html"),
    ],
)
def test_quellen_pruefen_meldet_nicht_gefunden(status, content_type, location):
    with _server(status=status, content_type=content_type, location=location) as base_url:
        res = run_cli(["quellen", "--pruefen"], {"ELTERNGELD_BASE_URL": base_url})
    gesamt = _gesamt(res)
    assert res.returncode == 1, gesamt
    assert "nicht gefunden" in gesamt.lower()
    assert "Traceback" not in gesamt
    assert _hat_naechsten_schritt(gesamt), gesamt


def test_quellen_pruefen_netzfehler_exit3():
    port = _closed_port()
    res = run_cli(
        ["quellen", "--pruefen"],
        {"ELTERNGELD_BASE_URL": f"http://127.0.0.1:{port}"},
    )
    gesamt = _gesamt(res)
    assert res.returncode == 3, gesamt
    assert "Traceback" not in gesamt
    assert _hat_naechsten_schritt(gesamt), gesamt
