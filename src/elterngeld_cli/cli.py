from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date
from typing import Any

from . import __version__
from .datum import heute, parse_datum
from .elterngeld import (
    BASIS,
    BONUS,
    KEIN_BEZUG,
    PLANUNG_ANZAHL_MONATE,
    PLUS,
    Geschwisterkind,
    Zeitraum,
    berechne,
    werbekostenpauschale,
)
from .netto import ERWERBSARTEN, NettoErgebnis, netto_berechnen
from .planer import plane
from .quellen import STAND, quellen_json, pruefen
from .rundung import auf_cent

DISCLAIMER = (
    "Unverbindliche Berechnung; verbindlich entscheidet die zuständige "
    "Elterngeldstelle. Inoffiziell, nicht vom BMFSFJ. Rechenlogik nach dem "
    "offiziellen Elterngeldrechner (EUPL-1.2)."
)
ARTEN = {"basis": BASIS, "plus": PLUS, "bonus": BONUS}
ERWERB_ERLAUBT = ("nein", "mit-sozi", "ohne-sozi", "minijob")
STEUERKLASSEN = ("I", "II", "III", "IV", "V", "VI")
GEBURT_VON = date(2025, 4, 1)
GEBURT_BIS = date(2027, 10, 31)


class NutzungsFehler(Exception):
    def __init__(self, nachricht: str, code: int = 2):
        super().__init__(nachricht)
        self.nachricht = nachricht
        self.code = code


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise NutzungsFehler(message, 2)


def _betrag(text: str, name: str) -> float:
    try:
        wert = float(text.replace(",", "."))
    except ValueError as fehler:
        raise argparse.ArgumentTypeError(f"{name} muss eine Zahl >= 0 sein.") from fehler
    if wert < 0 or not math.isfinite(wert):
        raise argparse.ArgumentTypeError(f"{name} muss eine Zahl >= 0 sein.")
    return wert


def _brutto(text: str) -> float:
    return _betrag(text, "Brutto")


def _netto_wert(text: str) -> float:
    return _betrag(text, "Netto")


def _zve(text: str) -> float:
    return _betrag(text, "ZVE")


def _faktor(text: str) -> float:
    wert = _betrag(text, "Faktor")
    if not 0.7 <= wert <= 1.0:
        raise argparse.ArgumentTypeError("Faktor: erlaubt sind Werte von 0,7 bis 1,0.")
    return wert


def _kinderfreibetrag(text: str) -> float:
    return _betrag(text, "Kinderfreibetrag")


def _kinder(text: str) -> int:
    try:
        wert = int(text)
    except ValueError as fehler:
        raise argparse.ArgumentTypeError("Kinder muss eine ganze Zahl >= 1 sein.") from fehler
    if wert < 1:
        raise argparse.ArgumentTypeError("Kinder muss eine ganze Zahl >= 1 sein.")
    return wert


def _datum_geburt(text: str) -> date:
    try:
        wert = parse_datum(text)
    except ValueError as fehler:
        raise argparse.ArgumentTypeError(
            "Geburt muss ein Datum im Format JJJJ-MM-TT sein."
        ) from fehler
    if not GEBURT_VON <= wert <= GEBURT_BIS:
        raise argparse.ArgumentTypeError(
            f"Geburt {text}: unterstützt werden Geburten vom 01.04.2025 bis 31.10.2027."
        )
    return wert


def _datum_geschwister(text: str) -> date:
    try:
        return parse_datum(text)
    except ValueError as fehler:
        raise argparse.ArgumentTypeError(
            "Geschwister muss ein Datum im Format JJJJ-MM-TT sein."
        ) from fehler


