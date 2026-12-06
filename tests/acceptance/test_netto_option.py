"""`berechne --netto <Ausgabe von netto>` muss dieselben Monate liefern wie
`berechne BRUTTO`.

Geprüft werden die Golden-Fälle mit Erwerb `mit-sozi`, ohne Teilzeit,
Geschwister, abweichende Kinderzahl oder Mutterschaftsleistung und ohne
Partnerschaftsbonus-Fehler.
"""

from __future__ import annotations

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from helpers_golden import aufruf, basis_argv, berechne_argv  # noqa: E402

FAELLE = json.loads(
    (pathlib.Path(__file__).parents[1] / "fixtures" / "golden" / "ergebnis.json").read_text()
)


def _geeignet(fall: dict) -> bool:
    c = fall["eingabe"]
    return (
        c.get("et_vor") == "JA_NICHT_SELBST_MIT_SOZI"
        and not c.get("nach")
        and not c.get("geschwister")
        and c.get("kinder", 1) == 1
        and c.get("mutterschaft", "MUTTERSCHAFTS_LEISTUNG_NEIN")
        == "MUTTERSCHAFTS_LEISTUNG_NEIN"
        and not fall.get("partnerbonus_fehler")
    )


AUSWAHL = [(index, fall) for index, fall in enumerate(FAELLE) if _geeignet(fall)]


def test_auswahl_ist_nicht_leer():
    assert AUSWAHL, "keine passenden Golden-Fälle gefunden"


@pytest.mark.parametrize(
    ("index", "fall"), AUSWAHL, ids=[f"e{index:03d}" for index, _ in AUSWAHL]
)
def test_netto_option_gleich_brutto(index, fall, capsys):
    c = fall["eingabe"]

    rc, out = aufruf(["netto"] + basis_argv(c) + ["--json"], capsys)
    assert rc == 0, out
    bemessungsnetto = json.loads(out)["netto"]

    rc, out_brutto = aufruf(berechne_argv(c), capsys)
    assert rc == 0, out_brutto

    argv = berechne_argv(c)
    assert argv[0] == "berechne"
    assert not argv[1].startswith("-"), argv
    netto_argv = ["berechne", "--netto", str(bemessungsnetto), *argv[2:]]
    rc, out_netto = aufruf(netto_argv, capsys)
    assert rc == 0, out_netto

    mit_brutto = json.loads(out_brutto)
    mit_netto = json.loads(out_netto)
    assert mit_netto["basisbetrag"] == pytest.approx(
        mit_brutto["basisbetrag"], abs=0.005
    )
    assert len(mit_netto["monate"]) == len(mit_brutto["monate"])
    for soll, ist in zip(mit_brutto["monate"], mit_netto["monate"]):
        assert ist["lebensmonat"] == soll["lebensmonat"]
        assert ist["art"] == soll["art"]
        assert ist["betrag"] == pytest.approx(soll["betrag"], abs=0.005)
        assert ist["geschwisterbonus"] == pytest.approx(
            soll["geschwisterbonus"], abs=0.005
        )
        assert ist["mehrlingszuschlag"] == pytest.approx(
            soll["mehrlingszuschlag"], abs=0.005
        )
