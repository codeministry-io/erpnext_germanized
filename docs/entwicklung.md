# Entwicklung

Diese Seite beschreibt Aufbau, Einrichtung, Werkzeuge, Tests, Stil und CI. Wie ein Beitrag abläuft, steht in [CONTRIBUTING.md](../CONTRIBUTING.md), wie das Image aufgebaut ist, in [Architektur](architektur.md).

## Aufbau des Repositories

```text
erp-germany/                   Repository
├── apps.json                  Apps und ihre Release-Tags im Format von frappe_docker, Reihenfolge = Installation
├── Containerfile              Rezept des Images, aus frappe_docker v4.2.0 übernommen und angepasst
├── build.sh                   lokaler Build mit denselben Eingaben wie in der CI
├── image/                     Dateien, die das Image aus diesem Repository übernimmt
│   └── erp-germany-entrypoint.sh
│                              Startskript nach dem Entrypoint von frappe_docker, betreibt den Flow-Server
├── erp_germany/               Paket der App erp_germany (das Repository ist die App, siehe pyproject.toml):
│   │                          hooks.py, Arbeitsbereich, Seitenleiste, Eintrag in der Leiste (dock/), Blöcke
│   │                          (fixtures/), Bilder und Symbole (public/), translations/de.csv
│   ├── about.py, overview.py, image.py
│   │                          die beiden Blöcke und die Version des Images, ohne Frappe testbar
│   ├── about_block.py, overview_block.py
│   │                          die Endpunkte, die die Blöcke im Desk holen
│   ├── tax_ids.py, periods.py, identity_fields.py, identity_rules.py, legal_block.py, einvoice_seller.py
│   │                          Identität des Unternehmens ohne Frappe: Steuerkennzeichen nach ELSTER, Zeiträume,
│   │                          Felder am Unternehmen, Prüfungen, Pflichtangaben, Verkäufer in der E-Rechnung
│   ├── identity.py, einvoice.py
│   │                          Prüfung beim Speichern, Funktionen für andere Apps, Hook für die E-Rechnung
│   ├── numbering_rules.py, numbering.py
│   │                          Nummernkreise je Unternehmen, ohne und mit Frappe
│   ├── baseline_items.py, baseline.py
│   │                          Deutsche Grundeinstellungen: Punkte und geplante Änderungen, Vorschau und Anwenden
│   ├── erp_germany/doctype/
│   │                          das Modul ERP-Germany: Kindtabellen der Identität am Unternehmen, Einstellungen
│   │                          Nummernkreise, Grundeinstellungen
│   └── tests/site_checks.py, tests/site_identity.py, tests/site_numbering.py, tests/site_register.py,
│                              tests/site_baseline.py, tests/site_einvoice.py
│                              Prüfungen auf einer Site, die der Site-Test aufruft
├── erp_germany_tools/         Werkzeuge in Python, nur Standardbibliothek, python -m erp_germany_tools
│   ├── apps.py                apps.json lesen und gegen die Regeln des Images prüfen
│   ├── containerfile.py       Pins aus den Vorgaben der ARGs, das erste FROM mit Digest, ENTRYPOINT, Kopf und
│   │                          die Dateien des Containerfile lesen, die COPY und ADD ins Image bringen
│   ├── constraints.py         Abhängigkeiten von Frappe als Constraints für jedes uv pip install des Builds
│   ├── own_dependencies.py    Abhängigkeiten der Apps aus OWN_APPS für ihre eigene Schicht im Image
│   ├── node_modules.py        Node.js-Pakete einer Bench auf das kürzen, was nach dem Build noch geladen wird
│   ├── layers.py              was die eigenen Apps einer Bench hinzufügen, und welche Schichten zwei Images
│   │                          nicht teilen
│   ├── tags.py                Image-Tags aus Git-Ref, Commit und vorhandenen Releases, Prüfung der Release-Tags
│   ├── versions.py            neueste Releases auf GitHub nachsehen, Pins anheben und schreiben
│   ├── readme.py              Tabelle „Enthaltene Apps“ im README prüfen und ihre Versionen setzen
│   ├── distribution.py        Version der App erp_germany, ihr Bezug zu Release und Changelog
│   ├── summary.py             Zusammenfassung eines Builds für Workflow-Läufe und Release-Notes
│   ├── proposals.py           ältere Vorschläge des Workflows App versions, die ein neuer ablöst
│   └── __main__.py            Kommandozeile
├── tests/                     pytest-Tests der Werkzeuge und der App erp_germany ohne Frappe (test_app_*.py)
│   └── site/                  Site-Test des Images: compose.yaml und run.sh
├── examples/compose.yaml      Beispiel für docker compose
├── docs/                      Dokumentation
├── LICENSES/                  Lizenztext von frappe_docker (MIT) für das Containerfile
├── .github/workflows/         CI: Tests, Linters, Security, Image, Release, App versions
├── .github/actions/           Composite Action build-and-test, die beide Jobs des Workflows Image teilen
├── .github/dependabot.yml     wöchentliche Updates für GitHub Actions, Basis-Image, Compose-Dateien, pip und pre-commit
├── .github/ISSUE_TEMPLATE/    Vorlagen für Fehler und Wünsche, Verweise auf Discussions, Matrix und SECURITY.md
├── .github/PULL_REQUEST_TEMPLATE.md
│                              Vorlage für Pull Requests
├── .pre-commit-config.yaml    Hooks für pre-commit
├── pyproject.toml             Paketdaten der App erp_germany für pip und bench (setuptools)
├── ruff.toml, pytest.ini, .coveragerc
│                              Einstellungen für ruff, pytest und coverage, getrennt von pyproject.toml, damit
│                              eine Änderung an ihnen die Schicht der App im Image nicht neu baut
└── requirements-dev.txt       Entwicklungswerkzeuge, exakt gepinnt
```

