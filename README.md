# elterngeld-cli

Elterngeld nach dem BEEG im Terminal berechnen und planen: offline, ohne Login
und mit `--json` für Agenten. Die Rechenlogik folgt dem offiziellen
Elterngeldrechner; die Rechtsgrundlagen stehen im BEEG.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/elterngeld-cli
elterngeld berechne 3000 --geburt 2026-03-10
elterngeld planer --a basis:1-12 --b basis:13-14
elterngeld quellen --pruefen
```

Der erste Befehl berechnet Basiselterngeld für 3.000 € Bruttomonatseinkommen
und ein Kind. Der Planer zeigt das Kontingent für zwei Elternteile, und
`quellen --pruefen` vergleicht die hinterlegten BEEG-Werte mit den
Gesetzesseiten. Ohne `--geburt` gilt das heutige Datum; für reproduzierbare
Ausgaben kann `ELTERNGELD_HEUTE=2026-12-06` gesetzt werden. `quellen --pruefen`
ist der einzige Befehl mit Netzwerkzugriff und respektiert
`ELTERNGELD_BASE_URL`.

## Befehle

| Befehl | Zweck |
| --- | --- |
| `elterngeld netto BRUTTO` | Brutto → Netto und Bemessungsnetto nach Steuerklasse, Kindern und Erwerbsart |
| `elterngeld berechne BRUTTO` | Basiselterngeld, Elterngeld Plus, Geschwisterbonus und Mehrlingszuschlag je Lebensmonat |
| `elterngeld planer` | Monatsplan für ein oder zwei Elternteile prüfen und Kontingent anzeigen |
| `elterngeld anspruch` | Anspruchsdauer und Partnermonate nach § 4 BEEG |
| `elterngeld quellen [--pruefen]` | Quellen und hinterlegte Werte anzeigen bzw. gegen das Gesetz prüfen |

Globale Optionen wie `--json`, `--help` und `--version` funktionieren vor und
nach dem Unterkommando. Fehler nennen den nächsten Schritt und beenden den
Prozess mit einem eigenen Exit-Code (0 ok, 1 Quelle/ nicht gefunden, 2
Eingabe, 3 Netz). Ausgaben mit Beträgen sind deutsch formatiert
(`1.274,65 €`), `--json` liefert maschinenlesbare Daten.

## Rechenmodell

- Lohnsteuer nach dem BMF-Programmablaufplan des Lohnsteuerjahres
  (Geburtsjahr − 1), Soli und Kirchensteuer mit Kinderfreibetrag.
- Sozialversicherung inklusive Übergangsbereich und Minijob-Sonderfall.
- Werbekostenpauschale nach BEEG-Richtlinien (102,50 €/Monat ab Geburten 2025).
- Ersatzrate 67–100 % nach § 2 BEEG, Mindestbetrag 300 €, Höchstbetrag
  1.800 €; Elterngeld Plus höchstens die Hälfte und mindestens 150 €.
- Geschwisterbonus, Mehrlingszuschlag, Teilzeit nach der Geburt und
  Partnerschaftsbonus nach §§ 2a, 4a und 4b BEEG.

Unterstützt werden Geburten vom 01.04.2025 bis 31.10.2027. Frühere Geburten
und die noch nicht beschlossene Reform für Geburten ab 01.11.2027 lehnt das
Tool mit Exit 2 und einer Erklärung ab. Keine Beratung: verbindlich entscheidet
die zuständige Elterngeldstelle.

## Tests und Lizenz

Die UX-Spec steht in [`docs/UX.md`](docs/UX.md), die Referenzfälle liegen unter
`tests/fixtures/golden/`. Die Harness wird unverändert übernommen:

```bash
python3 tests/harness/ux_check.py .
python3 tests/harness/ux_session.py .
```

Lizenz: EUPL-1.2. Die Rechenlogik ist eine portsierte Nachbildung des
offiziellen Elterngeldrechners (EUPL-1.2); die BEEG-Texte stammen von
gesetze-im-internet.de. Details in [`NOTICE.md`](NOTICE.md).
