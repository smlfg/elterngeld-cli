# UX-Spec: elterngeld

Diese Spec beschreibt die wichtigsten Aufgaben eines Menschen mit `elterngeld`.
Alle Befehle sind so abtippbar, wie sie im Terminal eingegeben werden. Das Tool
rechnet offline nach dem BEEG; ein Login gibt es nicht, und es werden keine
Daten geschrieben. Netz wird nur bei `elterngeld quellen --pruefen` gelesen.
Beispielwerte sind synthetisch, Namen und Adressen kommen nicht vor.

## Meta

Der Befehl `elterngeld` landet nach der Installation im PATH.
`ELTERNGELD_BASE_URL` überschreibt die Basis-URL nur für
`quellen --pruefen` (Fake-Server, Standard
`https://www.gesetze-im-internet.de`). `ELTERNGELD_HEUTE` setzt das heutige
Datum für deterministische Tests; ohne die Variable gilt das echte Datum.

```ux-meta
{"tool": "elterngeld",
 "install": "pipx install git+https://github.com/smlfg/elterngeld-cli",
 "base_url_env": "ELTERNGELD_BASE_URL",
 "env": {"ELTERNGELD_HEUTE": "2026-12-06"}}
```

## Sitzungen

Jede Sitzung ist eine Nutzer-Aufgabe. `$` ist ein Befehl, `>` eine Eingabe,
`<` eine erwartete Ausgabe und `!` der erwartete Exit-Code. Die Installation
wird von der Harness durch eine lokale Installation in ein frisches venv
ersetzt.

### Basiselterngeld für 3.000 € Brutto berechnen

`berechne` nimmt das durchschnittliche Bruttomonatseinkommen der zwölf Monate
vor der Geburt positional. Ohne `--plan` wird Basiselterngeld für die
Lebensmonate 1–12 berechnet. Voreingestellt sind Steuerklasse I, ein Kind
(Kinderfreibetrag 1), keine Kirchensteuer und Erwerb vor der Geburt
sozialversicherungspflichtig (`mit-sozi`). Der Betrag 1.274,65 € ist aus dem
Golden-Fall Brutto 3.000 €, Geburt 2026, Lohnsteuerjahr 2025 belegt
(`tests/fixtures/golden/ergebnis.json`, Array-Index 228: Basisbetrag 1.274,65 €).

```ux-session
$ pipx install git+https://github.com/smlfg/elterngeld-cli
$ elterngeld berechne 3000 --geburt 2026-03-10
< Basiselterngeld: 1.274,65 € je Monat
< Lebensmonate 1–12: Basiselterngeld
< Summe: 15.295,80 €
< Unverbindliche Berechnung; verbindlich entscheidet die zuständige Elterngeldstelle.
! exit 0
```

### Monatsplaner mit Partnermonaten und Plus/Teilzeit

Der Planer zeigt das verfügbare Kontingent, den verplanten Anteil, die
Restmonate und eine Tabelle Lebensmonat × Elternteil. Zwei Elternteile mit
mindestens zwei Monaten beim zweiten Elternteil schöpfen die Partnermonate aus
(§ 4 Abs. 3 BEEG): 14 Basismonate, 28 Plusmonate, 8 Bonuspunkte. Die
anschließende Rechnung zeigt Elterngeld Plus mit Teilzeit-Einkommen nach der
Geburt; in Lebensmonat 8 liegt das Teilzeit-Einkommen über dem Einkommen vor
der Geburt, deshalb greift der Mindestbetrag von 150 € (§ 4a Abs. 2 BEEG).
Der Plusbetrag 539,56 € und der Mindestbetrag 150,00 € sind aus dem
Golden-Fall Brutto 2.500 €, Geburt 2025-04-17, Steuerklasse IV, Plan Plus,
Teilzeit 8.–9. Lebensmonat belegt (Array-Index 53).

```ux-session
$ elterngeld planer --a basis:1-12 --b basis:13-14
< Basis-Kontingent: 14 Monate (12 + 2 Partnermonate)
< Verplant: 14 Monate, übrig: 0 Monate
< Keine Regelverstöße
! exit 0
$ elterngeld berechne 2500 --geburt 2025-04-17 --steuerklasse IV --plan plus:1-10 --teilzeit 8-9:3657.24
< Plusbetrag: 539,56 € je Monat
< Lebensmonat 8: 150,00 € (Mindestbetrag Elterngeld Plus)
< Unverbindliche Berechnung
! exit 0
```

### Quellen gegen das Gesetz prüfen

`quellen --pruefen` lädt die BEEG-Seiten über `ELTERNGELD_BASE_URL` und
vergleicht die Schlüsselsätze mit den hinterlegten Werten. Die Ausgabe nennt je
Wert „bestätigt“ oder „ABWEICHEND: Gesetz geändert? Bitte prüfen“. Die
Fake-Server-Routen und Fixtures stehen unten.

```ux-session
$ elterngeld quellen --pruefen
< § 2 BEEG: 67 Prozent – bestätigt
< § 2 BEEG: 1 800 Euro – bestätigt
< § 2 BEEG: 300 Euro – bestätigt
< § 1 Abs. 8 BEEG: 175 000 Euro – bestätigt
< Alle geprüften Werte bestätigt.
! exit 0
```

### Fehler: ungültige Steuerklasse

Ungültige Werte für eine feste Wertemenge beenden den Befehl mit Exit 2 und
nennen die erlaubten Werte sowie den nächsten Schritt. Es gibt keinen
Traceback und kein Ergebnis mit Exit 0.

```ux-session
$ elterngeld netto 3000 --geburt 2026-03-10 --steuerklasse VII
< Steuerklasse: erlaubt sind I, II, III, IV, V, VI
! exit 2
```

## Lesende Routen

`quellen --pruefen` liest die BEEG-Einzelnormen als HTML. `path` wird ohne
Querystring exakt verglichen. Die Antwortdateien liegen relativ zum Repo und
enthalten die geprüften Schlüsselsätze; Zeichensatz ist UTF-8.

```ux-routes
[{"method":"GET","path":"/beeg/__1.html","response":"tests/fixtures/ux/beeg_1.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/beeg/__2.html","response":"tests/fixtures/ux/beeg_2.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/beeg/__2a.html","response":"tests/fixtures/ux/beeg_2a.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/beeg/__4a.html","response":"tests/fixtures/ux/beeg_4a.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/beeg/__4b.html","response":"tests/fixtures/ux/beeg_4b.html","status":200,"content_type":"text/html; charset=utf-8"}]
```

## Formularschritte

Das Tool hat keine schreibende Aktion und damit keine Formularschritte. Bei
`quellen --pruefen` werden ausschließlich GET-Requests gelesen; bei allen
anderen Befehlen findet kein Netzwerkzugriff statt.
