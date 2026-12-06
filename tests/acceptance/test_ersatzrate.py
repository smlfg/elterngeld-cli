"""Ersatzrate wird auf Promille (drei Nachkommastellen) gerundet, exakt wie
§ 2 Abs. 2 BEEG und der offizielle Code (0,1 Prozentpunkte je 2 €)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli_subprocess import run_cli  # noqa: E402

GEBURT = ["--geburt", "2026-03-10"]


def _berechne(netto: float) -> dict:
    res = run_cli(["berechne", "--netto", f"{netto:.2f}", *GEBURT, "--json"])
    assert res.returncode == 0, res.stdout + res.stderr
    return json.loads(res.stdout)


def test_hundert_prozent_grenze_exakt():
    daten = _berechne(442.50)
    assert daten["ersatzrate"] == 1.0
    assert daten["basisbetrag"] == 340.00


def test_ein_cent_ueber_hundert_prozent_grenze():
    daten = _berechne(442.51)
    assert daten["ersatzrate"] == 0.999
    assert daten["basisbetrag"] == 339.67


def test_promille_rate_0655():
    # Bezugswert 1230 € -> 0,655; Beleg: offizieller Code, Einkommensersatzleistung.ts
    daten = _berechne(1332.50)
    assert daten["ersatzrate"] == 0.655
    assert daten["basisbetrag"] == 805.65


def test_sechzig_prozent_bereich():
    daten = _berechne(1322.50)
    assert daten["ersatzrate"] == 0.66
    assert daten["basisbetrag"] == 805.20


def test_plateau_67_und_mindestbetrag():
    daten = _berechne(1200.00)
    assert daten["ersatzrate"] == 0.67
    assert daten["basisbetrag"] == 735.33