def _plan(text: str) -> list[str]:
    planung = [KEIN_BEZUG] * PLANUNG_ANZAHL_MONATE
    belegt: set[int] = set()
    for teil in text.split(","):
        if not teil:
            continue
        if ":" not in teil or "-" not in teil.split(":", 1)[1]:
            raise NutzungsFehler(
                "Plan: erwartet wird art:von-bis, zum Beispiel basis:1-12.", 2
            )
        art_text, bereich = teil.split(":", 1)
        art = ARTEN.get(art_text)
        if art is None:
            raise NutzungsFehler(
                "Plan: erlaubte Arten sind basis, plus und bonus.", 2
            )
        von_text, bis_text = bereich.split("-", 1)
        try:
            von, bis = int(von_text), int(bis_text)
        except ValueError as fehler:
            raise NutzungsFehler("Plan: von und bis müssen ganze Monate sein.", 2) from fehler
        if not 1 <= von <= bis <= PLANUNG_ANZAHL_MONATE:
            raise NutzungsFehler(
                "Plan: Monate müssen zwischen 1 und 32 liegen und von <= bis sein.", 2
            )
        monate = set(range(von, bis + 1))
        if belegt & monate:
            raise NutzungsFehler("Plan: Bereiche dürfen sich nicht überschneiden.", 2)
        belegt |= monate
        for monat in range(von, bis + 1):
            planung[monat - 1] = art
    return planung


def _teilzeit(text: str) -> list[Zeitraum]:
    zeitraeume: list[Zeitraum] = []
    for teil in text.split(","):
        if not teil:
            continue
        if ":" not in teil or "-" not in teil.split(":", 1)[0]:
            raise NutzungsFehler(
                "Teilzeit: erwartet wird von-bis:brutto, zum Beispiel 5-6:1000.", 2
            )
        bereich, brutto_text = teil.split(":", 1)
        von_text, bis_text = bereich.split("-", 1)
        try:
            von, bis = int(von_text), int(bis_text)
            brutto = float(brutto_text.replace(",", "."))
        except ValueError as fehler:
            raise NutzungsFehler(
                "Teilzeit: von/bis müssen Monate und brutto eine Zahl sein.", 2
            ) from fehler
        if not 1 <= von <= bis <= PLANUNG_ANZAHL_MONATE:
            raise NutzungsFehler(
                "Teilzeit: Monate müssen zwischen 1 und 32 liegen und von <= bis sein.", 2
            )
        if brutto < 0 or not math.isfinite(brutto):
            raise NutzungsFehler("Teilzeit: brutto muss eine Zahl >= 0 sein.", 2)
        zeitraeume.append(Zeitraum(von, bis, brutto))
    return zeitraeume


def _geschwister(text: str) -> list[Geschwisterkind]:
    kinder: list[Geschwisterkind] = []
    for teil in text.split(","):
        if not teil:
            continue
        datum_text, _, flag = teil.partition(":")
        try:
            geburtstag = _datum_geschwister(datum_text)
        except argparse.ArgumentTypeError as fehler:
            raise NutzungsFehler(str(fehler), 2) from fehler
        if flag and flag != "behindert":
            raise NutzungsFehler(
                "Geschwister: erlaubt ist JJJJ-MM-TT oder JJJJ-MM-TT:behindert.", 2
            )
        kinder.append(Geschwisterkind(geburtstag, flag == "behindert"))
    return kinder


def _euro(wert: float) -> str:
    text = f"{wert:,.2f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


ABZUG_SCHRITTE = (
    "Lohnsteuer",
    "Solidaritätszuschlag",
    "Kirchensteuer",
    "Kranken- und Pflegeversicherung",
    "Rentenversicherung",
    "Arbeitslosenversicherung",
)


def _minus(wert: float) -> float:
    """Abzug als negative Zahl; 0 bleibt 0 (kein −0 im JSON)."""
    return -wert if wert else 0.0


