# Anforderungen: elterngeld-cli

## Zweck

`elterngeld` berechnet Elterngeld nach dem BEEG offline im Terminal und liefert
mit `--json` maschinenlesbare Ergebnisse für Agenten. Der Weg führt von Brutto
über Lohnsteuer, Solidaritätszuschlag, Kirchensteuer und Sozialabgaben zum
Bemessungsnetto, dann über die Ersatzrate zu Basiselterngeld, Elterngeld Plus
und Partnerschaftsbonus. Dazu kommen Geschwisterbonus, Mehrlingszuschlag,
Mutterschaftsleistung, Teilzeit-Einkommen nach der Geburt, ein Monatsplaner für
ein oder zwei Elternteile, die Einkommensgrenze und eine Quellenliste mit
Paragraph und Stand.

Das Werkzeug ist inoffiziell, rechnet ohne Login und schreibt keine Daten.
Netzwerk wird ausschließlich lesend für `quellen --pruefen` verwendet.

## Nutzer-Aufgaben

1. **Brutto zu Bemessungsnetto rechnen.** Für ein Monatsbrutto und eine
   Steuerklasse die Abzüge und das Bemessungsnetto nachvollziehbar anzeigen.
2. **Elterngeld für Lebensmonate berechnen.** Basiselterngeld, Elterngeld Plus,
   Partnerschaftsbonus, Geschwisterbonus, Mehrlingszuschlag, Mutterschaft und
   Teilzeit nach der Geburt je Lebensmonat ausweisen.
3. **Monate planen.** Kontingente (12/14 Basis, 24/28 Plus, 0/4/8 Bonus),
   verplante und übrige Monate sowie Regelverstöße für einen oder zwei
   Elternteile prüfen.
4. **Anspruch nach Einkommensgrenze prüfen.** Zu versteuerndes Einkommen gegen
   die Grenze nach § 1 Abs. 8 BEEG stellen.
5. **Quellen prüfen.** Alle hinterlegten Werte mit Paragraph, URL und Stand
   anzeigen und gegen die BEEG-Seiten abgleichen.

## Nachfrage

Stand 06.12.2026 (aus dem Tool-Brief):

- Die offizielle Rechenlogik ist Open Source: **Elterngeldrechner des BMFSFJ**
  (Familienportal), umgesetzt vom DigitalService, TypeScript, Lizenz
  EUPL-1.2, <https://gitlab.opencode.de/digitalservicebund/digitaler-sozialstaat/elterngeldrechner/elterngeldrechner>
  (das frühere GitHub-Repository `digitalservicebund/elterngeldrechner` ist
  archiviert). Es ist ein Web-Widget, keine CLI, bietet kein `--json` und ist
  nicht als Bibliothek nutzbar.
- **mikelninh/elterngeld-mcp** (MIT, 1 Stern, 05/2026): ein MCP mit
  vereinfachter Engine. Es nimmt Netto direkt entgegen, verwendet eine
  Einkommensgrenze von 200.000 € statt 175.000 €, rechnet Brutto nicht nach
  Programmablaufplan zu Netto und hat keinen Monatsplaner.
- **GETTSIM** (Python, Forschung) ist keine CLI und für den Terminal-Alltag
  nicht ausgelegt.
- **Mehrwert dieser CLI:** offline und scriptbar, `--json` für Agenten,
  Rechenweg mit Paragraph je Schritt, Brutto-zu-Netto wie der offizielle
  Rechner (gegen 900 Referenzfälle des offiziellen Codes getestet), Planer und
  Quellen mit Stand.

## Datenquelle

- **BEEG §§ 1–6 und 27** von gesetze-im-internet.de, abgerufen 06.12.2026;
  Snapshots unter `scratch/ref/beeg/` (nur lesend, nicht im Repo).
