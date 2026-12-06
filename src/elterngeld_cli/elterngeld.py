from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Any

from .datum import add_jahre, add_monate
from .netto import (
    NettoErgebnis,
    _bemessungsgrundlage_aus_monaten,
    _ist_uebergangsbereich,
    _regelmaessiges_arbeitsentgelt,
    _sozialabgaben,
    _uebergangszonenentgelt,
    geringfuegigkeitsgrenze,
    netto_berechnen,
    steuer_und_soli,
)
from .rundung import auf_cent, auf_promille

PLANUNG_ANZAHL_MONATE = 32

KEIN_BEZUG = "KEIN_BEZUG"
BASIS = "BASIS_ELTERNGELD"
PLUS = "ELTERNGELD_PLUS"
BONUS = "PARTNERSCHAFTS_BONUS"

NEIN = "NEIN"
MIT_SOZI = "JA_NICHT_SELBST_MIT_SOZI"
OHNE_SOZI = "JA_NICHT_SELBST_OHNE_SOZI"
MINI = "JA_NICHT_SELBST_MINI"


@dataclass(frozen=True)
class Zeitraum:
    von: int
    bis: int
    brutto: float


@dataclass(frozen=True)
class Geschwisterkind:
    geburtstag: date
    behindert: bool = False


@dataclass(frozen=True)
class Ergebnis:
    basisbetrag: float
    plusbetrag: float
    bemessungsnetto: float
    ersatzrate: float
    monate: list[dict[str, Any]]
    summe: float
    partnerbonus_fehler: bool
    brutto_basis: float
    netto_basis: float
    elterngeld_erw_basis: float
    brutto_plus: float
    netto_plus: float
    elterngeld_et_plus: float
    netto_ergebnis: NettoErgebnis | None = None


def werbekostenpauschale(geburt: date) -> float:
    if geburt >= date(2025, 1, 1):
        return auf_cent(1230 / 12)
    if geburt >= date(2023, 1, 1):
        return auf_cent(1200 / 12)
    return auf_cent(1000 / 12)


def bestimmte_ersatzrate(bezugswert: float) -> float:
    if bezugswert < 1000:
        zuschlag = math.floor((1000 - bezugswert) / 2) * 0.001
        return min(auf_promille(0.67 + zuschlag), 1.0)
    if bezugswert < 1200:
        return 0.67
    if bezugswert < 1240:
        abschlag = math.floor((bezugswert - 1200) / 2) * 0.001
        return auf_promille(0.67 - abschlag)
    return 0.65


def berechne_basiselterngeld(bezugswert: float, bezugswert_bezug: float = 0) -> float:
    gedeckelt = min(bezugswert, 2770)
    unterschied = max(gedeckelt - bezugswert_bezug, 0)
    wert = auf_cent(unterschied) * bestimmte_ersatzrate(bezugswert)
    return auf_cent(min(max(wert, 300.0), 1800.0))


def berechne_elterngeld_plus(bezugswert: float, bezugswert_bezug: float = 0) -> float:
    gedeckelt = min(bezugswert, 2770)
    unterschied = max(gedeckelt - bezugswert_bezug, 0)
    wert = auf_cent(unterschied) * bestimmte_ersatzrate(bezugswert)
    deckel = auf_cent(berechne_basiselterngeld(bezugswert) / 2)
    return auf_cent(min(max(wert, 150.0), deckel))


def geschwisterbonus_basis(basis: float) -> float:
    return auf_cent(max(basis * 0.1, 75.0))


def geschwisterbonus_plus(plus: float) -> float:
    return auf_cent(max(plus * 0.1, 37.5))


def mehrlingszuschlag_basis(kinder: int) -> float:
    return max(kinder - 1, 0) * 300.0


def mehrlingszuschlag_plus(kinder: int) -> float:
    return mehrlingszuschlag_basis(kinder) / 2


def _juenger_als(zeitpunkt: date, geburtstag: date, jahre: int) -> bool:
    return zeitpunkt < add_jahre(geburtstag, jahre)


def besteht_geschwisterbonus(geschwister: list[Geschwisterkind], zeitpunkt: date) -> bool:
    jung3 = sum(1 for kind in geschwister if _juenger_als(zeitpunkt, kind.geburtstag, 3))
    jung6 = sum(1 for kind in geschwister if _juenger_als(zeitpunkt, kind.geburtstag, 6))
    behindert14 = sum(
        1
        for kind in geschwister
        if kind.behindert and _juenger_als(zeitpunkt, kind.geburtstag, 14)
    )
    return jung3 >= 1 or jung6 >= 2 or behindert14 >= 1