def _netto_schritte(erg: NettoErgebnis) -> list[dict[str, Any]]:
    """Abzüge je Posten, so wie netto.py sie aufschlüsselt."""
    jahr = erg.lohnsteuerjahr
    return [
        {"schritt": "Brutto", "wert": erg.brutto, "quelle": "Eingabe"},
        {
            "schritt": "Lohnsteuer",
            "wert": _minus(erg.lohnsteuer),
            "quelle": f"§ 39b EStG, Programmablaufplan {jahr} (§ 2e Abs. 1 BEEG)",
        },
        {
            "schritt": "Solidaritätszuschlag",
            "wert": _minus(erg.solidaritaetszuschlag),
            "quelle": "§ 4 SolZG 1995 (§ 2e Abs. 4 BEEG)",
        },
        {
            "schritt": "Kirchensteuer",
            "wert": _minus(erg.kirchensteuer),
            "quelle": "§ 2e Abs. 5 BEEG: 8 Prozent, nur mit --kirchensteuer",
        },
        {
            "schritt": "Kranken- und Pflegeversicherung",
            "wert": _minus(erg.krankenversicherung),
            "quelle": "§ 2f Abs. 1 Nr. 1 BEEG: 9 Prozent Pauschale",
        },
        {
            "schritt": "Rentenversicherung",
            "wert": _minus(erg.rentenversicherung),
            "quelle": "§ 2f Abs. 1 Nr. 2 BEEG: 10 Prozent Pauschale",
        },
        {
            "schritt": "Arbeitslosenversicherung",
            "wert": _minus(erg.arbeitslosenversicherung),
            "quelle": "§ 2f Abs. 1 Nr. 3 BEEG: 2 Prozent Pauschale",
        },
        {
            "schritt": "Bemessungsnetto",
            "wert": erg.netto,
            "quelle": "§ 2 Abs. 3 BEEG: Brutto abzüglich Steuern und Sozialabgaben",
        },
    ]


def _rechenweg_berechne(ergebnis: Any, w: dict[str, Any]) -> list[dict[str, Any]]:
    """Schritt für Schritt von Brutto bis zu den Zuschlägen, je mit Paragraph."""
    schritte: list[dict[str, Any]] = []
    nein = w["erwerb"] == "nein"
    erg = ergebnis.netto_ergebnis
    if nein:
        schritte.append(
            {
                "schritt": "Bemessungsnetto",
                "wert": ergebnis.bemessungsnetto,
                "quelle": (
                    "§ 2 Abs. 3 BEEG: bei --erwerb nein wird kein "
                    "Erwerbseinkommen vor der Geburt angesetzt"
                ),
            }
        )
    elif w["netto_wert"] is not None:
        schritte.append(
            {
                "schritt": "Bemessungsnetto",
                "wert": ergebnis.bemessungsnetto,
                "quelle": "§ 2 Abs. 3 BEEG, Eingabe über --netto (vor Werbungskostenpauschale)",
            }
        )
    elif erg is not None:
        schritte.extend(_netto_schritte(erg))
    if not nein:
        wkp = werbekostenpauschale(w["geburt"])
        bezugswert = auf_cent(max(ergebnis.bemessungsnetto - wkp, 0.0))
        schritte.extend(
            [
                {
                    "schritt": "Werbungskostenpauschale",
                    "wert": _minus(wkp),
                    "quelle": (
                        "§ 2e Abs. 2 BEEG: Arbeitnehmer-Pauschbetrag, "
                        f"1.230 € pro Jahr ÷ 12 = {_euro(wkp)}"
                    ),
                },
                {
                    "schritt": "Bezugswert",
                    "wert": bezugswert,
                    "quelle": (
                        "§ 2 Abs. 2 BEEG: Bemessungsnetto abzüglich "
                        "Werbungskostenpauschale"
                    ),
                },
                {
                    "schritt": "Ersatzrate",
                    "wert": ergebnis.ersatzrate,
                    "quelle": (
                        "§ 2 Abs. 2 BEEG: 67 Prozent ± 0,1 Prozentpunkte je 2 € "
                        "unter 1.000 € beziehungsweise über 1.200 € "
                        "(100 Prozent ab 340 €, 65 Prozent ab 1.240 €)"
                    ),
                },
                {
                    "schritt": "Basiselterngeld",
                    "wert": ergebnis.basisbetrag,
                    "quelle": (
                        "§ 2 Abs. 1 und 4 BEEG: Ersatzrate × Bezugswert, "
                        "mindestens 300 €, höchstens 1.800 €"
                    ),
                },
                {
                    "schritt": "Elterngeld Plus",
                    "wert": ergebnis.plusbetrag,
                    "quelle": (
                        "§ 4a Abs. 1 BEEG: Hälfte des Basiselterngeldes, "
                        "mindestens 150 €"
                    ),
                },
            ]
        )
    else:
        schritte.extend(
            [
                {
                    "schritt": "Ersatzrate",
                    "wert": ergebnis.ersatzrate,
                    "quelle": "§ 2 Abs. 2 BEEG (ohne Erwerbseinkommen ohne Bedeutung)",
                },
                {
                    "schritt": "Basiselterngeld",
                    "wert": ergebnis.basisbetrag,
                    "quelle": "§ 2 Abs. 4 BEEG: Mindestbetrag 300 €",
                },
                {
                    "schritt": "Elterngeld Plus",
                    "wert": ergebnis.plusbetrag,
                    "quelle": "§ 4a Abs. 1 BEEG: Hälfte des Basiselterngeldes, mindestens 150 €",
                },
            ]
        )
    geschwister = next(
        (m["geschwisterbonus"] for m in ergebnis.monate if m["geschwisterbonus"] > 0), 0.0
    )
    if geschwister:
        schritte.append(
            {
                "schritt": "Geschwisterbonus",
                "wert": geschwister,
                "quelle": (
                    "§ 2a Abs. 1 BEEG: 10 Prozent, mindestens 75 € "
                    "(Elterngeld Plus: mindestens 37,50 €)"
                ),
            }
        )
    mehrlinge = next(
        (m["mehrlingszuschlag"] for m in ergebnis.monate if m["mehrlingszuschlag"] > 0),
        0.0,
    )
    if mehrlinge:
        schritte.append(
            {
                "schritt": "Mehrlingszuschlag",
                "wert": mehrlinge,
                "quelle": (
                    "§ 2a Abs. 4 BEEG: 300 € je weiteres Kind "
                    "(Elterngeld Plus: 150 €)"
                ),
            }
        )
    return schritte


