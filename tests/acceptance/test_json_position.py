"""`--json` muss vor und nach jedem Unterkommando genau ein JSON-Objekt liefern.

Geprüft wird jede Stellung ohne TTY und an einem Pseudo-Terminal (pty), weil
die globale Option sonst je nach Argumentreihenfolge verloren gehen kann.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HARNESS = REPO / "tests" / "harness"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HARNESS))

from cli_subprocess import run_cli, run_cli_pty  # noqa: E402
from fake_server import FakeServer  # noqa: E402
from ux_spec import parse  # noqa: E402

SPEC = parse(REPO / "docs" / "UX.md")

KOMMANDOS = [
    ("netto", ["netto", "3000", "--geburt", "2026-03-10", "--steuerklasse", "I"]),
    ("berechne", ["berechne", "3000", "--geburt", "2026-03-10"]),
    ("planer", ["planer", "--a", "basis:1-12", "--b", "basis:13-14"]),
    ("anspruch", ["anspruch", "--zve", "100000"]),
    ("quellen", ["quellen", "--pruefen"]),
]
IDS = [name for name, _ in KOMMANDOS]


@pytest.fixture()
def fake_server():
    with FakeServer(SPEC, REPO) as server:
        yield server


def _env(server: FakeServer) -> dict[str, str]:
    return {"ELTERNGELD_BASE_URL": server.base_url}


def _genau_ein_objekt(text: str) -> dict:
    daten = json.loads(text)
    assert isinstance(daten, dict), text
    _, ende = json.JSONDecoder().raw_decode(text.lstrip())
    assert text.lstrip()[ende:].strip() == "", text
    return daten


@pytest.mark.parametrize(("name", "kommando"), KOMMANDOS, ids=IDS)
def test_json_vor_und_nach_unterkommando(name, kommando, fake_server):
    for argv in (["--json", *kommando], [*kommando, "--json"]):
        res = run_cli(argv, _env(fake_server))
        assert res.returncode == 0, res.stderr + res.stdout
        _genau_ein_objekt(res.stdout)


@pytest.mark.parametrize(("name", "kommando"), KOMMANDOS, ids=IDS)
def test_json_vor_und_nach_unterkommando_im_tty(name, kommando, fake_server):
    for argv in (["--json", *kommando], [*kommando, "--json"]):
        rc, out = run_cli_pty(argv, _env(fake_server))
        assert rc == 0, out
        _genau_ein_objekt(out)
