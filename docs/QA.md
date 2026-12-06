# Pflicht-QA elterngeld-cli

- Datum: 2026-12-06
- Prüf-Commit: `542e15a` (`docs(ux): UX-Gate-Bericht`)
- Prüfer: separater QA-Lauf (nicht der Entwickler); Fehler wurden nur belegt, nicht im Code behoben.
- Installation: `pipx install <lokaler Repo-Pfad>` nach `./scratch/pipx` (Protokoll `scratch/qa/pipx-install.log`), Aufruf ausschließlich über `PATH=$PWD/scratch/pipx/bin:$PATH`. Version `elterngeld 0.1.0`.
- Referenzen: BEEG-Texte `scratch/ref/beeg/*.txt`, offizieller TypeScript-Rechner `scratch/ref/official/` (nur lesend).

## Ergebnis auf einen Blick

| Kategorie | OK | gesamt |
| --- | --- | --- |
| Installation und Version | 2 | 2 |
| README-Schnellstart im Pseudo-Terminal | 4 | 4 |
| `quellen --pruefen` (Fake-Server und live) | 2 | 2 |
| Bedienbarkeit (`--help`, Fehler, Disclaimer) | 7 | 7 |
| Semantische Prüfungen (eigene Rechnungen) | 50 | 53 |
| **Gesamt** | **65** | **68** |

Offene FAILs: 3 (siehe unten und `scratch/QA-FAILS.md`). Die 1014 Tests der
Projekt-Suite (`scratch/venv/bin/pytest -q`) bleiben grün; die drei Befunde
liegen außerhalb der bestehenden Testabdeckung.

## 1. Installation

| Prüfung | Befehl | Erwartet | Ergebnis | Beleg (gekürzt) |
| --- | --- | --- | --- | --- |
| pipx-Installation | `pipx install <Repo>` in `./scratch/pipx` | `elterngeld` im PATH | OK | Protokoll: `installed package elterngeld-cli 0.1.0` |
| Version | `elterngeld --version` | `0.1.0`, Exit 0 | OK | `elterngeld 0.1.0`, rc=0 |

## 2. README-Schnellstart (Pseudo-Terminal, `script -qec`)

Die `pipx install git+https://github.com/smlfg/elterngeld-cli`-Zeile wurde
bewusst nicht ausgeführt (Repo ist lokal); stattdessen wurde das
Installationsprotokoll geprüft.

| Prüfung | Befehl | Erwartet | Ergebnis | Beleg (gekürzt) |
| --- | --- | --- | --- | --- |
| Basisrechnung | `elterngeld berechne 3000 --geburt 2026-03-10` | 1.274,65 €, Disclaimer | OK | `Basiselterngeld: 1.274,65 € je Monat`, rc=0 |
| Planer | `elterngeld planer --a basis:1-12 --b basis:13-14` | 14 Basis, 28 Plus, 8 Bonus | OK | `Basis-Kontingent: 14 Monate …`, rc=0 |
| Plus/Teilzeit | `elterngeld berechne 2500 --geburt 2025-04-17 --steuerklasse IV --plan plus:1-10 --teilzeit 8-9:3657.24` | Plus-Monate, Min. 150 € | OK | LM 8/9 `150,00 € (Mindestbetrag …)`, rc=0 |
| Quellen live | `elterngeld quellen --pruefen` | alle Werte bestätigt | OK | 16× `bestätigt`, rc=0 |

`quellen --pruefen` gegen den Fake-Server (`tests/harness/fake_server.py`, Routen
aus `ux-routes`) lieferte ebenfalls 16× `bestätigt` und ausschließlich GET auf
`/beeg/__1.html`, `/beeg/__2.html`, `/beeg/__2a.html`, `/beeg/__4a.html`,
`/beeg/__4b.html` (rc=0).

## 3. Semantische Prüfungen

Eigene, unabhängige Rechnungen aus den Gesetzestexten (`scratch/ref/beeg/`) mit
Python/Berechnung, verglichen mit der CLI. Grundlage: § 2 BEEG, WKP 102,50 €
(1230/12) für Geburten ab 2025; `ek = Bemessungsnetto − WKP`.

### 3a. Handrechnungen aus dem Gesetz

| Prüfung | Eingabe (Netto) | ek nach WKP | Ersatzrate § 2 Abs. 2 | Basis erwartet | Basis CLI | Plus CLI |
| --- | --- | --- | --- | --- | --- | --- |
| 100 %-Grenze | 442,50 | 340,00 | 1,000 | 340,00 | 340,00 | 170,00 |
| 100 %-Grenze +1 Cent | 442,51 | 340,01 | 0,999 | 339,67 | 339,67 | 169,84 |
| 67 %-Plateau | 1200,00 | 1097,50 | 0,670 | 735,33 | 735,33 | 367,67 |
| 65 %-Bereich | 1500,00 | 1397,50 | 0,650 | 908,38 | 908,38 | 454,19 |
| Mindestbetrag § 2 Abs. 4 | 350,00 | 247,50 | 1,000 | 300,00 | 300,00 | 150,00 |
| Höchstbetrag § 2 Abs. 1 | 2872,50 | 2770,00 | 0,650 | 1800,00 | 1800,00 | 900,00 |

