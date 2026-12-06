from __future__ import annotations

import html
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

STANDARD_BASIS_URL = "https://www.gesetze-im-internet.de"
STAND = "gesetze-im-internet.de, abgerufen 2026-12-06"


@dataclass(frozen=True)
class Quelle:
    wert: str
    paragraph: str
    pfad: str
    stand: str = STAND

    @property
    def url(self) -> str:
        return f"{STANDARD_BASIS_URL}{self.pfad}"


QUELLEN = [
    Quelle("67 Prozent", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("1 800 Euro", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("300 Euro", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("175 000 Euro", "§ 1 Abs. 8 BEEG", "/beeg/__1.html"),
    Quelle("1 000 Euro", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("1 200 Euro", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("2 770 Euro", "§ 2 BEEG", "/beeg/__2.html"),
    Quelle("drei Jahre", "§ 2a BEEG", "/beeg/__2a.html"),
    Quelle("sechs Jahre", "§ 2a BEEG", "/beeg/__2a.html"),
    Quelle("10 Prozent", "§ 2a BEEG", "/beeg/__2a.html"),
    Quelle("75 Euro", "§ 2a BEEG", "/beeg/__2a.html"),
    Quelle("14 Jahren", "§ 2a BEEG", "/beeg/__2a.html"),
    Quelle("Hälfte des Basiselterngeldes", "§ 4a BEEG", "/beeg/__4a.html"),
    Quelle("24 und nicht mehr als 32 Wochenstunden", "§ 4b BEEG", "/beeg/__4b.html"),
    Quelle("vier Monatsbeträge", "§ 4b BEEG", "/beeg/__4b.html"),
    Quelle("mindestens zwei Lebensmonate", "§ 4b BEEG", "/beeg/__4b.html"),
]


def _normalisieren(text: str) -> str:
    ohne_tags = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(ohne_tags).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _basis_url() -> str:
    return os.environ.get("ELTERNGELD_BASE_URL", STANDARD_BASIS_URL).rstrip("/")


def _laden(url: str) -> tuple[int, str, str, str]:
    letzter_fehler: Exception | None = None
    for versuch in range(3):
        try:
            with urllib.request.urlopen(url, timeout=8) as antwort:
                ctype = antwort.headers.get("Content-Type", "")
                rohdaten = antwort.read()
                charset = "utf-8"
                match = re.search(r"charset=([^;]+)", ctype, re.I)
                if match:
                    charset = match.group(1).strip()
                try:
                    text = rohdaten.decode(charset, "replace")
                except LookupError:
                    text = rohdaten.decode("utf-8", "replace")
                return antwort.status, ctype, text, antwort.geturl()
        except urllib.error.HTTPError as fehler:
            return fehler.code, fehler.headers.get("Content-Type", ""), "", url
        except (urllib.error.URLError, OSError, TimeoutError) as fehler:
            letzter_fehler = fehler
            if versuch < 2:
                time.sleep(0.2)
    raise ConnectionError(str(letzter_fehler) if letzter_fehler else "Netzwerkfehler")


def _werte_json(quellen: list[Quelle], basis_url: str) -> list[dict[str, str]]:
    ergebnis = []
    for quelle in quellen:
        ergebnis.append(
            {
                "wert": quelle.wert,
                "paragraph": quelle.paragraph,
                "url": f"{basis_url}{quelle.pfad}",
                "stand": quelle.stand,
            }
        )
    return ergebnis


def pruefen() -> tuple[int, dict[str, Any]]:
    basis_url = _basis_url()
    seiten: dict[str, str] = {}
    geprueft: list[dict[str, Any]] = []
    for quelle in QUELLEN:
        if quelle.pfad not in seiten:
            try:
                status, ctype, text, final_url = _laden(f"{basis_url}{quelle.pfad}")
            except ConnectionError as fehler:
                return 3, {
                    "status": "netzwerkfehler",
                    "meldung": (
                        f"Netzwerkfehler beim Laden von {quelle.pfad}: {fehler}. "
                        "Bitte ELTERNGELD_BASE_URL prüfen oder es später erneut versuchen."
                    ),
                }
            if status != 200 or "text/html" not in ctype.lower():
                return 1, {
                    "status": "nicht_gefunden",
                    "meldung": (
                        f"Quelle nicht gefunden: {quelle.pfad} (HTTP {status}, {ctype or 'ohne Content-Type'}). "
                        "Bitte ELTERNGELD_BASE_URL prüfen oder es später erneut versuchen."
                    ),
                }
            ziel = urllib.parse.urlparse(final_url)
            if ziel.path.rstrip("/") != quelle.pfad.rstrip("/"):
                return 1, {
                    "status": "nicht_gefunden",
                    "meldung": (
                        f"Quelle nicht gefunden: {quelle.pfad} wurde auf {ziel.path or '/'} umgeleitet. "
                        "Bitte ELTERNGELD_BASE_URL prüfen oder es später erneut versuchen."
                    ),
                }
            seiten[quelle.pfad] = _normalisieren(text)
        bestaetigt = _normalisieren(quelle.wert).lower() in seiten[quelle.pfad].lower()
        geprueft.append(
            {
                "wert": quelle.wert,
                "paragraph": quelle.paragraph,
                "url": f"{basis_url}{quelle.pfad}",
                "stand": quelle.stand,
                "bestaetigt": bestaetigt,
            }
        )
        if not bestaetigt:
            return 1, {
                "status": "abweichend",
                "werte": geprueft,
                "meldung": (
                    f"ABWEICHEND: {quelle.paragraph}: {quelle.wert} nicht gefunden. "
                    "Gesetz geändert? Bitte prüfen."
                ),
            }
    return 0, {
        "status": "bestaetigt",
        "werte": geprueft,
        "meldung": "Alle geprüften Werte bestätigt.",
    }


def quellen_json(pruefen_flag: bool) -> dict[str, Any]:
    basis_url = _basis_url()
    if not pruefen_flag:
        return {"werte": _werte_json(QUELLEN, basis_url)}
    rc, daten = pruefen()
    if rc != 0:
        daten.setdefault("werte", _werte_json(QUELLEN, basis_url))
    return daten
