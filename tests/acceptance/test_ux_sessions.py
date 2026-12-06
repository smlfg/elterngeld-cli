"""Akzeptanztests für die Sitzungen aus docs/UX.md (Subprozess gegen Fake-Server)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HARNESS = REPO / "tests" / "harness"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HARNESS))

from cli_subprocess import run_cli_pty  # noqa: E402
from fake_server import FakeServer  # noqa: E402
from ux_spec import parse  # noqa: E402

SPEC = parse(REPO / "docs" / "UX.md")


@pytest.fixture()
def fake_server():
    with FakeServer(SPEC, REPO) as server:
        yield server


def _env(server: FakeServer) -> dict[str, str]:
    return {"ELTERNGELD_BASE_URL": server.base_url}


def test_sitzung_basiselterngeld(fake_server):
    rc, out = run_cli_pty(
        ["berechne", "3000", "--geburt", "2026-03-10"], _env(fake_server)
    )
    assert rc == 0, out
    assert "Basiselterngeld: 1.274,65 €" in out
    assert "Summe: 15.295,80 €" in out
    assert "Unverbindliche Berechnung" in out


def test_sitzung_planer_und_plus(fake_server):
    env = _env(fake_server)
    rc, out = run_cli_pty(
        ["planer", "--a", "basis:1-12", "--b", "basis:13-14"], env
    )
    assert rc == 0, out
    assert "Basis-Kontingent: 14 Monate" in out
    assert "Verplant: 14 Monate" in out
    assert "Keine Regelverstöße" in out

    rc, out = run_cli_pty(
        [
            "berechne",
            "2500",
            "--geburt",
            "2025-04-17",
            "--steuerklasse",
            "IV",
            "--plan",
            "plus:1-10",
            "--teilzeit",
            "8-9:3657.24",
        ],
        env,
    )
    assert rc == 0, out
    assert "Plusbetrag: 539,56 €" in out
    assert "Lebensmonat 8: 150,00 €" in out


def test_sitzung_quellen_pruefen(fake_server):
    rc, out = run_cli_pty(["quellen", "--pruefen"], _env(fake_server))
    assert rc == 0, out
    assert "§ 2 BEEG: 67 Prozent" in out
    assert "bestätigt" in out
    assert "Alle geprüften Werte bestätigt." in out
    pfade = {request.path for request in fake_server.requests}
    assert {
        "/beeg/__1.html",
        "/beeg/__2.html",
        "/beeg/__2a.html",
        "/beeg/__4a.html",
        "/beeg/__4b.html",
    } <= pfade


def test_sitzung_ungueltige_steuerklasse(fake_server):
    rc, out = run_cli_pty(
        ["netto", "3000", "--geburt", "2026-03-10", "--steuerklasse", "VII"],
        _env(fake_server),
    )
    assert rc == 2, out
    assert "Steuerklasse" in out
    assert "I, II, III, IV, V, VI" in out
    assert "Traceback" not in out
