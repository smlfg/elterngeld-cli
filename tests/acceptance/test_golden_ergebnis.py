"""Golden-Test: Elterngeld je Lebensmonat gegen den offiziellen Elterngeldrechner (EUPL-1.2).
Erwartete Werte aus `calculateElternGeld` (tests/fixtures/golden/ergebnis.json). Partnerschaftsbonus-Fehler des
offiziellen Codes (hasPartnerBonusError) -> hier Exit 2 mit Hinweis auf den Partnerschaftsbonus."""
import json, pathlib, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from helpers_golden import aufruf, berechne_argv, ART

FAELLE = json.loads((pathlib.Path(__file__).parents[1] / "fixtures" / "golden" / "ergebnis.json").read_text())


@pytest.mark.parametrize("fall", FAELLE, ids=[f"e{i:03d}" for i in range(len(FAELLE))])
def test_ergebnis_wie_offizieller_rechner(fall, capsys):
    rc, out = aufruf(berechne_argv(fall["eingabe"]), capsys)
    if fall["partnerbonus_fehler"]:
        assert rc == 2, out
        return
    assert rc == 0, out
    data = json.loads(out)
    assert data["basisbetrag"] == pytest.approx(fall["basisbetrag"], abs=0.005)
    assert data["plusbetrag"] == pytest.approx(fall["plusbetrag"], abs=0.005)
    ist = {m["lebensmonat"]: m for m in data["monate"]}
    assert len(ist) == len(fall["monate"]), "Anzahl der Bezugsmonate"
    for soll in fall["monate"]:
        m = ist[soll["lebensmonat"]]
        assert m["art"] == ART[soll["art"]]
        assert m["betrag"] == pytest.approx(soll["betrag"], abs=0.005), (soll, m)
        assert m["geschwisterbonus"] == pytest.approx(soll["geschwisterbonus"], abs=0.005)
        assert m["mehrlingszuschlag"] == pytest.approx(soll["mehrlingszuschlag"], abs=0.005)