- **Offizieller Elterngeldrechner** (EUPL-1.2), Quellcode unter
  `scratch/ref/official/`: unter anderem `egr-calculation.ts`,
  `brutto-netto-rechner/*`, `Sozialabgaben/*`, `Ersatzrate.ts`,
  `basis-eg-algorithmus.ts`, `plus-eg-algorithmus.ts`, `Geschwisterbonus.ts`,
  `Mehrlingszuschlag.ts`, `Werbekostenpauschale.ts`, der Lohnsteuer-
  Programmablaufplan 2024/2025/2026 und die `monatsplaner`-Spezifikationen.
- **Golden-Referenzfälle** unter `tests/fixtures/golden/`: 500 Fälle für
  `netto`, 400 Fälle für `berechne`, erzeugt mit dem offiziellen Code für
  synthetische Eingaben. Sie sind der verbindliche Maßstab (Cent genau).
- **UX-Spezifikation** in `docs/UX.md` mit Beispielsitzungen und Fixtures
  unter `tests/fixtures/ux/`.

## Geltungsbereich v1

- Geburten vom **01.04.2025 bis 31.10.2027** (aktuelles Recht).
- Einkommensgrenze **175.000 €** zu versteuerndes Einkommen nach § 1 Abs. 8
  BEEG (beide Eltern zusammen beziehungsweise Alleinerziehende).
- Lohnsteuerjahr = Geburtsjahr − 1; Programmablaufplan 2024, 2025 oder 2026.
- Erwerbsarten vor der Geburt: `nein`, `mit-sozi`, `ohne-sozi`, `minijob`.
- Geburten vor dem 01.04.2025 und ab dem 01.11.2027 werden mit Exit 2 und
  einer Erklärung abgelehnt (anderes Recht beziehungsweise noch nicht
  beschlossene Reform).
- Selbständigkeit und Mischeinkommen sind nicht Teil von v1; das Werkzeug
  verweist mit Exit 2 ehrlich auf den offiziellen Rechner
  <https://www.familienportal.de>.

## Grenzen und Nicht-Ziele

- **Inoffiziell:** nicht vom BMFSFJ, nicht vom DigitalService; verbindlich
  entscheidet immer die zuständige Elterngeldstelle.
- **Keine Beratung:** die Ausgabe ist eine unverbindliche Berechnung, keine
  Steuer- oder Rechtsberatung.
- **Offline:** nur `quellen --pruefen` liest BEEG-Seiten per GET; alle anderen
  Befehle benötigen kein Netz. Es gibt keinen Login, keine Schreibaktion und
  keine Speicherung von Sitzungen oder Personendaten.
- **Live-Test nur lesend:** die echten Seiten werden höchstens lesend geprüft;
  Fixtures und Logs enthalten keine echten Personendaten.
- **Keine Prognose:** keine Reform ab 01.11.2027, kein anderes Bundesland-
  oder Landesrecht, keine Selbständigen- und Mischeinkommen.
- **Keine Konfigurationsdateien:** nur die dokumentierten Umgebungsvariablen.

## Abnahmekriterien

- `python3 tests/harness/ux_check.py . --spec-only` endet mit Exit 0.
- Jede Sitzung aus `docs/UX.md` hat mindestens einen Akzeptanztest in
  `tests/acceptance/test_ux_sessions.py`.
- Die Golden-Tests unter `tests/acceptance/test_golden_*.py` bleiben
  unverändert und müssen nach dem Bau Cent genau grün sein.
- `tests/acceptance/test_fehlerpfade.py` prüft die Netzfehler von
  `quellen --pruefen` (404, 410, 302, falscher Inhaltstyp, Netzfehler).
- `tests/acceptance/test_json_position.py` prüft `--json` vor und nach jedem
  Unterkommando, auch im TTY.
- `tests/acceptance/test_ungueltige_werte.py` prüft feste Wertebereiche und
  Formate auf Exit 2 mit erlaubten Werten.
- `tests/acceptance/test_netto_option.py` prüft, dass `berechne --netto` mit
  der Ausgabe von `netto` dieselben Monate und denselben Basisbetrag liefert
  wie `berechne BRUTTO`.