def _brutto_leistungsmonate(
    zeitraeume: list[Zeitraum], ist_plus: bool, planung: list[str]
) -> list[float]:
    werte = [0.0] * (PLANUNG_ANZAHL_MONATE + 1)
    for zeitraum in zeitraeume:
        for monat in range(zeitraum.von, zeitraum.bis + 1):
            if not 1 <= monat <= PLANUNG_ANZAHL_MONATE:
                continue
            if zeitraum.brutto <= 0:
                continue
            art = planung[monat - 1] if monat - 1 < len(planung) else KEIN_BEZUG
            if ist_plus:
                if art in (PLUS, BONUS):
                    werte[monat] = zeitraum.brutto
            elif art == BASIS:
                werte[monat] = zeitraum.brutto
    return werte


def _alle_brutto_leistungsmonate(zeitraeume: list[Zeitraum]) -> list[float]:
    werte = [0.0] * (PLANUNG_ANZAHL_MONATE + 1)
    for zeitraum in zeitraeume:
        for monat in range(zeitraum.von, zeitraum.bis + 1):
            if 1 <= monat <= PLANUNG_ANZAHL_MONATE and zeitraum.brutto > 0:
                werte[monat] = zeitraum.brutto
    return werte


def _zaehle_monate(zeitraeume: list[Zeitraum]) -> int:
    return sum(max(z.bis - z.von + 1, 0) for z in zeitraeume)


def _brutto_eg_plus_neu(planung: list[str], zeitraeume: list[Zeitraum]) -> dict[str, float | int | list[float]]:
    brutto_lm = _alle_brutto_leistungsmonate(zeitraeume)
    brutto_plus = _brutto_leistungsmonate(zeitraeume, True, planung)
    brutto_basis = _brutto_leistungsmonate(zeitraeume, False, planung)
    lm_basis = 0
    lm_plus = 0
    summe_basis = 0.0
    summe_plus = 0.0
    for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
        art = planung[monat - 1] if monat - 1 < len(planung) else KEIN_BEZUG
        if brutto_basis[monat] != 0 and art == BASIS:
            lm_basis += 1
            summe_basis += brutto_basis[monat]
        if (brutto_plus[monat] != 0 and art == PLUS) or art == BONUS:
            lm_plus += 1
            summe_plus += brutto_plus[monat]
    return {
        "brutto_lm": brutto_lm,
        "brutto_basis": brutto_basis,
        "brutto_plus": brutto_plus,
        "lm_basis": lm_basis,
        "lm_plus": lm_plus,
        "summe_basis": summe_basis,
        "summe_plus": summe_plus,
        "durch_basis": auf_cent(summe_basis / lm_basis) if lm_basis else 0.0,
        "durch_plus": auf_cent(summe_plus / lm_plus) if lm_plus else 0.0,
    }


def _steuer_social(
    geburt: date,
    brutto: float,
    steuerklasse: str,
    faktor: float,
    kirchensteuer: bool,
    kinderfreibetrag: float,
    erwerb: str,
    krankenversichert: bool,
    rentenversichert: bool,
) -> float:
    status = {
        "mit-sozi": MIT_SOZI,
        "ohne-sozi": OHNE_SOZI,
        "minijob": MINI,
        "nein": NEIN,
    }[erwerb]
    kv = krankenversichert
    rv = rentenversichert
    if status == MIT_SOZI:
        rv = True
    if status == OHNE_SOZI:
        kv = False
        rv = False
    if status == MINI:
        kv = False
        rv = True
    lst, soli, kirchen, _ = steuer_und_soli(
        geburt,
        brutto,
        steuerklasse,
        faktor,
        kirchensteuer,
        kinderfreibetrag,
        erwerb,
    )
    if _ist_uebergangsbereich(brutto, geburt):
        bemessung = _uebergangszonenentgelt(brutto, geburt)
    else:
        bemessung = brutto
    _, _, _, soz = _sozialabgaben(
        bemessung,
        kv,
        rv,
        status == MIT_SOZI,
    )
    return lst + soli + kirchen + soz