def _rechenweg_text(schritte: list[dict[str, Any]]) -> list[str]:
    """Kurze, eingerückte Textfassung des Rechenwegs für das Terminal."""
    zeilen = ["Rechenweg:"]
    for schritt in schritte:
        wert = schritt["wert"]
        if schritt["schritt"] in ABZUG_SCHRITTE and wert == 0:
            continue
        if schritt["schritt"] == "Ersatzrate":
            text = f"{wert:.3f}".replace(".", ",")
        else:
            text = _euro(wert)
        zeilen.append(f"  {schritt['schritt']}: {text} ({schritt['quelle']})")
    return zeilen


def _json_ausgabe(daten: dict[str, Any]) -> None:
    print(json.dumps(daten, ensure_ascii=False, separators=(",", ":")))


def _fehler(nachricht: str, code: int, json_flag: bool) -> int:
    if json_flag:
        _json_ausgabe(
            {
                "fehler": nachricht,
                "naechster_schritt": (
                    "Bitte Aufruf und Werte prüfen; mit --help werden die erlaubten "
                    "Werte und Beispiele angezeigt."
                ),
            }
        )
    else:
        print(f"Fehler: {nachricht}", file=sys.stderr)
        print(
            "Nächster Schritt: Bitte Aufruf und Werte prüfen; --help zeigt die erlaubten Werte.",
            file=sys.stderr,
        )
    return code


