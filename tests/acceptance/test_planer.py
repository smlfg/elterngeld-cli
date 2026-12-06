"""Monatsplaner: ohne Plan nur Kontingent und Beispielaufruf (Exit 0),
`monate` enthält ausschließlich belegte Lebensmonate."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli_subprocess import run_cli, run_cli_pty  # noqa: E402


def _json(argv: list[str]) -> tuple[int, dict]:
    res = run_cli(argv)
    assert res.returncode in (0, 2), res.stdout + res.stderr
    daten = json.loads(res.stdout)
    return res.returncode, daten


def test_ohne_plan_json_exit0_mit_kontingent():
    rc, daten = _json(["planer", "--json"])
    assert rc == 0, daten
    assert daten["verstoesse"] == []
    assert daten["kontingent"] == {"basis": 12, "plus": 24, "bonus": 0}
    assert daten["monate"] == []
    assert "beispiel" in daten
    assert daten["beispiel"].startswith("elterngeld planer")


def test_ohne_plan_mit_alleinerziehend_json():
    rc, daten = _json(["planer", "--alleinerziehend", "--json"])
    assert rc == 0, daten
    assert daten["verstoesse"] == []
    assert daten["kontingent"] == {"basis": 14, "plus": 28, "bonus": 4}
    assert daten["monate"] == []


def test_ohne_plan_im_tty_exit0_mit_beispiel():
    rc, out = run_cli_pty(["planer"])
    assert rc == 0, out
    assert "Kontingent" in out
    assert "Beispiel: elterngeld planer" in out


def test_mit_plan_nur_belegte_monate():
    rc, daten = _json(["planer", "--a", "basis:1-12", "--b", "basis:13-14", "--json"])
    assert rc == 0, daten
    assert daten["verstoesse"] == []
    assert [m["lebensmonat"] for m in daten["monate"]] == list(range(1, 15))
    assert all(m["a"] == "basis" for m in daten["monate"][:12])
    assert all(m["b"] == "kein" for m in daten["monate"][:12])
    assert all(m["b"] == "basis" for m in daten["monate"][12:])
    assert "beispiel" not in daten


def test_teilbelegter_plan_nur_belegte_monate():
    rc, daten = _json(["planer", "--a", "plus:5-8", "--json"])
    assert rc == 0, daten
    assert [m["lebensmonat"] for m in daten["monate"]] == [5, 6, 7, 8]
    assert all(m["a"] == "plus" for m in daten["monate"])


def test_regelverstoß_bleibt_exit2():
    rc, daten = _json(["planer", "--a", "basis:1-13", "--json"])
    assert rc == 2, daten
    assert daten["verstoesse"]
    assert len(daten["monate"]) == 13
