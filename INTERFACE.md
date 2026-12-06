# Interface: elterngeld-cli

Verbindlicher Vertrag für `elterngeld`. Die Golden-Tests
(`tests/acceptance/helpers_golden.py`) sind die Referenz für alle Flags.

## Aufruf

```text
elterngeld [GLOBALE OPTIONEN] <unterkommando> [OPTIONEN]
```

Console-Script: `elterngeld`. Python-Einstieg:
`elterngeld_cli.cli.main(argv: list[str]) -> int`. `main` gibt den Exit-Code
zurück und ruft kein `sys.exit`; Text und JSON gehen nach stdout, Fehler nach
stderr. Das Modul ist zusätzlich als `python -m elterngeld_cli` ausführbar.

Unterkommandos: `netto`, `berechne`, `planer`, `anspruch`, `quellen`.

## Globale Optionen

| Option | Bedeutung |
| --- | --- |
| `--json` | Ausgabe als genau ein JSON-Objekt auf stdout. Vor und nach dem Unterkommando erlaubt. In Unterparsern mit `default=argparse.SUPPRESS`, damit der globale Wert nicht überschrieben wird. |
| `--version` | Version ausgeben, Exit 0. |
| `--help` | Hilfe ausgeben, Exit 0; auch `<unterkommando> --help`. |

Ohne `--json` gilt: Ist stdout ein Terminal (TTY), wird deutscher Text
ausgegeben; ist stdout kein Terminal (Pipe, Datei, Agent), wird JSON
ausgegeben. `--json` erzwingt JSON unabhängig vom TTY.

## Gemeinsame Optionen von `netto` und `berechne`

| Argument/Option | Werte | Vorgabe | Bedeutung |
| --- | --- | --- | --- |
| `BRUTTO` | Zahl ≥ 0 (positional, optional) | `0` | Durchschnittliches Bruttomonatseinkommen der zwölf Monate vor der Geburt. Entfällt bei `--netto`; fehlen beide, gilt 0. |
| `--netto N` | Zahl ≥ 0 | – | Bemessungsnetto direkt (Netto vor Abzug der Werbekostenpauschale). Nicht zusammen mit `BRUTTO`. |
| `--geburt JJJJ-MM-TT` | Datum | heute (`ELTERNGELD_HEUTE` nur für Tests) | Geburtsdatum; bestimmt Lohnsteuerjahr (Geburtsjahr − 1) und Geltungsbereich. |
| `--steuerklasse KLASSE` | `I`, `II`, `III`, `IV`, `V`, `VI` | `I` | Lohnsteuerklasse. |
| `--faktor F` | Zahl 0,7–1,0 | `1,0` | Splittingfaktor; nur zusammen mit `--steuerklasse IV`. |
| `--kirchensteuer` | Flag | aus | Kirchensteuer berücksichtigen. |
| `--kinderfreibetrag K` | Zahl ≥ 0 (üblich 0–2 in halben Schritten) | `0` | Kinderfreibetrag (ZKF) für Soli und Kirchensteuer. |
| `--erwerb ART` | `nein`, `mit-sozi`, `ohne-sozi`, `minijob`; zusätzlich erkannt, aber nicht unterstützt: `selbstaendig`, `misch` | `mit-sozi` | Erwerbsart vor der Geburt. `selbstaendig`/`misch` enden mit Exit 2 und Hinweis auf <https://www.familienportal.de>. |
| `--keine-gkv` | Flag | aus | Nicht gesetzlich krankenversichert; keine KV-/PV-Abzüge. |
| `--keine-grv` | Flag | aus | Nicht gesetzlich rentenversichert; keine RV-Abzüge. |

Bei fehlendem `--geburt` gilt das heutige Datum, und die Ausgabe enthält den
Hinweis `Annahme: Geburt heute`. `ELTERNGELD_HEUTE=JJJJ-MM-TT` setzt das Datum
nur für deterministische Tests.

Alle Beträge (`BRUTTO`, `--netto`, `--zve`, `--faktor`, `--kinderfreibetrag`,
`--teilzeit`-Brutto) akzeptieren Punkt **oder** Komma als Dezimaltrenner:
`3000.50` und `3000,50` sind derselbe Wert. Ein Punkt ist immer
Dezimaltrenner, Tausenderzeichen sind nicht vorgesehen — `3.000,50` endet mit
Exit 2 („Brutto muss eine Zahl >= 0 sein“).

## `netto`