def _parser() -> Parser:
    parser = Parser(prog="elterngeld", description="Elterngeld nach dem BEEG berechnen.")
    parser.add_argument("--json", action="store_true", help="Ausgabe als JSON")
    parser.add_argument("--version", action="version", version=f"elterngeld {__version__}")
    unter = parser.add_subparsers(dest="kommando", required=True)

    def gemeinsame_optionen(p: Parser) -> None:
        p.add_argument("brutto", nargs="?", type=_brutto, default=None)
        p.add_argument("--netto", dest="netto_wert", type=_netto_wert, default=None)
        p.add_argument("--geburt", type=_datum_geburt, default=None)
        p.add_argument("--steuerklasse", choices=STEUERKLASSEN, default="I")
        p.add_argument("--faktor", type=_faktor, default=None)
        p.add_argument("--kirchensteuer", action="store_true")
        p.add_argument("--kinderfreibetrag", type=_kinderfreibetrag, default=0.0)
        p.add_argument("--erwerb", choices=(*ERWERB_ERLAUBT, "selbstaendig", "misch"), default="mit-sozi")
        p.add_argument("--keine-gkv", dest="keine_gkv", action="store_true")
        p.add_argument("--keine-grv", dest="keine_grv", action="store_true")
        p.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    netto = unter.add_parser("netto", help="Brutto zu Bemessungsnetto rechnen")
    gemeinsame_optionen(netto)

    rechen = unter.add_parser("berechne", help="Elterngeld je Lebensmonat berechnen")
    gemeinsame_optionen(rechen)
    rechen.add_argument("--plan", type=_plan, default=None)
    rechen.add_argument("--teilzeit", type=_teilzeit, default=None)
    rechen.add_argument("--kinder", type=_kinder, default=1)
    rechen.add_argument("--geschwister", type=_geschwister, default=None)
    rechen.add_argument("--mutterschaft", type=int, choices=(8, 12), default=0)

    planer = unter.add_parser("planer", help="Monatsplan prüfen")
    planer.add_argument("--a", type=_plan, default=None)
    planer.add_argument("--b", type=_plan, default=None)
    planer.add_argument("--alleinerziehend", action="store_true")
    planer.add_argument("--geburt", type=_datum_geburt, default=None)
    planer.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    anspruch = unter.add_parser("anspruch", help="Einkommensgrenze prüfen")
    anspruch.add_argument("--zve", type=_zve, default=None, help="zu versteuerndes Einkommen (erforderlich)")
    anspruch.add_argument("--zve-partner", type=_zve, default=0.0)
    anspruch.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    quellen = unter.add_parser("quellen", help="Quellen anzeigen und prüfen")
    quellen.add_argument("--pruefen", action="store_true")
    quellen.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return parser


def _gemeinsame_werte(args: argparse.Namespace) -> dict[str, Any]:
    if args.brutto is not None and args.netto_wert is not None:
        raise NutzungsFehler(
            "Brutto und --netto dürfen nicht zugleich angegeben werden.", 2
        )
    erwerb = args.erwerb
    if erwerb in ("selbstaendig", "misch"):
        raise NutzungsFehler(
            f"Erwerb {erwerb} wird in v1 nicht unterstützt. Bitte den offiziellen "
            "Rechner unter https://www.familienportal.de verwenden.",
            2,
        )
    steuerklasse = args.steuerklasse
    faktor = args.faktor if args.faktor is not None else 1.0
    if args.faktor is not None:
        if steuerklasse != "IV":
            raise NutzungsFehler(
                "Faktor ist nur zusammen mit Steuerklasse IV erlaubt.", 2
            )
        steuerklasse = "IVMitFaktor"
    geburt = args.geburt or heute()
    if not GEBURT_VON <= geburt <= GEBURT_BIS:
        raise NutzungsFehler(
            f"Geburt {geburt.isoformat()}: unterstützt werden Geburten vom "
            "01.04.2025 bis 31.10.2027.",
            2,
        )
    return {
        "brutto": args.brutto or 0.0,
        "netto_wert": args.netto_wert,
        "geburt": geburt,
        "steuerklasse": steuerklasse,
        "faktor": faktor,
        "kirchensteuer": args.kirchensteuer,
        "kinderfreibetrag": args.kinderfreibetrag,
        "erwerb": erwerb,
        "krankenversichert": not args.keine_gkv,
        "rentenversichert": not args.keine_grv,
        "geburt_angenommen": args.geburt is None,
    }