Grenzen aus dem Text hergeleitet: 100 % bei `ek ≤ 340 €`, 67 % bei
`1000 € ≤ ek ≤ 1200 €`, 65 % ab `ek ≥ 1240 €` (je 2 € unter 1000 € +0,1
Prozentpunkt bzw. über 1200 € −0,1 Prozentpunkt, auf Promille gerundet).

| Prüfung | Erwartet | Ergebnis | Beleg |
| --- | --- | --- | --- |
| Geschwisterbonus 10 % (Basis) | 973,38 + 97,34 = 1070,72 | OK | CLI `geschwisterbonus=97.34`, `betrag=1070.72` |
| Geschwisterbonus min. 75 € | 735,33 + 75,00 = 810,33 | OK | CLI `betrag=810.33` |
| Geschwisterbonus Plus min. 37,50 € | 367,67 + 37,50 = 405,17 | OK | CLI `betrag=405.17` |
| Mehrlingszuschlag Basis 300 € | 735,33 + 300 = 1035,33 | OK | CLI `mehrlingszuschlag=300.00` |
| Mehrlingszuschlag Plus 150 € | 367,67 + 150 = 517,67 | OK | CLI `mehrlingszuschlag=150.00` |
| Partnerschaftsbonus ohne Teilzeit | Exit 2, Hinweis § 4b | OK | Meldung nennt § 4b BEEG und `--teilzeit` |
| Mutterschaft 8 Wochen | LM 1–2 ohne Betrag, LM 3 voll | OK | LM1=0, LM2=0, LM3=1274,65 |
| Einkommensgrenze § 1 Abs. 8 | 175000 ja, 175001 nein | OK | `anspruch=true` / `false` |

### 3b. Abgleich mit dem offiziellen Code

Sechs Fälle aus `Testfaelle_alte_Routine3.xlsx`, die
`plus-eg-algorithmus-fit-tests.spec.ts` prüft (Zwischenergebnis Elterngeld,
Ersatzrate, Elterngeld Plus ohne Erwerbstätigkeit). Da der offizielle Fall mit
Geburt 2017 und WKP 83,33 € rechnet, wurde das gleiche ek unter der aktuellen
WKP 102,50 € eingespeist (`--netto ek + 102,50`, Geburt 2026-06-01).

| Testfall | erwartet Basis | CLI Basis | erwartet Rate | CLI Rate | erwartet Plus | CLI Plus |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 892,68 | 892,68 | 0,65 | 0,65 | 446,34 | 446,34 |
| 2 | 300,00 | 300,00 | 1,00 | 1,00 | 150,00 | 150,00 |
| 4 | 617,34 | 617,34 | 0,77 | 0,77 | 308,67 | 308,67 |
| 5 | 300,00 | 300,00 | 1,00 | 1,00 | 150,00 | 150,00 |
| 6 | 300,00 | 300,00 | 1,00 | 1,00 | 150,00 | 150,00 |
| 21 | 1800,00 | 1800,00 | 0,65 | 0,65 | 900,00 | 900,00 |

### 3c. Plausibilität, Geltungsbereich und Fehlerpfade

| Prüfung | Erwartet | Ergebnis | Beleg |
| --- | --- | --- | --- |
| Brutto 500…6000 € steigend | Netto und Basis nie fallend, Rate nie steigend, Basis ≤ 1800 | OK | Netto 500→3622,67; Basis 385,97→1800; Rate 0,97→0,65 |
| Geburt 2025-03-31 | Exit 2 | OK | rc=2 |
| Geburt 2025-04-01 / 2027-10-31 | Exit 0 | OK | rc=0 / rc=0 |
| Geburt 2027-11-01 | Exit 2 | OK | rc=2 |
| `--erwerb selbstaendig` / `misch` | Exit 2 + familienportal.de | OK | Meldung nennt offiziellen Rechner |
| Steuerklasse VII | Exit 2 + erlaubte Werte | OK | `erlaubt sind I, II, III, IV, V, VI` |
| Faktor 1,5 | Exit 2 | OK | `erlaubt sind Werte von 0,7 bis 1,0` |
| Negatives Brutto | Exit 2 | OK | `Brutto muss eine Zahl >= 0 sein` |
| Plan `basis:0-3` / `basis:1-40` / Überschneidung | Exit 2 | OK | jeweils rc=2 mit Erklärung |
| Datum 2026-02-30 | Exit 2 | OK | `Format JJJJ-MM-TT` |
| 13 Basismonate ein Elternteil | Exit 2 | OK | `mehr als 12 Basis-Monate` |
| 15 Basismonate gesamt | Exit 2 | OK | `Kontingent wurde überschritten` |
| Bonus nur ein Elternteil | Exit 2 | OK | `Partnerschaftsbonus muss … parallel` |
| Bonus nur ein Monat | Exit 2 | OK | `nur einen Bonus-Monat` |
| Gültiger Plan 14 Basis | Exit 0 | OK | keine Regelverstöße |