```text
elterngeld netto [BRUTTO | --netto N] --geburt JJJJ-MM-TT \
  [--steuerklasse I|II|III|IV|V|VI] [--faktor F] [--kirchensteuer] \
  [--kinderfreibetrag K] [--erwerb nein|mit-sozi|ohne-sozi|minijob] \
  [--keine-gkv] [--keine-grv] [--json]
```

Berechnet Lohnsteuer nach dem Programmablaufplan des relevanten Jahres,
Solidaritätszuschlag, Kirchensteuer und Sozialabgaben; `netto` ist das
Bemessungsnetto vor Abzug der Werbekostenpauschale.

JSON-Schlüssel:

| Schlüssel | Inhalt |
| --- | --- |
| `netto` | Bemessungsnetto in Euro pro Monat, zwei Nachkommastellen. |
| `brutto` | Zugrunde gelegtes Brutto in Euro. |
| `abzuege` | Objekt mit `lohnsteuer`, `solidaritaetszuschlag`, `kirchensteuer` und `sozialabgaben` (Aufschlüsselung, soweit der offizielle Code sie hergibt). |
| `lohnsteuerjahr` | Verwendetes Lohnsteuerjahr (Geburtsjahr − 1). |
| `rechenweg` | Liste aus `{schritt, wert, quelle}`. |

## `berechne`

```text
elterngeld berechne [BRUTTO | --netto N] --geburt JJJJ-MM-TT \
  [--steuerklasse I|II|III|IV|V|VI] [--faktor F] [--kirchensteuer] \
  [--kinderfreibetrag K] [--erwerb nein|mit-sozi|ohne-sozi|minijob] \
  [--keine-gkv] [--keine-grv] \
  [--plan basis:1-12,plus:13-24,bonus:5-8] \
  [--teilzeit 5-11:1422.53,...] [--kinder N] \
  [--geschwister 2020-12-14,2023-05-01:behindert] [--mutterschaft 8|12] [--json]
```

| Option | Werte | Vorgabe | Bedeutung |
| --- | --- | --- | --- |
| `--plan PLAN` | `art:von-bis`, kommasepariert; `art` aus `basis`, `plus`, `bonus`; `von`/`bis` Lebensmonate | `basis:1-12` | Belegte Lebensmonate. Überschneidungen oder unzulässige Pläne enden mit Exit 2. |
| `--teilzeit LISTE` | `von-bis:brutto`, kommasepariert | – | Teilzeit-Einkommen nach der Geburt je Monatsbereich. |
| `--kinder N` | ganze Zahl ≥ 1 | `1` | Kinderzahl (Mehrlingszuschlag ab dem zweiten Kind). |
| `--geschwister LISTE` | `JJJJ-MM-TT` oder `JJJJ-MM-TT:behindert`, kommasepariert | – | Geburtstage der Geschwisterkinder; `:behindert` für ein behindertes Kind. |
| `--mutterschaft WOCHEN` | `8` oder `12` | keine | Mutterschaftsleistung in Wochen. |

Ohne `--plan` werden Basiselterngeld-Lebensmonate 1–12 berechnet. Ein
Partnerschaftsbonus ohne passendes Teilzeit-Einkommen (offiziell
`hasPartnerBonusError`) endet mit Exit 2 und erklärt § 4b BEEG sowie die
nötige Änderung.

JSON-Schlüssel:

| Schlüssel | Inhalt |
| --- | --- |
| `basisbetrag` | Basiselterngeld je Monat (offiziell `elternGeldBasis`). |
| `plusbetrag` | Elterngeld Plus je Monat (offiziell `elternGeldKeineEtPlus`). |
| `bemessungsnetto` | Verwendetes Bemessungsnetto. |
| `ersatzrate` | Ersatzrate als Dezimalzahl, z. B. `0.67`. |
| `monate` | Nur belegte Lebensmonate: Liste aus `{lebensmonat, art, betrag, geschwisterbonus, mehrlingszuschlag}`. `art` ist `basis`, `plus` oder `bonus`; `betrag` enthält die Zuschläge; `geschwisterbonus` und `mehrlingszuschlag` weisen den darin enthaltenen Anteil aus. |
| `summe` | Summe der Monatsbeträge. |
| `rechenweg` | Liste aus `{schritt, wert, quelle}`. |
| `hinweise` | Liste von Hinweisen (z. B. Annahme Geburt heute). |
| `quellen` | Verwendete Quellen mit Paragraph und Stand. |
| `disclaimer` | Unverbindlichkeitshinweis. |

## `planer`

```text
elterngeld planer [--a PLAN] [--b PLAN] [--alleinerziehend] [--geburt D] [--json]
```