def _netto_kommando(args: argparse.Namespace, json_flag: bool) -> int:
    w = _gemeinsame_werte(args)
    if w["netto_wert"] is not None:
        netto = w["netto_wert"]
        schritte: list[dict[str, Any]] = [
            {
                "schritt": "Bemessungsnetto",
                "wert": netto,
                "quelle": "§ 2 Abs. 3 BEEG, Eingabe über --netto",
            }
        ]
        daten = {
            "netto": netto,
            "brutto": 0.0,
            "abzuege": {
                "lohnsteuer": 0.0,
                "solidaritaetszuschlag": 0.0,
                "kirchensteuer": 0.0,
                "sozialabgaben": 0.0,
            },
            "lohnsteuerjahr": min(w["geburt"].year - 1, 2026),
            "rechenweg": schritte,
            "hinweise": ["Bemessungsnetto direkt übernommen."],
            "disclaimer": DISCLAIMER,
        }
    else:
        ergebnis = netto_berechnen(
            w["geburt"],
            w["brutto"],
            w["steuerklasse"],
            w["faktor"],
            w["kirchensteuer"],
            w["kinderfreibetrag"],
            w["erwerb"],
            w["krankenversichert"],
            w["rentenversichert"],
        )
        schritte = _netto_schritte(ergebnis)
        daten = ergebnis.als_json()
        daten["rechenweg"] = schritte
        daten["hinweise"] = (
            ["Annahme: Geburt heute"] if w["geburt_angenommen"] else []
        )
        daten["disclaimer"] = DISCLAIMER

    if json_flag:
        _json_ausgabe(daten)
        return 0

    if w["netto_wert"] is not None:
        print(f"Bemessungsnetto: {_euro(w['netto_wert'])}")
    else:
        print(f"Bemessungsnetto: {_euro(daten['netto'])}")
        for zeile in _rechenweg_text(schritte):
            print(zeile)
    if w["geburt_angenommen"]:
        print("Annahme: Geburt heute")
    print(DISCLAIMER)
    return 0


def _berechne_kommando(args: argparse.Namespace, json_flag: bool) -> int:
    w = _gemeinsame_werte(args)
    ergebnis = berechne(
        geburt=w["geburt"],
        brutto=w["brutto"],
        netto_vor_geburt=w["netto_wert"],
        steuerklasse=w["steuerklasse"],
        faktor=w["faktor"],
        kirchensteuer=w["kirchensteuer"],
        kinderfreibetrag=w["kinderfreibetrag"],
        erwerb=w["erwerb"],
        krankenversichert=w["krankenversichert"],
        rentenversichert=w["rentenversichert"],
        planung=args.plan,
        teilzeit=args.teilzeit,
        kinder=args.kinder,
        geschwister=args.geschwister,
        mutterschaft_wochen=args.mutterschaft,
    )
    if ergebnis.partnerbonus_fehler:
        return _fehler(
            "Partnerschaftsbonus ohne passendes Teilzeit-Einkommen. § 4b BEEG "
            "verlangt bei beiden Elternteilen 24–32 Wochenstunden; bitte "
            "--teilzeit für die Bonusmonate angeben oder den Bonus entfernen.",
            2,
            json_flag,
        )
    monate = [
        {
            "lebensmonat": m["lebensmonat"],
            "art": m["art"],
            "betrag": m["betrag"],
            "geschwisterbonus": m["geschwisterbonus"],
            "mehrlingszuschlag": m["mehrlingszuschlag"],
        }
        for m in ergebnis.monate
    ]
    schritte = _rechenweg_berechne(ergebnis, w)
    daten = {
        "basisbetrag": ergebnis.basisbetrag,
        "plusbetrag": ergebnis.plusbetrag,
        "bemessungsnetto": ergebnis.bemessungsnetto,
        "ersatzrate": ergebnis.ersatzrate,
        "monate": monate,
        "summe": ergebnis.summe,
        "rechenweg": schritte,
        "hinweise": ["Annahme: Geburt heute"] if w["geburt_angenommen"] else [],
        "quellen": [
            {"paragraph": "§ 2 BEEG", "stand": STAND},
            {"paragraph": "§ 2a BEEG", "stand": STAND},
            {"paragraph": "§ 4a BEEG", "stand": STAND},
        ],
        "disclaimer": DISCLAIMER,
    }
    if json_flag:
        _json_ausgabe(daten)
        return 0

    if ergebnis.basisbetrag:
        print(f"Basiselterngeld: {_euro(ergebnis.basisbetrag)} je Monat")
    if ergebnis.plusbetrag:
        print(f"Plusbetrag: {_euro(ergebnis.plusbetrag)} je Monat")
    if (
        len(monate) == 12
        and all(m["art"] == "basis" for m in monate)
        and [m["lebensmonat"] for m in monate] == list(range(1, 13))
    ):
        print("Lebensmonate 1–12: Basiselterngeld")
    else:
        for m in monate:
            zusatz = ""
            if (
                m["art"] == "plus"
                and m["betrag"] == 150.0
                and ergebnis.plusbetrag > 150.0
            ):
                zusatz = " (Mindestbetrag Elterngeld Plus)"
            print(f"Lebensmonat {m['lebensmonat']}: {_euro(m['betrag'])}{zusatz}")
    print(f"Summe: {_euro(ergebnis.summe)}")
    for zeile in _rechenweg_text(schritte):
        print(zeile)
    if w["geburt_angenommen"]:
        print("Annahme: Geburt heute")
    print(DISCLAIMER)
    return 0