def _ist_zuverdienst_minijob(
    zeitraeume: list[Zeitraum], et_vor: str, geburt: date
) -> bool:
    positive = [z for z in zeitraeume if z.brutto > 0]
    monate = _zaehle_monate(positive)
    summe = sum(z.brutto * max(z.bis - z.von + 1, 0) for z in positive)
    return et_vor != "JA_SELBSTSTAENDIG" and (
        monate == 0 or summe / monate <= geringfuegigkeitsgrenze(geburt)
    )


def _eltern_geld_kategorie(
    planung: list[str],
    brutto_basis: list[float],
    brutto_plus: list[float],
    et_vor_geburt: bool,
) -> tuple[list[str], bool]:
    verlauf: list[str] = ["KEIN_ELTERN_GELD"] * PLANUNG_ANZAHL_MONATE
    partnerbonus_fehler = False
    for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
        art = planung[monat - 1] if monat - 1 < len(planung) else KEIN_BEZUG
        if not et_vor_geburt:
            if art == BASIS:
                verlauf[monat - 1] = "BASIS_ELTERN_GELD"
            if art in (PLUS, BONUS) and (brutto_plus[monat] or 0) == 0:
                verlauf[monat - 1] = "ELTERN_GELD_PLUS_OHNE_ERWERBS_TAETIGKEIT"
            if art == BONUS and (brutto_plus[monat] or 0) == 0:
                partnerbonus_fehler = True
                break
        else:
            if art == KEIN_BEZUG:
                verlauf[monat - 1] = "KEIN_ELTERN_GELD"
            if art == BASIS and (brutto_basis[monat] or 0) == 0:
                verlauf[monat - 1] = "BASIS_ELTERN_GELD"
            if art == BASIS and (brutto_basis[monat] or 0) > 0:
                verlauf[monat - 1] = "BASIS_ELTERN_GELD_MIT_ERWERBS_TAETIGKEIT"
            if art == PLUS and (brutto_plus[monat] or 0) == 0:
                verlauf[monat - 1] = "ELTERN_GELD_PLUS_OHNE_ERWERBS_TAETIGKEIT"
            if art == BONUS and (brutto_plus[monat] or 0) == 0:
                partnerbonus_fehler = True
                break
            if art == PLUS and (brutto_plus[monat] or 0) > 0:
                verlauf[monat - 1] = "ELTERN_GELD_PLUS_MIT_ERWERBS_TAETIGKEIT"
            if art == BONUS and (brutto_plus[monat] or 0) > 0:
                verlauf[monat - 1] = "ELTERN_GELD_PLUS_MIT_ERWERBS_TAETIGKEIT"
    return verlauf, partnerbonus_fehler