Prüft Pläne nach den offiziellen `monatsplaner`-Spezifikationen. `--a` und
`--b` nutzen das Planformat aus `berechne` (ein Elternteil beziehungsweise
zwei Elternteile). Ohne Plan werden nur Kontingent und ein Beispielaufruf
ausgegeben (Exit 0). Regelverstöße werden gesammelt und je Verstoß erklärt
(Exit 2).

Ausgabe (Text und JSON): verfügbares Kontingent (Basis 12 beziehungsweise 14
mit Partnermonaten, Plus doppelt, Bonus 0/4/8), verplant, übrig, Regelverstöße
und eine Tabelle Lebensmonat × Elternteil. JSON-Schlüssel: `kontingent`,
`verplant`, `uebrig`, `verstoesse`, `monate`.

## `anspruch`

```text
elterngeld anspruch --zve BETRAG [--zve-partner BETRAG] [--json]
```

Prüft die Einkommensgrenze nach § 1 Abs. 8 BEEG (175.000 €). `--zve` ist das
zu versteuernde Einkommen der berechtigten Person, `--zve-partner` optional
das der zweiten Person; bei zwei Personen wird die Summe gebildet.

JSON-Schlüssel: `anspruch` (bool), `zve`, `zve_partner`, `grenze`,
`rechenweg`. Text nennt „Anspruch: ja/nein“ und den Rechenweg.

## `quellen`

```text
elterngeld quellen [--pruefen] [--json]
```

Ohne `--pruefen` werden alle verwendeten Werte mit Paragraph, URL und Stand
ausgegeben (kein Netz). Mit `--pruefen` werden die BEEG-Seiten über
`ELTERNGELD_BASE_URL` geladen und die Schlüsselsätze geprüft; je Wert steht
„bestätigt“ oder „ABWEICHEND: Gesetz geändert? Bitte prüfen“.

JSON-Schlüssel: `werte` (Liste aus `{wert, paragraph, url, stand}`), mit
`--pruefen` zusätzlich `status` (`bestaetigt`/`abweichend`) und `meldung`.

Geprüfte Pfade (ohne Querystring, exakt): `/beeg/__1.html`,
`/beeg/__2.html`, `/beeg/__2a.html`, `/beeg/__4a.html`, `/beeg/__4b.html`.
Erwartet werden HTTP 200 und `text/html` (Charset darf abweichen); HTML-Tags
und geschützte Leerzeichen werden vor dem Vergleich normalisiert.

## Ausgabeformat

- **Text im TTY:** deutsche Zahlen (`1.274,65 €`), Rechenweg Schritt für
  Schritt, am Ende immer:
  `Unverbindliche Berechnung; verbindlich entscheidet die zuständige Elterngeldstelle. Inoffiziell, nicht vom BMFSFJ. Rechenlogik nach dem offiziellen Elterngeldrechner (EUPL-1.2).`
- **JSON:** genau ein Objekt auf stdout, Zahlen mit Punkt als Dezimaltrenner.
- **Fehler:** nach stderr; keine Tracebacks, auch nicht bei Strg+C oder EOF;
  jede Meldung nennt den nächsten Schritt.

## Exit-Codes

| Code | Bedeutung |
| --- | --- |
| `0` | Erfolg. |
| `1` | Quelle nicht gefunden, falscher Inhaltstyp, Redirect oder geprüfter Wert weicht ab; Meldung nennt den nächsten Schritt. |
| `2` | Aufruf- oder Eingabefehler (unbekanntes Unterkommando, ungültiger Wert, unzulässiger Plan); Meldung nennt die erlaubten Werte und den nächsten Schritt. |
| `3` | Netzwerkfehler oder Timeout (nach bis zu drei Versuchen). |

Ein Login-Exit-Code gibt es nicht: das Werkzeug hat keinen Login. Usage-Fehler
von `argparse` werden zentral abgefangen; mit `--json` erscheint auch dann
genau ein JSON-Objekt.

## Umgebungsvariablen

| Variable | Wirkung |
| --- | --- |
| `ELTERNGELD_BASE_URL` | Basis-URL nur für `quellen --pruefen`; Standard `https://www.gesetze-im-internet.de`. Für Fake-Server in Tests. |
| `ELTERNGELD_HEUTE` | Heutiges Datum als `JJJJ-MM-TT` nur für deterministische Tests; ohne die Variable gilt das echte Datum. |

## Konfigurations- und Zustandspfade

Es gibt keine Konfigurationsdatei, keinen Cache, keine Sitzung und keine
gespeicherten Zugangsdaten. Das Werkzeug schreibt nichts außer der Ausgabe auf
stdout/stderr. Es werden keine Personendaten erhoben oder protokolliert.