def _planer_tabelle(daten: dict[str, Any]) -> list[str]:
    zeilen: list[str] = []
    if not daten["monate"]:
        return zeilen
    zweit = daten["elternteile"] == 2
    kopf = ["Lebensmonat", "A"] + (["B"] if zweit else [])
    zeilen.append("  ".join(kopf))
    for eintrag in daten["monate"]:
        reihe = [str(eintrag["lebensmonat"]), eintrag["a"]]
        if zweit:
            reihe.append(eintrag["b"])
        zeilen.append("  ".join(reihe))
    return zeilen


def _planer_kommando(args: argparse.Namespace, json_flag: bool) -> int:
    hat_plan = args.a is not None or args.b is not None
    daten = plane(args.a, args.b, args.alleinerziehend)
    if not hat_plan:
        daten["verstoesse"] = []
        daten["beispiel"] = "elterngeld planer --a basis:1-12 --b basis:13-14"
    if json_flag:
        _json_ausgabe(daten)
        return 2 if hat_plan and daten["verstoesse"] else 0

    if not hat_plan:
        print(f"Basis-Kontingent: {daten['kontingent']['basis']} Monate")
        print(f"Plus-Kontingent: {daten['kontingent']['plus']} Monate")
        print(f"Bonus-Kontingent: {daten['kontingent']['bonus']} Monate")
        print(f"Beispiel: {daten['beispiel']}")
        return 0

    partner = daten["kontingent"]["basis"] - 12
    if partner:
        print(
            f"Basis-Kontingent: {daten['kontingent']['basis']} Monate "
            f"(12 + {partner} Partnermonate)"
        )
    else:
        print(f"Basis-Kontingent: {daten['kontingent']['basis']} Monate (12 Monate)")
    print(f"Plus-Kontingent: {daten['kontingent']['plus']} Monate")
    print(f"Bonus-Kontingent: {daten['kontingent']['bonus']} Monate")
    print(
        f"Verplant: {daten['verplant']['basis']} Monate, "
        f"übrig: {daten['uebrig']['basis']} Monate"
    )
    if daten["verstoesse"]:
        for verstoss in daten["verstoesse"]:
            print(f"- {verstoss}")
        return 2
    print("Keine Regelverstöße")
    for zeile in _planer_tabelle(daten):
        print(zeile)
    return 0


