# elterngeld-cli

Elterngeld nach dem BEEG im Terminal berechnen und planen: offline, ohne Login
und mit `--json` für Agenten. Dieses Werkzeug ist inoffiziell und nicht vom
BMFSFJ.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/elterngeld-cli
elterngeld berechne 3000 --geburt 2026-03-10
elterngeld planer --a basis:1-12 --b basis:13-14
elterngeld berechne 2500 --geburt 2025-04-17 --steuerklasse IV --plan plus:1-10 --teilzeit 8-9:3657.24
elterngeld quellen --pruefen
```

Der erste Befehl berechnet Basiselterngeld für 3.000 € Bruttomonatseinkommen
und ein Kind. Der Planer zeigt das Kontingent für zwei Elternteile, die
Plus-Rechnung ein Teilzeit-Einkommen nach der Geburt, und
`quellen --pruefen` vergleicht die hinterlegten BEEG-Werte mit den
Gesetzesseiten.

**Hinweis:** Unverbindliche Berechnung; verbindlich entscheidet die zuständige
Elterngeldstelle. Inoffiziell, nicht vom BMFSFJ. Rechenlogik nach dem
offiziellen Elterngeldrechner (EUPL-1.2).

## Befehle

| Befehl | Zweck |
| --- | --- |
| `elterngeld netto BRUTTO` | Brutto → Bemessungsnetto nach Steuerklasse, Kindern und Erwerbsart |
| `elterngeld berechne BRUTTO` | Basiselterngeld, Elterngeld Plus, Geschwisterbonus und Mehrlingszuschlag je Lebensmonat |
| `elterngeld planer` | Monatsplan für ein oder zwei Elternteile prüfen und Kontingent anzeigen |
| `elterngeld anspruch` | Einkommensgrenze nach § 1 Abs. 8 BEEG prüfen |
| `elterngeld quellen [--pruefen]` | Quellen und hinterlegte Werte anzeigen bzw. gegen das Gesetz prüfen |

Globale Optionen wie `--json`, `--help` und `--version` funktionieren vor und
nach dem Unterkommando. Fehler nennen den nächsten Schritt und beenden den
Prozess mit einem eigenen Exit-Code (0 ok, 1 Quelle/nicht gefunden, 2 Eingabe,
3 Netz). Ausgaben mit Beträgen sind deutsch formatiert (`1.274,65 €`),
`--json` liefert maschinenlesbare Daten. Alle Einzelheiten stehen in
[`INTERFACE.md`](INTERFACE.md).

## Konfiguration

`ELTERNGELD_BASE_URL` überschreibt die Basis-URL ausschließlich für
`quellen --pruefen` (Standard `https://www.gesetze-im-internet.de`).
`ELTERNGELD_HEUTE=JJJJ-MM-TT` setzt das heutige Datum für reproduzierbare
Tests; ohne die Variable gilt das echte Datum. Es gibt keine
Konfigurationsdatei, keinen Cache und keinen Login. Nur `quellen --pruefen`
greift lesend auf das Netz zu.

Unterstützt werden Geburten vom 01.04.2025 bis 31.10.2027. Frühere Geburten
und die noch nicht beschlossene Reform für Geburten ab 01.11.2027 lehnt das
Werkzeug mit Exit 2 und einer Erklärung ab. Selbständige und Mischeinkommen
sind nicht Teil von v1; dafür verweist es auf den offiziellen Rechner unter
<https://www.familienportal.de>.

## Rechenmodell

- Lohnsteuer nach dem BMF-Programmablaufplan des Lohnsteuerjahres
  (Geburtsjahr − 1), Soli und Kirchensteuer mit Kinderfreibetrag.
- Sozialversicherung inklusive Übergangsbereich und Minijob-Sonderfall.
- Werbekostenpauschale nach BEEG-Richtlinien (102,50 €/Monat ab Geburten 2025).
- Ersatzrate 67–100 % nach § 2 BEEG, Mindestbetrag 300 €, Höchstbetrag
  1.800 €; Elterngeld Plus höchstens die Hälfte und mindestens 150 €.
- Geschwisterbonus, Mehrlingszuschlag, Teilzeit nach der Geburt und
  Partnerschaftsbonus nach §§ 2a, 4a und 4b BEEG.

## Prior Art

- **Offizieller Elterngeldrechner** des BMFSFJ (Familienportal), umgesetzt vom
  DigitalService, TypeScript, EUPL-1.2: Web-Widget, keine CLI und nicht als
  Bibliothek nutzbar.
- **mikelninh/elterngeld-mcp** (MIT): MCP mit vereinfachter Engine, ohne
  Brutto-zu-Netto nach Programmablaufplan und ohne Monatsplaner.
- **GETTSIM** (Python, Forschung): keine CLI für den Terminal-Alltag.

Diese CLI ergänzt das um Offline-Betrieb, `--json`, einen Rechenweg mit
Paragraph je Schritt, den Monatsplaner und prüfbare Quellen mit Stand.

## Tests und Lizenz

Die UX-Spec steht in [`docs/UX.md`](docs/UX.md), der Vertrag in
[`INTERFACE.md`](INTERFACE.md), die Anforderungen in
[`ANFORDERUNGEN.md`](ANFORDERUNGEN.md). Die Referenzfälle des offiziellen
Rechners liegen unter `tests/fixtures/golden/`. Die Harness wird unverändert
übernommen:

```bash
python3 tests/harness/ux_check.py .
python3 tests/harness/ux_session.py .
```

Lizenz: **EUPL-1.2**. Die Rechenlogik ist eine eigenständige Python-Übersetzung
des offiziellen Elterngeldrechners (EUPL-1.2); die BEEG-Texte stammen von
gesetze-im-internet.de. Details in [`NOTICE.md`](NOTICE.md).