Die Werkzeuge unter `erp_germany_tools/` kommen nicht ins Image. Sie prüfen das Rezept, leiten die Tags ab und heben Versionen an; ein eigenes Paket sind sie nicht, sie laufen aus dem Wurzelverzeichnis. Gebaut wird die App mit setuptools, denn dessen Installation im Modus „editable“, die `bench get-app` nimmt, macht nur das Paket `erp_germany` importierbar (über einen Finder für `package-dir`); flit_core legte das Wurzelverzeichnis in den Pfad, und `erp_germany_tools`, `tests` oder `docs` wären auf einer solchen Bench importierbare Namen. Der Site-Test prüft das auf der Bench, auf der `bench get-app` die App holt; er bewacht damit das Verhalten der Installation im Modus „editable“. `pyproject.toml` lässt setuptools deshalb nur bis zur Hauptversion zu, mit der dieser Beweis gelaufen ist (`>=77,<85`, zuletzt 84.2); eine neue Hauptversion kommt mit einem Pull Request, dessen Site-Test den Beweis wiederholt. Die App, also `pyproject.toml` und das Paket `erp_germany/`, kommt ins Image, siehe [Architektur](architektur.md#die-app-erp_germany); sie ist die einzige Frappe-App dieses Repositories und hängt nicht von den Werkzeugen ab.

## Einrichtung

Du brauchst Python 3.14, für Build und Site-Test zusätzlich Docker mit Buildx und dem Compose-Plugin sowie `jq` und `timeout`.

```bash
git clone https://github.com/<dein-konto>/erp-germany.git
cd erp-germany
python3.14 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install
```

`requirements-dev.txt` bringt coverage, pre-commit, pytest, pytest-cov, ruff und zizmor in festen Versionen, dieselben wie bei Steuerbote. Zur Laufzeit brauchen die Werkzeuge nur die Standardbibliothek. `pre-commit install` richtet die Hooks aus `.pre-commit-config.yaml` ein.

## Werkzeuge

Alle Befehle laufen im Wurzelverzeichnis des Repositories und lesen `apps.json`, `Containerfile` und `README.md` von dort. Bei jedem Problem enden sie mit dem Exit-Code 1 und einer Meldung.

| Befehl | Was er tut |
|---|---|
| `python -m erp_germany_tools validate` | prüft `apps.json` gegen die Regeln unten |
| `python -m erp_germany_tools tags --ref REF --sha SHA [--existing TAGS]` | gibt die Image-Tags eines Git-Refs aus, durch Kommas getrennt; `--existing` nimmt die Release-Tags des Repositories, wie `git tag -l 'v*'` sie ausgibt, damit bewegliche Tags nur vorwärts gehen, siehe [Versionierung](versionierung.md#image-tags) |
| `python -m erp_germany_tools release-check --ref REF` | prüft ein Release-Tag wie `refs/tags/v16.60.0-1` gegen das Tag von ERPNext in `apps.json` und lehnt es ab, solange eine App auf einen Branch zeigt, die App erp_germany nicht die Version des Releases trägt (`16.60.0.1`) oder `CHANGELOG.md` keinen Abschnitt `## [16.60.0-1]` hat |
| `python -m erp_germany_tools summary [--tags a,b]` | gibt Pins, Apps und Tags eines Builds als Markdown aus, für die Zusammenfassung eines Workflow-Laufs und die Release-Notes |
| `python -m erp_germany_tools check-versions` | stellt jedem Pin das neueste Release auf seiner Hauptversion gegenüber, einem Fork das neueste Release des Originals |
| `python -m erp_germany_tools bump [--write]` | zeigt, welche Pins sich anheben lassen; mit `--write` schreibt es `apps.json` und `FRAPPE_BRANCH` im `Containerfile`. Einen Fork lässt es stehen, einen Branch setzt es auf das neueste Release |
| `python -m erp_germany_tools readme --check` | prüft die Tabelle „Enthaltene Apps“ im README gegen die Pins und die Version der App erp_germany |
| `python -m erp_germany_tools readme --write` | setzt die Spalte Version dieser Tabelle auf die Pins und die Version der App erp_germany |
| `python -m erp_germany_tools prune-node-modules BENCH` | entfernt die Node.js-Pakete einer Bench, die nach dem Build niemand lädt; der Build ruft dasselbe als `python -m erp_germany_tools.node_modules BENCH` in den Stufen `core` und `own` auf, siehe [Architektur](architektur.md#nodejs-pakete-nach-dem-build) |
| `python -m erp_germany_tools.constraints PYPROJECT` | gibt die Abhängigkeiten aus `[project]` einer `pyproject.toml` aus, eine je Zeile, so wie sie dort stehen; läuft im Build in der Stufe `builder` mit der von Frappe, siehe [Architektur](architektur.md#appsjson-im-build) |
| `python -m erp_germany_tools.own_dependencies PYPROJECT...` | gibt die Abhängigkeiten aus `[project]` mehrerer `pyproject.toml` aus, sortiert und jede einmal, eine je Zeile, nichts, wenn keine etwas verlangt; eine leere Liste ist erlaubt, eine fehlende ein Fehler. Läuft im Build in der Stufe `own-requirements` mit der `pyproject.toml` jeder App aus `own.json`, siehe [Architektur](architektur.md#schichten-des-images) |
| `python -m erp_germany_tools split-apps --out DIR` | schreibt `apps.json` geteilt nach `DIR/core.json` (alle Apps außer denen aus `OWN_APPS`) und `DIR/own.json` (die aus `OWN_APPS`); läuft im Build in der Stufe `app-lists`, siehe [Architektur](architektur.md#schichten-des-images) |
| `python -m erp_germany_tools bench-delta BASE FULL OUT` | kopiert, was die Bench `FULL` gegenüber `BASE` hinzufügt oder ändert, nach `OUT/bench` und schreibt, was sie entfernt, nach `OUT/removed`; läuft im Build in den Stufen `own-deps` und `own` |
| `python -m erp_germany_tools layer-diff BEFORE AFTER --limit-mb N` | vergleicht die Schichten zweier Images im OCI-Layout, gibt sie als Tabelle aus und schlägt fehl, wenn das zweite mehr als `N` MB komprimierte Schichten braucht, die das erste nicht hat |
| `python -m erp_germany_tools pin-previous APP` | setzt den Pin einer App aus `OWN_APPS` in `apps.json` auf ihr vorheriges Release, für die Prüfung der Schichten in der CI |
| `python -m erp_germany_tools superseded-proposals --current N` | liest die offenen Pull Requests, wie `gh pr list --json number,headRefName,baseRefName,isCrossRepository` sie ausgibt, und gibt je Zeile die Nummer eines älteren Vorschlags des Workflows App versions aus, den der Pull Request `N` ablöst: offen, gegen `main`, aus einem Branch `update/apps-<JJJJMMTT>` dieses Repositories, nicht aus einem Fork |

`check-versions` und `bump` fragen die API von GitHub ab. Ohne Token lässt GitHub nur 60 Anfragen in der Stunde zu; ist die Umgebungsvariable `GITHUB_TOKEN` gesetzt, schicken die Werkzeuge das Token mit.

Regeln für `apps.json`, die `validate` prüft:

- ein JSON-Array aus Einträgen mit genau den Schlüsseln `url` und `branch`, nicht leer,
- `url` hat die Form `https://github.com/<owner>/<repo>`, ohne `/` am Ende und ohne `.git`,
- keine App doppelt,
- `branch` ist ein Release-Tag der Form `vX.Y.Z`, für einen Fork aus `FORKS` in `erp_germany_tools/apps.py` auch ein Tag der Form `vX.Y.Z-encircle360.N`: das Release des Originals, auf dem er aufsetzt, und ein Zähler des Forks,
- eine App in `INDEPENDENTLY_VERSIONED` darf vor ihrem ersten Release auf einen Branch zeigen, etwa `main`, damit ein Pull Request sie schon bauen und testen kann; `validate` nennt das als Hinweis, `release-check` lehnt ein Release damit ab, und `bump --write` setzt den Branch auf das erste Release,
- ein Fork und sein Original stehen nicht beide in `apps.json`,
- der erste Eintrag ist `https://github.com/frappe/erpnext`,
- jede App hat dieselbe Hauptversion wie Frappe, außer den Apps in `INDEPENDENTLY_VERSIONED` in `erp_germany_tools/apps.py`, Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote, Automatisierungsbote und Insights; ein Fork zählt mit der Hauptversion des Releases, auf dem er aufsetzt,
- die Apps in `OWN_APPS` in `erp_germany_tools/apps.py`, Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote und Automatisierungsbote, stehen nach allen anderen, denn das Image baut sie nach ihnen in eigene Schichten, siehe [Architektur](architektur.md#schichten-des-images).

Die Tabelle im README hat die Spalten `| App | Version | Zweck | Lizenz |`, zuerst eine Zeile für `[frappe](https://github.com/frappe/frappe)`, dann eine Zeile je App in der Reihenfolge von `apps.json` und zuletzt die Zeile der App `erp_germany`, die ihr Paket verlinkt und die Version aus `erp_germany/__init__.py` nennt. In der Spalte App steht ein Link mit dem Namen des Repositories, in der Spalte Version das Tag. Die Zeile eines Forks verlinkt in der Spalte Zweck zusätzlich das Original oder eine Seite darin, etwa den Pull Request mit der Korrektur. `readme --write` ändert nur die Spalte Version; Zweck und Lizenz werden von Hand gepflegt.

## Tests

```bash
pytest
```

`pytest` führt die Tests unter `tests/` aus und misst dabei die Abdeckung von `erp_germany_tools` und den Modulen der App `erp_germany`, die ohne Frappe laufen, Zeilen und Zweige. Unter 100 % schlägt der Lauf fehl (`--cov-fail-under=100` in `pyproject.toml`). Die Endpunkte der App, ihr Deinstallieren und `tests/site_checks.py` brauchen Frappe; sie prüft der Site-Test auf einer Site. Die Tests der App ohne Frappe (`tests/test_app_*.py`) prüfen die Blöcke mit ihren deutschen Texten, Verweisen und Farben, dass sie nichts von anderen Seiten laden, die Version des Images, Hooks, Arbeitsbereich, Seitenleiste, Eintrag in der Leiste, Symbole, Bilder und Übersetzungen. Die Tests brauchen kein Netz: Wo ein Werkzeug GitHub fragt, bekommt es im Test eine Funktion, die feste Antworten liefert. Weitere Tests prüfen das Repository selbst, etwa dass `apps.json` gültig ist, dass das erste `FROM` des `Containerfile` das Basis-Image per Digest pinnt und zu `PYTHON_VERSION` und `DEBIAN_BASE` passt dass die Hooks in `.pre-commit-config.yaml` dieselben Versionen von ruff und zizmor nennen wie `requirements-dev.txt`, dass alle Dateien von frappe_docker aus einem Release mit Prüfsumme kommen, dass `ENTRYPOINT` zuerst `entrypoint.sh` von frappe_docker und dann `erp-germany-entrypoint.sh` nennt und dass der Kopf des `Containerfile` und die Pfade des Workflows Image jede Datei nennen, die das Image mit `COPY` aus diesem Repository übernimmt.

## Testgetrieben arbeiten

1. **Rot:** Schreib zuerst einen Test, der ohne die Änderung fehlschlägt, und sieh ihn fehlschlagen.
2. **Grün:** Schreib die kleinste Änderung, die ihn bestehen lässt.
3. **Aufräumen:** Verbessere Namen und Struktur, während alle Tests grün bleiben.

Kein bestehender Test wird abgeschwächt, übersprungen oder gelöscht, um grün zu werden. Die Werkzeuge behalten 100 % Abdeckung. Testnamen beschreiben die Regel, die sie prüfen.

## Stil

- **ruff** mit der Konfiguration in `pyproject.toml`, wie bei Steuerbote: Einrückung mit Tabs, Zeilen bis 110 Zeichen, doppelte Anführungszeichen, Python 3.14 als Ziel. Regelgruppen F, E, W, I, UP, B, RUF, S, SIM, C4 und T20; ausgenommen sind E101 und W191 wegen der Tabs und E501, weil die Zeilenlänge der Formatierer setzt. In Tests ist `assert` erlaubt.
- **Nur die Standardbibliothek** zur Laufzeit, mit `pathlib`, `dataclasses` und Typangaben. Docstrings an öffentlichen Funktionen.
- **Shell:** `set -euo pipefail`, frei von Befunden von shellcheck, auch `image/erp-germany-entrypoint.sh`.
- **Containerfile:** frei von Befunden von hadolint. Wo das Original von frappe_docker eine Regel verletzt, steht die Ausnahme mit Begründung direkt an der Anweisung, damit sich das Rezept weiter Zeile für Zeile mit dem Original vergleichen lässt.
- **Englisch im Code**, auch in Kommentaren, Meldungen der Werkzeuge und Namen der Workflow-Schritte. Dokumentation, Issues und Pull Requests auf Deutsch.
- **Kommentare erklären das Warum**, nie das Was und nie die Geschichte einer Änderung.
- **pre-commit** führt ruff (`ruff check --fix` und `ruff format`), shellcheck und zizmor aus und prüft JSON und YAML, Leerzeichen am Zeilenende (außer in Markdown), den Zeilenumbruch am Dateiende und große Dateien. Die Lizenztexte bleiben unverändert.

## Lokaler Build und Site-Test

```bash
./build.sh                                   # builds erp-germany:local for linux/amd64
./build.sh --platform linux/arm64            # the same for linux/arm64, natively on an ARM machine
./tests/site/run.sh erp-germany:local
```

`build.sh` prüft zuerst `apps.json` mit `python3 -m erp_germany_tools validate` und baut dann mit `docker buildx build` und `VERSION` aus `git describe --tags --always --dirty`; `apps.json` liest der Build selbst aus dem Build-Kontext, siehe [Architektur](architektur.md#appsjson-im-build). Optionen: `--tag TAG` für einen anderen Namen, `--push` schiebt das Image in die Registry von `TAG`, statt es lokal zu laden, `--no-cache` baut jede Schicht neu, `--platform` wählt eine andere Plattform als `linux/amd64`. Auf einem Rechner der anderen Plattform baut Docker unter Emulation, und das dauert ein Vielfaches; für den Site-Test einer Plattform baut man am besten auf ihr.

`tests/site/run.sh IMAGE` prüft ein Image so, wie die CI es vor jeder Veröffentlichung tut:

1. Die Apps im Image entsprechen `apps.json`, jede aus dem gepinnten Tag gebaut; zuletzt kommt die App `erp_germany` in der Version aus `erp_germany/__init__.py`.
2. Ghostscript ist da, mit dem Profil `srgb.icc` für eu_einvoice.
3. Die Python-Pakete im Image vertragen sich: `pip check` in der Umgebung `env` der Bench findet keine Anforderung, die ein installiertes Paket verletzt. bench installiert die Pakete jeder App über die der Apps davor, so dass eine spätere App ein Paket verschieben kann, das eine frühere festlegt; gegen Frappe verhindern das die Constraints des Builds, siehe [Architektur](architektur.md#appsjson-im-build). Die Version von sqlglot, das Frappe und Insights beide auf die Reihe 30.22 festlegen, steht im Log.
4. MariaDB 11.8 und Redis starten aus `tests/site/compose.yaml`.
5. In einem Container des Images legt `bench new-site` die Site `test.localhost` mit allen Apps an, auch den optionalen banking, CRM und Automatisierungsbote, und `bench --site test.localhost list-apps` nennt jede davon. Ab Briefbote v0.3.0 prüft `briefbote.tests.optional_parts.check` mit `expected` wahr, dass die Site das Druckformat „Geschäftsbrief“ und seine Einträge im Menü hat, die Briefbote nur anlegt, wo erpnext_germany den Geschäftsbrief mitbringt. Mit Bankbote müssen der DocType Bank Statement und die Rolle `Bankbote` auf der Site stehen, `bankbote.api.ping` muss die Version des Tags aus `apps.json` nennen, und die Rolle muss genau die Rechte haben, die Bankbote ihr gibt: Read und Create auf Bank Statement aus der Definition des DocTypes, Read, Create und Submit auf Bank Transaction und Read auf Bank Account als Regeln in Custom DocPerm. Mit Automatisierungsbote muss die Site die App in der Version des Tags aus `apps.json` führen (Installed Application), und die sieben DocTypes, die vier Auswertungen (Script Reports) und das Druckformat Rule Sheet ihres Moduls, ihre Rollen `Automatisierungsbote` und `Automatisierungsbote Manager`, ihr Arbeitsbereich und das Feld `automation_decision` an Journal Entry, Payment Entry und Purchase Invoice müssen da sein. Mit Insights muss jede Arbeitsmappe, die eine App unter `<app>/<modul>/insights_workbook/<name>/<name>.json` mitbringt, etwa die Dashboards von ERPNext und HRMS, als Insights Workbook auf der Site stehen; eine, die sich nicht importieren lässt, landet bei Insights nur im Fehlerprotokoll.
6. Die App `erp_germany` zeigt ihren Arbeitsbereich: `erp_germany.tests.site_checks.run` prüft auf der Site den Arbeitsbereich „ERP-Germany“ mit seinen beiden Blöcken, die Seitenleiste, den Eintrag in der Leiste von ERPNext und dass jedes ihrer Symbole in einem Sprite des Desks steht; die Blöcke zeigen auf Englisch und Deutsch die Version aus dem Label `org.opencontainers.image.version` des Images ohne `v`, die Apps der Site, die Arbeitsbereiche der installierten Boten und alle Verweise, und ihre Endpunkte nehmen nur GET an, dazu QUERY, das Frappe ab v16.63.0 jedem Endpunkt mit GET hinzufügt. Ein Benutzer des Desks mit einer Rolle ohne weitere Rechte darf den Arbeitsbereich öffnen und beide Blöcke sehen, aber weder einen Block noch den Arbeitsbereich ändern. Dasselbe gilt nach zwei `bench migrate`. Später liefert nginx die beiden Bilder der App unter `/assets/erp_germany/images/`, gleich denen in `docs/bilder/`.
   Danach prüft `erp_germany.tests.site_identity.run` die Identität des Unternehmens: Die Felder und Kindtabellen stehen am Unternehmen, die privaten auf Berechtigungsstufe 1 mit Lese- und Schreibrechten für Accounts Manager und System Manager, die Registerfelder sind die von erpnext_germany mit der Registerart GsR; an zwei Beispielunternehmen bekommen Steuernummern beim Speichern ihre Form für ELSTER und ihr Bundesland, überschneidende Amtszeiten, zwei Steuernummern eines Finanzamts, eine falsche USt-IdNr., eine Steuernummer eines anderen Bundeslands und ein unzulässiger Bezirk werden abgelehnt, die Funktionen aus [Schnittstellen](schnittstellen.md#identität-des-unternehmens) geben an festen Stichtagen Geschäftsführung, Registrierungen, Besteuerung (unbekannt als `None`, auch die Zeilen eines Zeitraums), Organe, Gesellschafter und Betriebsstätten eines Zeitraums mit den Rechten der Funktionen für einen Tag und die eigene Bezeichnung eines Organs, die die Pflichtangaben nicht drucken; `record_tax_regime` hält auf einer offenen Zeile, die am Tag beginnt, auf Zeilen je Kalenderjahr und als Widerruf (nicht angehakt über angehakt) fest, gibt die geänderten Strecken zurück und schreibt den Grund als Kommentar ans Unternehmen, ändert bei derselben Tatsache nichts, lehnt Tage ohne Zeile (auch ein offenes Ende hinter der letzten Jahreszeile), einen Aufruf ohne Angabe und ein Unternehmen, das sich nicht speichern lässt, mit ihrem Code ab, ohne im letzten Fall etwas halb zu schreiben oder die Arbeit des Aufrufers in derselben Transaktion zu verlieren, und verlangt das Recht, das Unternehmen zu ändern, außer mit `ignore_permissions=True`; die Zeile „VAT ID“ geht `tax_id` mit einer Steuernummer vor, für jeden Benutzer, in den Pflichtangaben und anstelle einer USt-IdNr., die eu_einvoice geschrieben hat, ohne eine weggelassene hinzuzufügen; vor ihrem ersten Tag gibt es keine USt-IdNr., auch wenn `tax_id` dieselbe Nummer hält; und zwei verschiedene USt-IdNrn. in `tax_id` und einer Zeile lehnen das Speichern ab; `describe()` nennt Schnittstelle, Funktionen, dass die Felder da sind und das Feld `first_day_derived` unter `row_fields`, und `ensure_identity_schema()` lässt sich wiederholt rufen; die Antworten mit Zeilen tragen „Erster Tag abgeleitet“, die Deutschen Grundeinstellungen nennen jede solche Zeile ohne Namen, und Entfernen des Hakens oder ein geänderter erster Tag lassen ihn verschwinden und die Pflichtangaben auf Deutsch zurück, auch mit einer GmbH als persönlich haftender Gesellschafterin, und lehnen einen leeren Stichtag ab. Jede Regel, die ERPNext für `Company` mitbringt, steht nach der Installation unverändert in den eigenen Regeln der Site, dazu nur die Regeln auf Stufe 1. Jeder Benutzer des Desks mit einer Rolle, der ERPNext das Lesen von `Company` erlaubt, darf das Beispielunternehmen weiter lesen; ein Benutzer mit Sales User bekommt für Gesellschafter, Betriebsstätten und Registrierungen eine Verweigerung statt einer leeren Antwort, über Listen-, Berichts- und Wertabfragen auf die Kindtabellen nichts davon und die vollständigen Pflichtangaben; mit `ignore_permissions=True` bekommt Servercode die Werte; ein Accounts Manager bekommt sie über das Dokument `Company` und die Funktionen, und was ihm die Listen-, Berichts- und Wertabfragen auf die Kindtabellen geben, gibt der Schritt aus, ohne es zu verlangen (bisher nur die Namen der Zeilen). In ein Dokument von drafthorse schreibt der Hook der E-Rechnung Steuernummer (BT-32), Registereintrag (BT-30) und Pflichtangaben (BT-33). `erp_germany.tests.site_numbering.run` prüft die Nummernkreise: `DOCPREFIX` ergibt das Präfix des Unternehmens oder sein Kürzel; eine eingeschaltete Zeile der Einstellungen legt ihre Regel an und benennt Buchungssätze zweier Unternehmen mit je eigenem Präfix und Zähler; eine eigene Regel mit Bedingung benennt die Umbuchungen und bleibt beim Speichern unberührt, eine ohne Bedingung verhindert das Speichern mit ihrem Namen; ein berichtigter Beleg heißt nach dem ursprünglichen mit `-1`; der gelöschte letzte Entwurf gibt seine Nummer zurück, ein älterer und ein stornierter nicht; ausgeschaltet nummeriert die Belegart wieder nach ERPNext; das Speichern legt den Zähler der Kundennummern hinter der höchsten vergebenen an, ein Kunde bekommt die nächste, „Zähler ausrichten“ geht nicht zurück, und abgeschaltet zeigen Verknüpfungen wieder die ID.
7. gunicorn, der Standardbefehl des Images, beantwortet `/api/method/ping` mit `pong` und liefert die Anmeldeseite als HTML.
8. Der Flow-Server von Frappe läuft neben gunicorn, siehe [Betrieb](betrieb.md#flow-server): PID 1 des Backends ist `erp-germany-entrypoint.sh`, `bench flow-server status` meldet den laufenden Flow-Server mit der Site, und `common_site_config.json` nennt `flow_server_manager: supervisor`. Nach einem `kill -KILL` des Flow-Servers startet ihn das Skript wieder. Ein Platzhalter an der Stelle von `env/bin/flow`, der mit Status 3 und dann 4 endet, und zwei verwaiste Prozesse, die so enden, lassen gunicorn weiterlaufen, und es bleiben keine Zombies. Ein Worker (`bench worker`) mit dem Volume `flow-server` meldet den Flow-Server ebenfalls, `frappe.flow.daemon.lifecycle.healthy` erreicht ihn über den Socket, und das Löschen einer unbekannten Sitzung als die Site (`_delete_server_session`) zeigt, dass er ihr Geheimnis annimmt. `bench migrate` in einem anderen Container läuft durch, ohne den Flow-Server zu melden oder zu ersetzen. `docker stop` beendet das Backend mit Status 0, und nach dem Start läuft der Flow-Server wieder. Mit `ERP_GERMANY_FLOW_SERVER=off` ist gunicorn PID 1, und kein Flow-Server läuft. Den Chat selbst prüft der Test nicht, er braucht einen Anbieter von Sprachmodellen.
9. Der Socket.IO-Server, `node apps/frappe/socketio.js`, startet mit den Node.js-Paketen, die nach dem Build übrig sind, und beantwortet den Handshake von Engine.IO.
10. Jede `<app>/realtime/handlers.js` im Image lädt mit `node`. Socket.IO lädt sie erst bei einer angemeldeten Verbindung und warnt bei einem Fehler nur.
11. nginx vor dem Backend beantwortet den Ping ebenfalls, liefert die Assets aus und leitet `/socket.io/` an den Socket.IO-Server weiter. Mit Insights stehen dessen Inseln `insights.dashboard.island.js` und `insights.chart.island.js`, in denen Desk die Dashboards und Diagramme von Insights zeigt, in `assets.json`, und nginx liefert sie aus; der Build von Insights überspringt sie ohne Fehler, wenn er die Werkzeuge von Frappe für Inseln nicht findet.
12. nginx liefert jede Bibliothek, die die gebauten Assets unter `assets/<app>/node_modules` nennen, und jedes Verzeichnis, das sie dort nennen, liegt im Image, etwa `ace-builds/src-noconflict/` für den Code-Editor.
13. nginx liefert jedes Icon und Logo unter `/assets`, das die Hooks der Apps nennen (`app_include_icons`, `add_to_apps_screen`).
14. Ein eigenes Website Theme lässt sich speichern: Frappe übersetzt sein SCSS mit `node generate_bootstrap_theme.js`, und nginx liefert das Ergebnis als `text/css` aus.
15. Ausdrucke, wie Benutzer sie bekommen (`tests/site/site_test_printouts.py`): `steuerbote.tests.e2e.seed.run`, `briefbote.tests.print_documents.run` und, wo die installierte Version sie hat, die Nachweise von Briefbote für Verkauf, Mahnwesen, Zahlungseingang, Einkauf, Zahlungsavis, Waren und Geschäftsbriefe (`print_documents_sales`, `_dunning`, `_payment`, `_purchase`, `_remittance`, `_goods`, `_letters`) schreiben die Belege der Nachweise beider Apps. Dann lädt ein angemeldeter Benutzer über nginx eine Ausgangsrechnung im Standard-Druckformat von ERPNext und je einen Beleg jedes Druckformats von Briefbote und Steuerbote als PDF herunter, mit wkhtmltopdf und mit Chromium, so wie die Druckansicht (`frappe.utils.print_format.download_pdf`, mit den Hooks der Apps, etwa der E-Rechnung von eu_einvoice); jede Antwort muss ein PDF sein, und ein Beleg von Briefbote oder Steuerbote muss mit beiden Generatoren gleich viele Seiten haben, wie beide Apps es zusagen. Dafür läuft nginx zusätzlich als Dienst `site` unter dem Namen der Site auf Port 80, so wie eine Site im Betrieb erreichbar ist: Frappe gibt wkhtmltopdf die Adresse der Anfrage, und von ihr lädt wkhtmltopdf für Kopf und Fuß das Druck-Stylesheet. Die Formate von Briefbote druckt der Test zusätzlich direkt: Jedes PDF muss den Namen des Belegs enthalten und alle Schriften einbetten, in Inter, wo die Einstellungen die eingebettete Schrift wählen. In den PDFs von Chromium misst er die Abstände zwischen aufeinanderfolgenden Ziffern: Jeder muss der Breite entsprechen, die die Schrift der ersten Ziffer in dieser Größe gibt, auf 0,5 % genau, mit Inter wie mit der Schrift des Systems (Nimbus Sans). Ziffern werden nicht unterschnitten, ein größerer Unterschied heißt, dass Chromium die Zeichen verschoben hat, etwa auf ganze Pixel. Alle Prüfungen laufen, rot wird der Schritt am Ende, mit der Liste der fehlgeschlagenen. Jedes Druckformat von Briefbote, dazu die Schlussrechnung RE-2026-0401 mit ihrer Anzahlung und der Geschäftsbrief GB-2026-0002 über drei Seiten, druckt er direkt mit beiden Generatoren, eine Proforma-Rechnung als die Kopie ihres Kundenauftrags, die ERPNext druckt (`document_of`), und verlangt gleich viele Seiten. Die Rechnungen aus dem Nachweis von Briefbote, deren Ende nahe am Seitenende liegt (ab v0.2.1), druckt er direkt mit beiden Generatoren unter den Einstellungen ihres Falls und verlangt gleich viele Seiten; bekannte Abweichungen einer gepinnten Version stehen mit ihren genauen Seitenzahlen in `KNOWN_PAGE_DIFFERENCES` und werden genau so verlangt, mit den Wörtern der letzten Seite von wkhtmltopdf im Log. Einen Entwurf aus dem Nachweis von Briefbote druckt er mit beiden Generatoren, wandelt ihn mit `_convert_pdf_to_pdfa` von eu_einvoice in PDF/A-3 und prüft, dass „ENTWURF“ danach auf den Seiten steht und quer über die Seite gemalt ist, mit Chromium auf jeder Seite, mit wkhtmltopdf auf der ersten; gemessen wird mit Band, Grauwert und Anteil aus dem Nachweis von Briefbote an der Seite, die Ghostscript rendert. Er läuft nach allen anderen Prüfungen der Site mit allen Apps, weil die Belege ihre Einrichtung abschließen.
16. Eine optionale App lässt sich wieder entfernen. Zuerst banking: `bench --site test.localhost uninstall-app banking --yes` entfernt die App, danach nennt `list-apps` sie nicht mehr, ihre neun DocTypes sind weg, `bench migrate` läuft durch, das Backend beantwortet den Ping und liefert die Anmeldeseite, und Bankbote (Ping mit der Version des Tags, Seite `reconciliation-workbench`) und Automatisierungsbote (alle seine Teile) sind unverändert da. Dann `bench --site test.localhost uninstall-app automatisierungsbote --yes`: Das entfernt Automatisierungsbote, danach nennt `list-apps` die App nicht mehr, ihre DocTypes, Auswertungen, Druckformate, Rollen, ihr Arbeitsbereich und die Felder `automation_decision` an Journal Entry, Payment Entry und Purchase Invoice sind weg, `bench migrate` läuft durch, und das Backend beantwortet den Ping und liefert die Anmeldeseite.
17. Die Registerfelder beim Entfernen und erneuten Installieren von erpnext_germany: `bench uninstall-app erpnext_germany` gibt die Felder an `erp_germany` zurück, mit den Werten und dem Registergericht als Text (`erp_germany.tests.site_register.after_removal`); nach `bench install-app erpnext_germany` steht ein als Text eingetragenes Gericht auf seinem Eintrag der Liste, eines ohne Treffer ist mit einem Kommentar geleert, und beide Unternehmen lassen sich speichern (`after_return`).
18. Die Deutschen Grundeinstellungen, weil sie Rechte und Einstellungen ändern, auf die die Schritte davor bauen: `erp_germany.tests.site_baseline.run` prüft, dass nach der Installation nichts davon angewendet ist und die Vorschau den Tag der Geschäftsjahre und die nicht vergebene Rolle nennt, dass Anwenden ohne Vorschau abgelehnt wird, wendet alle Punkte außer den abgeschalteten Einheitencodes an, findet danach kaufmännisches Runden, unveränderliches Hauptbuch, Geschäftsjahre für 2026 und 2027, die Zahlungsbedingungen, geschützte Anhänge und das Löschrecht für Buchungssätze nur bei der Rolle „Belege löschen“ mit Auswählen statt Lesen; ein Benutzer nur mit Accounts User darf nicht mehr löschen, mit beiden Rollen schon, mit der Rolle allein nicht lesen; die Rolle allein kann einen Entwurf nicht löschen, den sie nicht lesen darf, mit Accounts User schon, und ein Benutzer mit einer Benutzerberechtigung für ein Unternehmen löscht nur dessen Entwürfe, Servercode mit `ignore_permissions=True` in seiner Anfrage auch einen anderen; eine zweite Vorschau und ein zweiter Lauf ändern nichts mehr.
19. Zum Schluss die Angaben des Verkäufers in echten E-Rechnungen: `erp_germany.tests.site_einvoice.run` baut auf dem Testgerüst von eu_einvoice und den Stammdaten der Einrichtung von ERPNext eine vollständige Rechnung mit 19 % Umsatzsteuer (Steuerkonto, Kontakte von Verkäufer und Käufer, Anschriften mit Postleitzahl, Leitweg-ID, Bankkonto hinter der Zahlungsweise, Zahlungsbedingungen und die Lieferantennummer beim Käufer, BT-29, ohne die schon die Rechnung ohne die Angaben des Verkäufers BR-CO-26 verletzt) und lässt eu_einvoice sie in jedem Profil erzeugen. Die Schematron-Prüfung von eu_einvoice darf in keinem Profil eine verletzte Geschäftsregel melden, erst ohne, dann mit den Angaben des Verkäufers (Sitz, Registereintrag, Steuernummer in `tax_id`, USt-IdNr. als Zeile der steuerlichen Registrierungen); jedes XML trägt dann BT-30, BT-31 und BT-32, BT-33 nur in den Profilen, deren Schema es hat. Rechnungen der Kategorien K (innergemeinschaftliche Lieferung, an eine Lieferadresse in Österreich) und AE (Umkehr der Steuerschuld) tragen die USt-IdNr. des Verkäufers, eine Rechnung der Kategorie O trägt keine, und keine der drei verletzt eine Geschäftsregel, auch nicht BR-IC-02, BR-AE-02 oder BR-O-02.

Zum Schluss entfernt das Skript alle Container und Volumes. Nach 30 Minuten bricht es ab. Die Passwörter der Testsite stehen nur in `tests/site/compose.yaml` und gelten nur für diese Wegwerf-Site.

## CI

Ein Pull Request wird erst gemergt, wenn alle Jobs grün sind. Jeder Workflow liest den Inhalt des Repositories nur (`contents: read`); Rechte zum Schreiben bekommen einzelne Jobs, die sie brauchen. Alle Actions sind über den vollen Commit-SHA gepinnt, mit der Version als Kommentar, auch in der Composite Action unter `.github/actions/`.

| Workflow | Wann | Was er tut |
|---|---|---|
| Tests (`tests.yml`) | Pull Requests, Pushes auf `main`, von Hand | `ruff check`, `ruff format --check`, `pytest` mit 100 % Abdeckung, `python -m erp_germany_tools validate` und `python -m erp_germany_tools readme --check` |
| Linters (`linters.yml`) | Pull Requests, Pushes auf `main`, von Hand | pre-commit auf allen Dateien, darin shellcheck für `build.sh`, `image/erp-germany-entrypoint.sh` und `tests/site/run.sh`; hadolint auf dem `Containerfile`; zizmor auf den Workflows und den Konfigurationen von Dependabot und pre-commit |
| Security (`security.yml`) | Pull Requests, Pushes auf `main`, montags 04:17 UTC, von Hand | gitleaks über die ganze Git-Historie; `trivy config` über das Repository, wobei trivy nur das `Containerfile` erkennt und mit seinen Regeln für Dockerfiles prüft, Compose-Dateien und Workflows nicht (die Workflows prüft zizmor im Workflow Linters); wöchentlich und von Hand zusätzlich trivy über das veröffentlichte Image `latest`, je Plattform in einem eigenen Job und einer eigenen Kategorie von Code Scanning, `trivy-image-latest` für `linux/amd64` und `trivy-image-latest-arm64` für `linux/arm64`; hat `latest` kein Image für eine Plattform, wie die Releases bis 16.60.0-12 keines für `linux/arm64`, endet ihr Job mit einem Hinweis |
| Image (`build.yml`) | Pull Requests und Pushes auf `main`, die `Containerfile`, `apps.json`, `build.sh`, `erp_germany/`, `pyproject.toml`, `erp_germany_tools/`, `image/`, `tests/site/`, `LICENSES/`, `.github/actions/` oder den Workflow selbst ändern; von Hand; als Teil von Release | je Plattform ein Lauf der Composite Action `.github/actions/build-and-test`, die das Image baut, den Site-Test ausführt und das Image mit trivy scannt, `linux/amd64` auf `ubuntu-latest` und `linux/arm64` auf `ubuntu-26.04-arm`: „Build and test“ für Pull Requests, Läufe von Hand und Forks, mit Rechten nur zum Hochladen des Scans, für `linux/amd64` danach mit der Prüfung der Schichten (siehe unten); für Pushes auf `main` und von Release-Tags „Build, test and push“, der danach Image per Digest, Cache und SBOM je Plattform schreibt, und „Publish the image“, der beide Images als ein Index unter den Tags veröffentlicht und die Herkunftsangabe für den Index und beide Images schreibt, auf `main` mit den Tags `main` und `main-<sha7>` |
| Release (`release.yml`) | Push eines Tags `v*` | `release-check`, dann Image wie oben mit den Tags des Releases, danach das GitHub-Release mit Release-Notes und je einer SBOM für `linux/amd64` und `linux/arm64` |
| App versions (`versions.yml`) | montags 06:00 UTC, von Hand | hebt die Pins mit `bump --write` an und öffnet bei Änderungen einen Pull Request; danach schließt er die älteren Vorschläge aus Branches `update/apps-<JJJJMMTT>` und löscht ihre Branches, siehe [Versionierung](versionierung.md#release-prozess-für-maintainer) |

**Was einen Pull Request anhält und was nur berichtet.** Tests, Linters, gitleaks, der Scan der Konfiguration und im Workflow Image Build und Site-Test halten einen Pull Request an, wenn sie fehlschlagen. Die Scans der Images auf Schwachstellen, im Workflow Image bei jedem Build und wöchentlich für `latest`, jeweils je Plattform, sind Berichte: Ihre Befunde kommen aus Debian und den Apps und verschwinden mit einem neuen Build oder einem Update, deshalb halten sie kein Image an. Ihre Befunde landen in Code Scanning; bei Pull Requests aus Forks, die nichts hochladen dürfen, stehen sie im Log des Laufs.

**Veröffentlichen.** Nur Pushes veröffentlichen ein Image: Pushes auf `main` und Pushes von Release-Tags in `encircle360-oss/erp-germany`, mit dem `GITHUB_TOKEN` des Laufs. Pull Requests, Läufe von Hand und Forks bauen und testen nur, im Job „Build and test“, dessen Token außer dem Scan nichts schreiben darf. Der Job „Build, test and push“ baut das Image je Plattform nativ auf einem Runner dieser Plattform und nur einmal: Derselbe Build lädt es in die lokale Docker-Engine für Site-Test und Scan und schiebt es per Digest, noch ohne Tag, in die Registry. Ein zweiter Build für den Push könnte Schichten aus dem Cache nehmen, den ein gleichzeitiger Lauf inzwischen geschrieben hat, etwa das Release zum selben Stand. Nach dem Site-Test bestätigt ein Schritt, dass der Digest das getestete Image ist. Diese Builds nehmen nur die Stufe `debian-updates` nicht aus dem Cache: Sie listet die Updates, die Debian für die Pakete der Stufe `base` hat, darunter nginx und Chromium, und `backend` installiert sie in einer eigenen Schicht. Die Debian-Pakete sind damit auf dem Stand jeder Veröffentlichung, während `base`, die Bench und ihre Schichten aus dem Cache kommen, solange sich ihre Eingaben nicht ändern, siehe [Schichten des Images](architektur.md#schichten-des-images). Pull Requests lesen den ganzen Cache, den die letzte Veröffentlichung geschrieben hat. Erst wenn beide Plattformen bestanden haben, legt „Publish the image“ einen Index mit genau diesen beiden Digests unter den Tags an und prüft ihn. Scheitert eine Plattform, bekommt kein Tag ein neues Image. Die Caches des Builds, `ghcr.io/encircle360-oss/erp-germany:buildcache` für `linux/amd64` und `:buildcache-arm64` für `linux/arm64` in der Registry, lesen beide Jobs, schreiben darf sie nur „Build, test and push“. Die Herkunftsangabe nennt den Index und beide Images, denn `gh attestation verify` sucht sie unter dem Digest, auf den eine Referenz zeigt: unter dem des Index für ein Tag, unter dem eines Images für den Digest seiner Plattform. Die Scans landen je Plattform in eigenen Kategorien von Code Scanning (`trivy-image` und `trivy-image-arm64`). Herkunftsangabe und Code Scanning nutzt die CI nur in einem öffentlichen Repository; das prüft die Composite Action bei jedem Lauf.

**Prüfung der Schichten.** Ein Release, das nur eine App aus `OWN_APPS` ändert, darf nur kleine Schichten ändern. Der Job „Build and test“ für `linux/amd64` prüft das nach dem Site-Test: Er exportiert das gebaute Image im OCI-Layout, setzt Bankbote mit `pin-previous` auf das vorherige Release, baut das Image damit noch einmal aus demselben Cache und vergleicht beide mit `layer-diff`. Der Export baut die Stufe `own-requirements` neu (`--no-cache-filter own-requirements`), wie der zweite Build es wegen des anderen Pins ohnehin tut: Nur so findet BuildKit im zweiten Build die Stufe `own-deps` des ersten über den Inhalt der Liste wieder, statt sie neu zu bauen. Ohne das bekam ein Lauf ohne neuen Pin die Liste aus dem Cache der Registry, baute `own-deps` im zweiten Build neu und meldete eine neue Schicht von rund 60 MB, obwohl sich keine Abhängigkeit geändert hatte. Braucht das zweite mehr als `LAYER_LIMIT_MB` Megabyte komprimierter Schichten, die das erste nicht hat (derzeit 60), schlägt der Job fehl. Die Tabelle der Schichten steht in der Zusammenfassung des Laufs.

**Dependabot** schlägt jede Woche Updates vor (`.github/dependabot.yml`), jeweils frühestens sieben Tage nach ihrem Erscheinen: für die GitHub Actions der Workflows und der Composite Action unter `.github/actions/`, für das Basis-Image im ersten `FROM` des `Containerfile`, für die Images in `tests/site/compose.yaml` und `examples/compose.yaml` und für die Entwicklungswerkzeuge in `requirements-dev.txt` und `.pre-commit-config.yaml`. Weil das `FROM` das Basis-Image per Digest pinnt, kommen auch neue Builds desselben Tags als Update. Eine neue Minor- oder Hauptversion von Python schlägt Dependabot nicht vor, neue Hauptversionen von MariaDB und Redis ebenso wenig, und das Image dieses Repositories bleibt im Beispiel auf dem Tag `16`. Wechselt das Basis-Image auf eine andere Python-Version oder ein anderes Debian, gehören `PYTHON_VERSION` und `DEBIAN_BASE` von Hand dazu; bis beide passen, schlagen die Tests fehl. pip und pre-commit kommen in einem gemeinsamen Pull Request, damit ruff und zizmor an beiden Stellen gleichzeitig steigen.

## Pins und wo sie stehen

| Was | Wo |
|---|---|
| Apps | `apps.json`, Release-Tags |
| Frappe | `FRAPPE_BRANCH` im `Containerfile` |
| Basis-Image, Python, Debian | erstes `FROM` des `Containerfile` per Tag und Digest, dazu `PYTHON_VERSION` und `DEBIAN_BASE` |
| Node.js, wkhtmltopdf | `NODE_VERSION`, `WKHTMLTOPDF_VERSION` und `WKHTMLTOPDF_DISTRO` im `Containerfile`, dazu die SHA-256-Summen der Pakete von wkhtmltopdf in `WKHTMLTOPDF_SHA256_AMD64` und `WKHTMLTOPDF_SHA256_ARM64` |
| Dateien aus frappe_docker | Adressen mit `v4.2.0` und SHA-256-Summen im `Containerfile` |
| MariaDB, Redis | `tests/site/compose.yaml` und `examples/compose.yaml`, per Tag |
| GitHub Actions | in den Workflows und in `.github/actions/`, per Commit-SHA mit Version als Kommentar |
| Entwicklungswerkzeuge | `requirements-dev.txt` (`==`), Hooks in `.pre-commit-config.yaml` über `rev`, gitleaks mit Version und SHA-256 in `security.yml` |

Eine Version, die an mehreren Stellen steht, etwa ruff in `requirements-dev.txt` und `.pre-commit-config.yaml`, wird an allen Stellen gleichzeitig angehoben. Für ruff und zizmor prüft das ein Test, der fehlschlägt, solange die beiden Dateien verschiedene Versionen nennen. Mit `WKHTMLTOPDF_VERSION` oder `WKHTMLTOPDF_DISTRO` ändern sich auch beide Summen von wkhtmltopdf; solange eine nicht passt, bricht der Build der Plattform ab.

## Eine App hinzufügen oder entfernen

Hinzufügen:

1. **Prüfen**, ob die App passt: Releases als Tags `vX.Y.Z`, dieselbe Hauptversion wie Frappe, eine Lizenz, die eine Weitergabe im Image erlaubt, gepflegt und für ERPNext 16 freigegeben (`[tool.bench.frappe-dependencies]` in ihrer `pyproject.toml`).
2. **Test zuerst**, falls sich eine Regel ändert, etwa für eine App mit eigener Versionierung, die in `INDEPENDENTLY_VERSIONED` kommt.
3. **`apps.json`:** einen Eintrag mit `url` und `branch` an der Stelle, an der die App installiert werden soll, also nach den Apps, die sie voraussetzt, und vor den Apps aus `OWN_APPS`. Eine App, die oft Releases hat und in die kleinen Schichten soll, kommt nach `OWN_APPS` in `erp_germany_tools/apps.py` und ans Ende.
4. **README:** eine Zeile in der Tabelle „Enthaltene Apps“ an derselben Stelle, vor der Zeile von `erp_germany`, die immer die letzte ist, mit Zweck aus dem README der App und ihrer Lizenz. `python -m erp_germany_tools readme --check` muss grün sein.
5. **Beispiel und Dokumentation:** `--install-app` in `create-site` von [examples/compose.yaml](../examples/compose.yaml) und die Liste im Helm-Beispiel in [Betrieb](betrieb.md#auf-kubernetes) ergänzen, vor `erp_germany`, jeweils mit dem Namen, unter dem bench die App kennt (der Name aus ihrer `pyproject.toml`). Dazu ein Abschnitt in [Apps](apps.md) und ein Eintrag im [Changelog](../CHANGELOG.md). Eine optionale App, die nicht jede Site braucht, wie banking und Frappe CRM, installieren die Beispiele nicht: Sie nennen sie im Kommentar über dem Befehl von `create-site` und als auskommentierte Zeile im Helm-Beispiel, und ihr Abschnitt in [Apps](apps.md) sagt, wie man sie später installiert und dass Entfernen ihre Daten löscht. Der Site-Test installiert immer alle Apps des Images, die optionalen eingeschlossen.
6. **Lokal prüfen:** `python -m erp_germany_tools validate`, `./build.sh` und `./tests/site/run.sh erp-germany:local`.

Entfernen geht in umgekehrter Reihenfolge und ist für bestehende Sites ein Bruch: Eine Site, auf der die App installiert ist, lässt sich mit einem Image ohne die App nicht mehr migrieren. Der Changelog sagt deshalb, was Betreiber vorher tun, nämlich die App mit `bench --site <site> uninstall-app <app>` entfernen, solange das alte Image läuft. Das löscht die Daten der App, also vorher sichern.

## Commits

- Commit-Nachrichten sind englisch, ein Satz, klein geschrieben, im Imperativ, und vervollständigen den Satz „If applied, this commit will …“, etwa `add the site test` oder `pin the actions by digest`.
- Keine Ticket-Präfixe, keine Fußzeilen (Trailer).
- Branches heißen nach dem Thema. Auf `main` wird nicht direkt committet.
- Ein Thema pro Pull Request, die Dokumentation im selben Pull Request.
