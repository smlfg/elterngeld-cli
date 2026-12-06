"""Golden-Test: Brutto -> Bemessungsnetto gegen den offiziellen Elterngeldrechner (BMFSFJ/DigitalService, EUPL-1.2).
Erwartete Werte stammen aus `nettoEinkommenZwischenErgebnis` des offiziellen Codes (tests/fixtures/golden/netto.json)."""
import json, pathlib, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from helpers_golden import aufruf, basis_argv

FAELLE = json.loads((pathlib.Path(__file__).parents[1] / "fixtures" / "golden" / "netto.json").read_text())


@pytest.mark.parametrize("fall", FAELLE, ids=[f"n{i:03d}" for i in range(len(FAELLE))])
def test_netto_wie_offizieller_rechner(fall, capsys):
    c = fall["eingabe"]
    rc, out = aufruf(["netto"] + basis_argv(dict(c, brutto=c["brutto"] or 0)) + ["--json"], capsys)
    assert rc == 0, out
    data = json.loads(out)
    assert data["netto"] == pytest.approx(fall["netto"], abs=0.005), (c, data)
