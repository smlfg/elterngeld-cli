"""Ungültige Werte für Flags mit fester Wertemenge oder festem Format.

Jeder Fall muss Exit 2 liefern, die erlaubten Werte beziehungsweise das Format
nennen und darf nie mit Exit 0 ein Ergebnis ausgeben. Tracebacks sind verboten.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli_subprocess import run_cli  # noqa: E402

GEBURT = ["--geburt", "2026-03-10"]


def _gesamt(res) -> str:
    return (res.stdout or "") + (res.stderr or "")


def _exit2(res, *stichworte: str) -> None:
    gesamt = _gesamt(res)
    assert res.returncode == 2, gesamt
    assert "Traceback" not in gesamt, gesamt
    if stichworte:
        assert any(wort.lower() in gesamt.lower() for wort in stichworte), gesamt


FAELLE = [
    pytest.param(
        ["netto", "3000", *GEBURT, "--steuerklasse", "VII"],
        ("steuerklasse", "VI"),
        id="steuerklasse-vii",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--erwerb", "selbstaendig"],
        ("familienportal", "selbst"),
        id="erwerb-selbstaendig",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--erwerb", "misch"],
        ("familienportal", "misch"),
        id="erwerb-misch",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--erwerb", "angestellt"],
        ("erwerb", "erlaubt"),
        id="erwerb-unbekannt",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--steuerklasse", "IV", "--faktor", "1.5"],
        ("faktor",),
        id="faktor-zu-gross",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--steuerklasse", "I", "--faktor", "0.9"],
        ("faktor", "IV"),
        id="faktor-ohne-iv",
    ),
    pytest.param(
        ["netto", "3000", "--geburt", "2026-13-01"],
        ("geburt", "datum"),
        id="geburt-ungueltiges-datum",
    ),
    pytest.param(
        ["netto", "3000", "--geburt", "2025-03-31"],
        ("2025", "geburt"),
        id="geburt-vor-geltungsbereich",
    ),
    pytest.param(
        ["netto", "3000", "--geburt", "2027-11-01"],
        ("2027", "geburt"),
        id="geburt-nach-geltungsbereich",
    ),
    pytest.param(
        ["netto", "3000", *GEBURT, "--kinderfreibetrag", "viel"],
        ("freibetrag",),
        id="kinderfreibetrag-keine-zahl",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--kinder", "zwei"],
        ("kinder",),
        id="kinder-keine-ganzzahl",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--kinder", "2.5"],
        ("kinder",),
        id="kinder-nicht-ganzzahlig",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--mutterschaft", "10"],
        ("mutterschaft",),
        id="mutterschaft-unbekannt",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--plan", "basis:0-12"],
        ("plan",),
        id="plan-monat-null",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--plan", "foo:1-2"],
        ("plan",),
        id="plan-unbekannte-art",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--plan", "basis:12-1"],
        ("plan",),
        id="plan-bereich-verdreht",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--plan", "basis:1-12,plus:10-13"],
        ("plan",),
        id="plan-ueberschneidung",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--plan", "basis:1-40"],
        ("plan",),
        id="plan-monat-zu-gross",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--teilzeit", "5-6:abc"],
        ("teilzeit",),
        id="teilzeit-keine-zahl",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--teilzeit", "6-5:1000"],
        ("teilzeit",),
        id="teilzeit-bereich-verdreht",
    ),
    pytest.param(
        ["berechne", "3000", *GEBURT, "--geschwister", "2020-13-01"],
        ("geschwister",),
        id="geschwister-ungueltiges-datum",
    ),
    pytest.param(
        ["anspruch", "--zve", "abc"],
        ("zve",),
        id="zve-keine-zahl",
    ),
    pytest.param(
        ["netto", "--netto", "abc", *GEBURT],
        ("netto",),
        id="netto-option-keine-zahl",
    ),
    pytest.param(
        ["berechne", "3000", "--netto", "2000", *GEBURT],
        ("netto", "brutto"),
        id="brutto-und-netto-zugleich",
    ),
    pytest.param(
        ["netto", "abc", *GEBURT],
        ("brutto", "zahl"),
        id="brutto-keine-zahl",
    ),
]


@pytest.mark.parametrize(("argv", "stichworte"), FAELLE)
def test_ungueltiger_wert_exit2(argv, stichworte):
    res = run_cli(argv)
    _exit2(res, *stichworte)
