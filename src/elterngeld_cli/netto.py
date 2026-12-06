from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Any

from . import pap
from .rundung import abrunden_auf_cent, auf_cent

ERWERBSARTEN = {
    "mit-sozi": "JA_NICHT_SELBST_MIT_SOZI",
    "ohne-sozi": "JA_NICHT_SELBST_OHNE_SOZI",
    "minijob": "JA_NICHT_SELBST_MINI",
    "nein": "NEIN",
}


@dataclass(frozen=True)
class NettoErgebnis:
    netto: float
    brutto: float
    lohnsteuer: float
    solidaritaetszuschlag: float
    kirchensteuer: float
    sozialabgaben: float
    lohnsteuerjahr: int
    krankenversicherung: float
    rentenversicherung: float
    arbeitslosenversicherung: float
    krankenversicherungspflichtig: bool
    rentenversicherungspflichtig: bool
    arbeitslosenversicherungspflichtig: bool
    bemessungsgrundlage_sozialabgaben: float

    def als_json(self) -> dict[str, Any]:
        return {
            "netto": self.netto,
            "brutto": self.brutto,
            "abzuege": {
                "lohnsteuer": self.lohnsteuer,
                "solidaritaetszuschlag": self.solidaritaetszuschlag,
                "kirchensteuer": self.kirchensteuer,
                "sozialabgaben": self.sozialabgaben,
                "krankenversicherung": self.krankenversicherung,
                "rentenversicherung": self.rentenversicherung,
                "arbeitslosenversicherung": self.arbeitslosenversicherung,
            },
            "lohnsteuerjahr": self.lohnsteuerjahr,
        }


def geringfuegigkeitsgrenze(datum: date) -> int:
    for ab, wert in (
        (date(2027, 1, 1), 633),
        (date(2026, 1, 1), 603),
        (date(2025, 1, 1), 556),
        (date(2024, 1, 1), 538),
        (date(2022, 10, 1), 520),
        (date(2013, 1, 1), 450),
        (date(2003, 4, 1), 400),
    ):
        if datum >= ab:
            return wert
    return 400


def obergrenze_uebergangsbereich(datum: date) -> int:
    for ab, wert in (
        (date(2023, 1, 1), 2000),
        (date(2022, 10, 1), 1600),
        (date(2019, 7, 1), 1300),
        (date(2003, 6, 30), 800),
    ):
        if datum >= ab:
            return wert
    return 800


def f_faktor(datum: date) -> float:
    return 0.6667 if datum >= date(2022, 10, 1) else 0.7143


def zusatzbeitrag(datum: date) -> float:
    jahr = datum.year - 1
    for ab, wert in (
        (2027, 0.029),
        (2026, 0.029),
        (2025, 0.025),
        (2024, 0.017),
        (2023, 0.016),
        (2021, 0.013),
    ):
        if jahr >= ab:
            return wert
    return 0.013


def lohnsteuerjahr(geburt: date) -> int:
    return min(geburt.year - 1, 2026)


def _pap_klasse(jahr: int):
    return {2024: pap.PAP_2024, 2025: pap.PAP_2025, 2026: pap.PAP_2026}[jahr]


def _steuer_eingang(
    geburt: date,
    brutto: float,
    steuerklasse: str,
    faktor: float,
    kirchensteuer: bool,
    kinderfreibetrag: float,
    erwerb: str,
    zkf: float,
) -> pap._Eingang:
    jahr = lohnsteuerjahr(geburt)
    eingang = pap._Eingang()
    eingang.AF = 1 if steuerklasse == "IVMitFaktor" else 0
    eingang.F = faktor if steuerklasse == "IVMitFaktor" else 0
    eingang.ALV = 0 if erwerb == "mit-sozi" else 1
    if erwerb == "ohne-sozi":
        eingang.KRV = 1 if jahr >= 2025 else 2
    else:
        eingang.KRV = 0
    eingang.KVZ = auf_cent(zusatzbeitrag(geburt) * 100)
    eingang.LZZ = 2
    eingang.LZZFREIB = 0
    eingang.LZZHINZU = 0
    eingang.PKPV = 0
    eingang.PKPVAGZ = 0
    eingang.PKV = 0
    eingang.PVA = 0
    eingang.PVS = 0
    eingang.PVZ = 0
    eingang.R = 1 if kirchensteuer else 0
    eingang.RE4 = brutto * 100
    eingang.STKL = {
        "I": 1,
        "II": 2,
        "III": 3,
        "IV": 4,
        "IVMitFaktor": 4,
        "V": 5,
        "VI": 6,
    }[steuerklasse]
    eingang.VBEZ = 0
    eingang.ZKF = zkf
    return eingang


def steuer_und_soli(
    geburt: date,
    brutto: float,
    steuerklasse: str,
    faktor: float,
    kirchensteuer: bool,
    kinderfreibetrag: float,
    erwerb: str,
) -> tuple[float, float, float, int]:
    jahr = lohnsteuerjahr(geburt)
    klasse = _pap_klasse(jahr)
    mit_zkf = klasse(
        _steuer_eingang(
            geburt,
            brutto,
            steuerklasse,
            faktor,
            kirchensteuer,
            kinderfreibetrag,
            erwerb,
            kinderfreibetrag,
        )
    ).ausfuehren()
    ohne_zkf = klasse(
        _steuer_eingang(
            geburt,
            brutto,
            steuerklasse,
            faktor,
            kirchensteuer,
            kinderfreibetrag,
            erwerb,
            0,
        )
    ).ausfuehren()
    lst = ohne_zkf.LSTLZZ / 100
    soli = mit_zkf.SOLZLZZ / 100
    bk = mit_zkf.BK / 100
    kirchen = abrunden_auf_cent(bk * 0.08)
    return lst, soli, kirchen, jahr