def berechne(
    *,
    geburt: date,
    brutto: float = 0.0,
    netto_vor_geburt: float | None = None,
    steuerklasse: str = "I",
    faktor: float = 1.0,
    kirchensteuer: bool = False,
    kinderfreibetrag: float = 0.0,
    erwerb: str = "mit-sozi",
    krankenversichert: bool = True,
    rentenversichert: bool = True,
    planung: list[str] | None = None,
    teilzeit: list[Zeitraum] | None = None,
    kinder: int = 1,
    geschwister: list[Geschwisterkind] | None = None,
    mutterschaft_wochen: int = 0,
) -> Ergebnis:
    planung = list(planung or ([BASIS] * 12 + [KEIN_BEZUG] * 20))
    if len(planung) < PLANUNG_ANZAHL_MONATE:
        planung += [KEIN_BEZUG] * (PLANUNG_ANZAHL_MONATE - len(planung))
    teilzeit = list(teilzeit or [])
    geschwister = list(geschwister or [])
    status = {
        "mit-sozi": MIT_SOZI,
        "ohne-sozi": OHNE_SOZI,
        "minijob": MINI,
        "nein": NEIN,
    }[erwerb]

    netto_ergebnis: NettoErgebnis | None = None
    if netto_vor_geburt is None:
        if status != NEIN:
            netto_ergebnis = netto_berechnen(
                geburt,
                brutto,
                steuerklasse,
                faktor,
                kirchensteuer,
                kinderfreibetrag,
                erwerb,
                krankenversichert,
                rentenversichert,
            )
            netto_vor_geburt = netto_ergebnis.netto
        else:
            netto_vor_geburt = 0.0

    if netto_vor_geburt is None:
        netto_vor_geburt = 0.0

    if not teilzeit:
        erwerbszeitraeume: list[Zeitraum] = []
    else:
        erwerbszeitraeume = teilzeit

    ek_vor = netto_vor_geburt if status != NEIN else 0.0
    if status in (MIT_SOZI, OHNE_SOZI, MINI):
        ek_vor = max(ek_vor - werbekostenpauschale(geburt), 0.0)
    z_basis = berechne_basiselterngeld(ek_vor)
    z_rate = auf_promille(bestimmte_ersatzrate(ek_vor))

    if status == NEIN:
        basisbetrag = 300.0
        plusbetrag = 150.0
        brutto_basis = netto_basis = eg_erw_basis = 0.0
        brutto_plus = netto_plus = eg_et_plus = 0.0
        verlauf, partnerbonus_fehler = _eltern_geld_kategorie(
            planung, [0.0] * (PLANUNG_ANZAHL_MONATE + 1), [0.0] * (PLANUNG_ANZAHL_MONATE + 1), False
        )
    else:
        basisbetrag = z_basis
        plusbetrag = auf_cent(basisbetrag / 2)
        brutto_basis = netto_basis = eg_erw_basis = 0.0
        brutto_plus = netto_plus = eg_et_plus = 0.0
        if erwerbszeitraeume:
            wkp = werbekostenpauschale(geburt)
            anzahl_monate = _zaehle_monate(erwerbszeitraeume)
            if anzahl_monate != 0:
                fin = _brutto_eg_plus_neu(planung, erwerbszeitraeume)
                lm_basis = int(fin["lm_basis"])
                lm_plus = int(fin["lm_plus"])
                brutto_lm_basis = list(fin["brutto_basis"])  # type: ignore[arg-type]
                brutto_lm_plus = list(fin["brutto_plus"])  # type: ignore[arg-type]
                brutto_basis = float(fin["durch_basis"])
                brutto_plus = float(fin["durch_plus"])
                steuer_basis = 0.0
                steuer_plus = 0.0
                if status == MINI:
                    netto_basis = brutto_basis
                    netto_plus = brutto_plus
                else:
                    zuverdienst_minijob = _ist_zuverdienst_minijob(
                        erwerbszeitraeume, status, geburt
                    )
                    if brutto_basis > 0 and not zuverdienst_minijob:
                        steuer_basis = _steuer_social(
                            geburt,
                            brutto_basis,
                            steuerklasse,
                            faktor,
                            kirchensteuer,
                            kinderfreibetrag,
                            erwerb,
                            krankenversichert,
                            rentenversichert,
                        )
                    if brutto_plus > 0 and not zuverdienst_minijob:
                        steuer_plus = _steuer_social(
                            geburt,
                            brutto_plus,
                            steuerklasse,
                            faktor,
                            kirchensteuer,
                            kinderfreibetrag,
                            erwerb,
                            krankenversichert,
                            rentenversichert,
                        )
                ek_basis = max(netto_vor_geburt, 0.0)
                if brutto_basis > 0:
                    if status in (MIT_SOZI, OHNE_SOZI, MINI):
                        ek_basis = max(auf_cent(ek_basis - wkp), 0.0)
                        summe = 0.0
                        for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
                            if brutto_lm_basis[monat] != 0 and planung[monat - 1] == BASIS:
                                summe += auf_cent(max(brutto_lm_basis[monat] - wkp, 0.0))
                        if lm_basis > 0:
                            brutto_basis = auf_cent(summe / lm_basis)
                    netto_basis = max(brutto_basis - steuer_basis, 0.0)
                    eg_erw_basis = berechne_basiselterngeld(ek_basis, netto_basis)
                if brutto_plus > 0:
                    ek_plus = max(netto_vor_geburt, 0.0)
                    if status in (MIT_SOZI, OHNE_SOZI, MINI):
                        ek_plus = max(ek_plus - wkp, 0.0)
                        summe = 0.0
                        for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
                            if brutto_lm_plus[monat] != 0 and planung[monat - 1] in (PLUS, BONUS):
                                summe += auf_cent(max(brutto_lm_plus[monat] - wkp, 0.0))
                        if lm_plus > 0:
                            brutto_plus = auf_cent(summe / lm_plus)
                    netto_plus = max(brutto_plus - steuer_plus, 0.0)
                    eg_erw_plus = berechne_elterngeld_plus(ek_plus, netto_plus)
                    eg_keine_et_plus = z_basis / 2
                    eg_et_plus = min(eg_keine_et_plus, eg_erw_plus)
        verlauf, partnerbonus_fehler = _eltern_geld_kategorie(
            planung,
            _brutto_leistungsmonate(erwerbszeitraeume, False, planung),
            _brutto_leistungsmonate(erwerbszeitraeume, True, planung),
            True,
        )

    if partnerbonus_fehler:
        brutto_basis = netto_basis = eg_erw_basis = 0.0
        brutto_plus = netto_plus = eg_et_plus = 0.0

    basis_monat = basisbetrag
    plus_monat = plusbetrag
    basis_erw = auf_cent(eg_erw_basis)
    plus_erw = auf_cent(eg_et_plus)
    monate: list[dict[str, Any]] = []
    for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
        art = planung[monat - 1] if monat - 1 < len(planung) else KEIN_BEZUG
        elterngeld = 0.0
        geschwister_bonus = 0.0
        mehrlings_zuschlag = 0.0
        mutterschaft = mutterschaft_wochen > 0 and monat <= mutterschaft_wochen / 4
        if not mutterschaft and not partnerbonus_fehler:
            kategorie = verlauf[monat - 1]
            geschwister_anspruch = bool(geschwister) and besteht_geschwisterbonus(
                geschwister, add_monate(geburt, monat - 1)
            )
            if kategorie == "BASIS_ELTERN_GELD":
                geschwister_bonus = geschwisterbonus_basis(basis_monat) if geschwister_anspruch else 0.0
                mehrlings_zuschlag = mehrlingszuschlag_basis(kinder)
                elterngeld = basis_monat + geschwister_bonus + mehrlings_zuschlag
            elif kategorie == "BASIS_ELTERN_GELD_MIT_ERWERBS_TAETIGKEIT":
                geschwister_bonus = geschwisterbonus_basis(basis_erw) if geschwister_anspruch else 0.0
                mehrlings_zuschlag = mehrlingszuschlag_basis(kinder)
                elterngeld = basis_erw + geschwister_bonus + mehrlings_zuschlag
            elif kategorie == "ELTERN_GELD_PLUS_OHNE_ERWERBS_TAETIGKEIT":
                geschwister_bonus = geschwisterbonus_plus(plus_monat) if geschwister_anspruch else 0.0
                mehrlings_zuschlag = mehrlingszuschlag_plus(kinder)
                elterngeld = plus_monat + geschwister_bonus + mehrlings_zuschlag
            elif kategorie == "ELTERN_GELD_PLUS_MIT_ERWERBS_TAETIGKEIT":
                geschwister_bonus = geschwisterbonus_plus(plus_erw) if geschwister_anspruch else 0.0
                mehrlings_zuschlag = mehrlingszuschlag_plus(kinder)
                elterngeld = plus_erw + geschwister_bonus + mehrlings_zuschlag
        monate.append(
            {
                "lebensmonat": monat,
                "art": {
                    BASIS: "basis",
                    PLUS: "plus",
                    BONUS: "bonus",
                    KEIN_BEZUG: "kein",
                }[art],
                "betrag": auf_cent(elterngeld),
                "geschwisterbonus": auf_cent(geschwister_bonus),
                "mehrlingszuschlag": auf_cent(mehrlings_zuschlag),
                "mutterschaftsleistung": mutterschaft,
            }
        )

    belegte = [m for m in monate if m["art"] != "kein"]
    summe = auf_cent(sum(m["betrag"] for m in belegte))
    return Ergebnis(
        basisbetrag=auf_cent(basisbetrag),
        plusbetrag=auf_cent(plusbetrag),
        bemessungsnetto=auf_cent(netto_vor_geburt),
        ersatzrate=z_rate if status != NEIN else 0.0,
        monate=belegte,
        summe=summe,
        partnerbonus_fehler=partnerbonus_fehler,
        brutto_basis=auf_cent(brutto_basis),
        netto_basis=auf_cent(netto_basis),
        elterngeld_erw_basis=auf_cent(eg_erw_basis),
        brutto_plus=auf_cent(brutto_plus),
        netto_plus=auf_cent(netto_plus),
        elterngeld_et_plus=auf_cent(eg_et_plus),
        netto_ergebnis=netto_ergebnis,
    )