def _anspruch_kommando(args: argparse.Namespace, json_flag: bool) -> int:
    if args.zve is None:
        raise NutzungsFehler(
            "Anspruch: --zve BETRAG ist erforderlich, zum Beispiel --zve 100000.", 2
        )
    summe = args.zve + args.zve_partner
    grenze = 175000.0
    berechtigt = summe <= grenze
    daten = {
        "anspruch": berechtigt,
        "zve": args.zve,
        "zve_partner": args.zve_partner,
        "grenze": grenze,
        "rechenweg": [
            {
                "schritt": "ZVE gesamt",
                "wert": summe,
                "quelle": "§ 1 Abs. 8 BEEG",
            }
        ],
    }
    if json_flag:
        _json_ausgabe(daten)
        return 0
    print(f"Anspruch: {'ja' if berechtigt else 'nein'}")
    print(f"ZVE: {_euro(summe)}")
    print(f"Grenze: {_euro(grenze)}")
    print("§ 1 Abs. 8 BEEG: Anspruch entfällt bei mehr als 175.000 € zu versteuerndem Einkommen.")
    return 0


def _quellen_kommando(args: argparse.Namespace, json_flag: bool) -> int:
    if not args.pruefen:
        daten = quellen_json(False)
        if json_flag:
            _json_ausgabe(daten)
            return 0
        for wert in daten["werte"]:
            print(
                f"{wert['paragraph']}: {wert['wert']} "
                f"({wert['url']}, Stand {wert['stand']})"
            )
        return 0

    rc, daten = pruefen()
    if json_flag:
        _json_ausgabe(daten)
        return rc
    if rc != 0:
        print(daten.get("meldung", "Quelle nicht gefunden."), file=sys.stderr)
        return rc
    for wert in daten["werte"]:
        print(f"{wert['paragraph']}: {wert['wert']} – bestätigt")
    print(daten["meldung"])
    return 0


def main(argv: list[str] | None = None) -> int:
    args_liste = list(sys.argv[1:] if argv is None else argv)
    json_flag = "--json" in args_liste or not sys.stdout.isatty()
    args_liste = [arg for arg in args_liste if arg != "--json"]
    if "--version" in args_liste:
        print(f"elterngeld {__version__}")
        return 0
    parser = _parser()
    try:
        args = parser.parse_args(args_liste)
    except NutzungsFehler as fehler:
        nachricht = fehler.nachricht
        if "steuerklasse" in nachricht.lower():
            nachricht = "Steuerklasse: erlaubt sind I, II, III, IV, V, VI."
        return _fehler(nachricht, fehler.code, json_flag)
    except SystemExit as fehler:
        return int(fehler.code or 0)

    try:
        if args.kommando == "netto":
            return _netto_kommando(args, json_flag)
        if args.kommando == "berechne":
            return _berechne_kommando(args, json_flag)
        if args.kommando == "planer":
            return _planer_kommando(args, json_flag)
        if args.kommando == "anspruch":
            return _anspruch_kommando(args, json_flag)
        if args.kommando == "quellen":
            return _quellen_kommando(args, json_flag)
    except NutzungsFehler as fehler:
        return _fehler(fehler.nachricht, fehler.code, json_flag)
    except (KeyboardInterrupt, EOFError):
        return _fehler("Abgebrochen. Bitte den Aufruf erneut starten.", 2, json_flag)
    except Exception as fehler:  # noqa: BLE001 - CLI darf nie mit Traceback enden
        return _fehler(
            f"Unerwarteter Fehler: {fehler}. Bitte Aufruf und Werte prüfen.",
            2,
            json_flag,
        )
    return _fehler("Unbekanntes Unterkommando. Erlaubt sind netto, berechne, planer, anspruch, quellen.", 2, json_flag)


def entrypoint() -> None:
    sys.exit(main())


if __name__ == "__main__":
    entrypoint()