def _regelmaessiges_arbeitsentgelt(entgelte: list[float]) -> float:
    mit_entgelt = [wert for wert in entgelte if wert > 0]
    if not mit_entgelt:
        return 0.0
    return sum(mit_entgelt) / len(mit_entgelt)


def _uebergangszonenentgelt(arbeitsentgelt: float, datum: date) -> float:
    f = f_faktor(datum)
    g = geringfuegigkeitsgrenze(datum)
    og = obergrenze_uebergangsbereich(datum)
    if arbeitsentgelt > og:
        return arbeitsentgelt
    wert = auf_cent(f * g + (og / (og - g) - (g / (og - g)) * f) * (arbeitsentgelt - g))
    return max(wert, 0.0)


def _ist_uebergangsbereich(arbeitsentgelt: float, datum: date) -> bool:
    return geringfuegigkeitsgrenze(datum) < arbeitsentgelt <= obergrenze_uebergangsbereich(datum)


def _bemessungsgrundlage_aus_monaten(entgelte: list[float], datum: date) -> float:
    g = geringfuegigkeitsgrenze(datum)
    ist_midi = _ist_uebergangsbereich(_regelmaessiges_arbeitsentgelt(entgelte), datum)
    summe = 0.0
    for entgelt in entgelte:
        if ist_midi and entgelt <= g:
            summe += auf_cent(f_faktor(datum) * entgelt)
        elif _ist_uebergangsbereich(entgelt, datum):
            summe += _uebergangszonenentgelt(entgelt, datum)
        else:
            summe += entgelt
    return summe / len(entgelte)


def _sozialabgaben(
    bemessungsgrundlage: float,
    krankenversicherungspflichtig: bool,
    rentenversicherungspflichtig: bool,
    arbeitslosenversicherungspflichtig: bool,
) -> tuple[float, float, float, float]:
    kv = max(bemessungsgrundlage * 0.09, 0.0) if krankenversicherungspflichtig else 0.0
    rv = max(bemessungsgrundlage * 0.10, 0.0) if rentenversicherungspflichtig else 0.0
    av = max(bemessungsgrundlage * 0.02, 0.0) if arbeitslosenversicherungspflichtig else 0.0
    return kv, rv, av, auf_cent(kv + rv + av)


def netto_berechnen(
    geburt: date,
    brutto: float,
    steuerklasse: str = "I",
    faktor: float = 1.0,
    kirchensteuer: bool = False,
    kinderfreibetrag: float = 0.0,
    erwerb: str = "mit-sozi",
    krankenversichert: bool = True,
    rentenversichert: bool = True,
) -> NettoErgebnis:
    brutto = max(float(brutto), 0.0)
    status = ERWERBSARTEN[erwerb]
    zeitpunkt = geburt
    arbeitsentgelte = [brutto]

    rv = rentenversichert
    kv = krankenversichert
    if status == "JA_NICHT_SELBST_OHNE_SOZI":
        rv = False
        kv = False
    if status == "JA_NICHT_SELBST_MIT_SOZI":
        rv = True
    ist_beschaeftigung = status != "JA_SELBSTSTAENDIG"
    ist_minijob = status == "JA_NICHT_SELBST_MINI" or (
        ist_beschaeftigung
        and _regelmaessiges_arbeitsentgelt(arbeitsentgelte) <= geringfuegigkeitsgrenze(zeitpunkt)
    )

    alv = status == "JA_NICHT_SELBST_MIT_SOZI"

    if ist_minijob:
        return NettoErgebnis(
            netto=auf_cent(brutto),
            brutto=auf_cent(brutto),
            lohnsteuer=0.0,
            solidaritaetszuschlag=0.0,
            kirchensteuer=0.0,
            sozialabgaben=0.0,
            lohnsteuerjahr=lohnsteuerjahr(geburt),
            krankenversicherung=0.0,
            rentenversicherung=0.0,
            arbeitslosenversicherung=0.0,
            krankenversicherungspflichtig=False,
            rentenversicherungspflichtig=False,
            arbeitslosenversicherungspflichtig=False,
            bemessungsgrundlage_sozialabgaben=0.0,
        )

    lst, soli, kirchen, jahr = steuer_und_soli(
        geburt,
        brutto,
        steuerklasse,
        faktor,
        kirchensteuer,
        kinderfreibetrag,
        erwerb,
    )
    bemessungsgrundlage = (
        _bemessungsgrundlage_aus_monaten(arbeitsentgelte, zeitpunkt)
        if ist_beschaeftigung
        else brutto
    )
    kv_betrag, rv_betrag, av_betrag, soz = _sozialabgaben(
        bemessungsgrundlage, kv, rv, alv
    )
    netto = auf_cent(brutto - (lst + soli + kirchen + soz))
    return NettoErgebnis(
        netto=netto,
        brutto=auf_cent(brutto),
        lohnsteuer=auf_cent(lst),
        solidaritaetszuschlag=auf_cent(soli),
        kirchensteuer=auf_cent(kirchen),
        sozialabgaben=soz,
        lohnsteuerjahr=jahr,
        krankenversicherung=auf_cent(kv_betrag),
        rentenversicherung=auf_cent(rv_betrag),
        arbeitslosenversicherung=auf_cent(av_betrag),
        krankenversicherungspflichtig=kv,
        rentenversicherungspflichtig=rv,
        arbeitslosenversicherungspflichtig=alv,
        bemessungsgrundlage_sozialabgaben=auf_cent(bemessungsgrundlage),
    )