### 3d. Rechenweg und Quellen

| Prüfung | Erwartet | Ergebnis | Beleg |
| --- | --- | --- | --- |
| Rechenweg 3000 € | Schritte ergeben 1274,65 € | OK | Bemessungsnetto 2063,50 − WKP 102,50 = 1961,00 × 0,65 |
| Quellen vollständig | jeder Wert mit Paragraph und Stand | OK | 16 Werte, 0 ohne Paragraph/Stand |
| Pflichtwerte | 67 %, 1800 €, 300 €, 175000 €, 1000/1200/2770 €, 10 %, 75 € | OK | alle vorhanden |

### 3e. JSON und TTY

| Prüfung | Erwartet | Ergebnis | Beleg |
| --- | --- | --- | --- |
| `--json` vor dem Unterkommando | genau ein Objekt | OK | `json.loads` erfolgreich |
| `--json` nach dem Unterkommando | genau ein Objekt | OK | `json.loads` erfolgreich |
| Pipe (kein TTY) ohne `--json` | JSON | OK | `json.loads` erfolgreich |
| TTY | deutscher Text, Disclaimer, kein Traceback | OK | enthält `1.274,65` und Disclaimer |

## 4. Bedienbarkeit

| Prüfung | Erwartet | Ergebnis | Beleg |
| --- | --- | --- | --- |
| `--help` global und je Unterkommando | Exit 0, verständlich | OK | 6× rc=0 |
| `--version` (auch `--json --version`) | Exit 0 | OK | `elterngeld 0.1.0` |
| Fehler im TTY | Meldung + nächster Schritt, Exit 2 | OK | `Fehler: … Nächster Schritt: …` |
| Disclaimer | am Ende jeder erfolgreichen Rechnung | OK | Standardtext vorhanden |

## 5. Abgleich mit offiziellem Rechner (Beispielrechnungen nebeneinander)

| Eingabe | Offizieller Code / BEEG | CLI | Bewertung |
| --- | --- | --- | --- |
| ek 340,00 € | Rate 1,000 → Basis 340,00 € | 340,00 € | gleich |
| ek 340,01 € | Rate 0,999 → Basis 339,67 € | Basis 339,67 €, JSON-Rate **1,0** | Basis gleich, Rate-Anzeige abweichend (FAIL) |
| ek 1097,50 € | Rate 0,670 → Basis 735,33 € | 735,33 € | gleich |
| ek 1397,50 € | Rate 0,650 → Basis 908,38 € | 908,38 € | gleich |
| Testfall 1 alte Routine | Basis 892,68 / Plus 446,34 | 892,68 / 446,34 | gleich |
| Testfall 4 alte Routine | Basis 617,34 / Rate 0,77 | 617,34 / 0,77 | gleich |

## 6. Offene FAILs

1. **`planer` ohne Plan im JSON-/Nicht-TTY-Modus liefert Exit 2 statt 0.**
   - Befehl: `elterngeld --json planer` (ebenso `elterngeld planer > datei`).
   - Erwartet laut `INTERFACE.md` und QA-Brief: nur Kontingent + Beispielaufruf, Exit 0.
   - Beobachtet: Exit 2, `verstoesse=["Mindestens ein Lebensmonat muss gewählt sein."]`.
   - Im TTY ist das Verhalten korrekt (Exit 0). Nur der maschinenlesbare Pfad weicht ab.
2. **`ersatzrate` im JSON ist auf Cent statt Promille gerundet.**
   - Befehl: `elterngeld berechne --netto 442.51 --geburt 2026-03-10 --json`.
   - ek = 340,01 € → offizielle Ersatzrate 0,999; JSON meldet `ersatzrate=1.0`,
     während `basisbetrag=339.67` nur mit 0,999 entsteht.
   - `bestimmte_ersatzrate` rechnet intern korrekt auf Promille; die Ausgabe
     rundet mit `auf_cent` auf zwei Nachkommastellen.
3. **Komma-Eingabe `3000,50` wird akzeptiert (Exit 0) statt mit Exit 2 abgelehnt.**
   - Befehl: `elterngeld berechne 3000,50 --geburt 2026-03-10`.
   - QA-Brief erwartet Exit 2 mit erlaubten Werten; die CLI wandelt Komma
     bewusst in einen Punkt und rechnet mit 3000,50 €.
   - Einordnung: möglicherweise gewollte deutsche Eingabehilfe; Entscheidung
     beim Maintainer, ob das Format strikt auf Punkt festgelegt wird.

## 7. Reproduktion

```bash
export PATH=$PWD/scratch/pipx/bin:$PATH
scratch/venv/bin/python scratch/qa/qa_semantik.py        # 50/53 OK
scratch/venv/bin/python scratch/qa/run_fake_quellen.py   # Fake-Server
scratch/venv/bin/pytest -q                               # 1014 passed
```

Vollständige Prüfliste: `scratch/qa/semantik-results.txt`.
