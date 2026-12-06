from __future__ import annotations

from typing import Any

from .elterngeld import BASIS, BONUS, KEIN_BEZUG, PLANUNG_ANZAHL_MONATE, PLUS


def _monate(plan: list[str]) -> set[int]:
    return {i + 1 for i, art in enumerate(plan) if art != KEIN_BEZUG}


def _monate_art(plan: list[str], art: str) -> set[int]:
    return {i + 1 for i, wert in enumerate(plan) if wert == art}


def _fortlaufend(monate: set[int]) -> bool:
    if not monate:
        return True
    return sorted(monate) == list(range(min(monate), max(monate) + 1))


def plane(
    a: list[str] | None = None,
    b: list[str] | None = None,
    alleinerziehend: bool = False,
) -> dict[str, Any]:
    elternteile = 2 if b is not None else 1
    plan_a = list(a or [KEIN_BEZUG] * PLANUNG_ANZAHL_MONATE)
    plan_b = list(b or [KEIN_BEZUG] * PLANUNG_ANZAHL_MONATE)
    plaene = [plan_a] if elternteile == 1 else [plan_a, plan_b]

    partner_monate = 2 if elternteile == 2 or alleinerziehend else 0
    basis_kontingent = 12 + partner_monate
    plus_kontingent = basis_kontingent * 2
    if elternteile == 2:
        bonus_kontingent = 8
    elif alleinerziehend:
        bonus_kontingent = 4
    else:
        bonus_kontingent = 0

    verplant = {
        "basis": sum(len(_monate_art(plan, BASIS)) for plan in plaene),
        "plus": sum(len(_monate_art(plan, PLUS)) for plan in plaene),
        "bonus": sum(len(_monate_art(plan, BONUS)) for plan in plaene),
    }
    kontingent = {
        "basis": basis_kontingent,
        "plus": plus_kontingent,
        "bonus": bonus_kontingent,
    }
    uebrig = {art: kontingent[art] - verplant[art] for art in kontingent}

    verstoesse: list[str] = []
    gewaehlt = set().union(*(_monate(plan) for plan in plaene))
    if not gewaehlt:
        verstoesse.append("Mindestens ein Lebensmonat muss gewählt sein.")

    for index, plan in enumerate(plaene, start=1):
        belegte = _monate(plan)
        if 0 < len(belegte) < 2:
            verstoesse.append(
                f"Elternteil {index} bezieht entweder keinen oder mindestens zwei Lebensmonate."
            )
        if elternteile == 1 and len(_monate_art(plan, BASIS)) > 12:
            verstoesse.append(f"Elternteil {index} hat mehr als 12 Basis-Monate.")
        if any(monat > 14 for monat in _monate_art(plan, BASIS)):
            verstoesse.append(f"Elternteil {index} bezieht Basiselterngeld nach Lebensmonat 14.")
        bonus = _monate_art(plan, BONUS)
        if bonus and len(bonus) < 2:
            verstoesse.append(f"Elternteil {index} bezieht nur einen Bonus-Monat.")
        if bonus and not _fortlaufend(bonus):
            verstoesse.append(f"Elternteil {index} bezieht Bonus nicht fortlaufend.")

    if elternteile == 2:
        basis_a = _monate_art(plan_a, BASIS)
        basis_b = _monate_art(plan_b, BASIS)
        parallel = {m for m in basis_a & basis_b if m <= 12}
        if len(parallel) > 1:
            verstoesse.append("Basiselterngeld wird parallel in mehr als einem Lebensmonat bezogen.")
        bonus_parallel = _monate_art(plan_a, BONUS) != _monate_art(plan_b, BONUS)
        if bonus_parallel:
            verstoesse.append("Partnerschaftsbonus muss von beiden Elternteilen parallel bezogen werden.")

    if verplant["basis"] > kontingent["basis"]:
        verstoesse.append("Das Basis-Kontingent wurde überschritten.")
    if verplant["plus"] > kontingent["plus"]:
        verstoesse.append("Das Plus-Kontingent wurde überschritten.")
    if verplant["bonus"] > kontingent["bonus"]:
        verstoesse.append("Das Bonus-Kontingent wurde überschritten.")

    after14 = set().union(
        *(
            {m for m in _monate(plan) if m > 14}
            for plan in plaene
        )
    )
    if after14 and not _fortlaufend(after14):
        verstoesse.append("Der Bezug nach Lebensmonat 14 muss lückenlos sein.")

    art_name = {
        BASIS: "basis",
        PLUS: "plus",
        BONUS: "bonus",
        KEIN_BEZUG: "kein",
    }
    monate: list[dict[str, Any]] = []
    for monat in range(1, PLANUNG_ANZAHL_MONATE + 1):
        a = art_name[plan_a[monat - 1]]
        b = art_name[plan_b[monat - 1]]
        if a == "kein" and b == "kein":
            continue
        eintrag: dict[str, Any] = {"lebensmonat": monat, "a": a}
        if elternteile == 2:
            eintrag["b"] = b
        monate.append(eintrag)

    return {
        "kontingent": kontingent,
        "verplant": verplant,
        "uebrig": uebrig,
        "verstoesse": verstoesse,
        "monate": monate,
        "alleinerziehend": alleinerziehend,
        "elternteile": elternteile,
    }
