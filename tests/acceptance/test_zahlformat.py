"""Zahlformat bei Brutto, Netto und --zve: Komma ist als Dezimaltrenner
erlaubt (deutsche Schreibweise), Tausender-Trennzeichen dagegen nicht."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli_subprocess import run_cli  # noqa: E402

GEBURT = ["--geburt", "2026-03-10"]


def test_komma_als_dezimaltrenner_exit0():
    res = run_cli(["berechne", "3000,50", *GEBURT, "--json"])
    assert res.returncode == 0, res.stdout + res.stderr
    daten = json.loads(res.stdout)
    assert daten["basisbetrag"] > 0


def test_komma_gleich_punkt():
    mit_komma = json.loads(
        run_cli(["berechne", "3000,50", *GEBURT, "--json"]).stdout
    )
    mit_punkt = json.loads(
        run_cli(["berechne", "3000.50", *GEBURT, "--json"]).stdout
    )
    assert mit_komma["basisbetrag"] == mit_punkt["basisbetrag"]
    assert mit_komma["bemessungsnetto"] == mit_punkt["bemessungsnetto"]


def test_tausenderpunkt_mit_komma_exit2():
    res = run_cli(["berechne", "3.000,50", *GEBURT, "--json"])
    assert res.returncode == 2, res.stdout + res.stderr
    assert "Brutto" in res.stdout + res.stderr


def test_komma_auch_bei_netto_und_zve():
    res = run_cli(["netto", "--netto", "442,51", *GEBURT, "--json"])
    assert res.returncode == 0, res.stdout + res.stderr
    assert json.loads(res.stdout)["netto"] == 442.51

    res = run_cli(["anspruch", "--zve", "175000,00", "--json"])
    assert res.returncode == 0, res.stdout + res.stderr
    assert json.loads(res.stdout)["anspruch"] is True
