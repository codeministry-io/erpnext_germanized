# Changelog

Alle nennenswerten Änderungen an ERP-Germany stehen in dieser Datei. Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionen dem Schema `v<ERPNext-Version>-<Revision>` aus [Versionierung](docs/versionierung.md). Ein Release bekommt einen Abschnitt `## [16.60.0-1] - JJJJ-MM-TT`; der Workflow Release übernimmt ihn in die Release-Notes.

## Unveröffentlicht

## [16.61.0-30] - 2026-12-27

### Geändert

- [Bankbote v0.15.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.15.0): An der App hat sich gegenüber v0.14.1 nichts geändert außer ihrer Versionsnummer in `bankbote/__init__.py` und den Entwicklungsabhängigkeiten des Testgerüsts für den Bankabgleich (`bankbote/tests/workbench_harness/`: playwright-core 1.65.2, vue 3.5.47). Die Neuerungen von v0.15.0 betreffen den Bankbote Connector, der nicht im Image ist: Qonto-Organisationen sind eine weitere Quelle für Konten mit IBAN, mit einer Prüfung der Salden entlang der abgeschlossenen Umsätze, und der Schlüssel `bankbote.earliest-date` nennt für alle Quellen das erste Buchungsdatum, das überhaupt geliefert wird. Das Image hebt die App trotzdem an, weil App und Connector eine Version und ein Tag teilen und `bankbote.api.ping` die Version nennt, zu der der Connector passt. Neue DocTypes, Felder oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#bankbote).
- Alles andere wie in 16.61.0-29: Frappe und ERPNext v16.61.0, HRMS v16.60.1, erpnext_germany v16.3.0, erpnext_datev v16.0.2, eu_einvoice v16.4.0, erpnext_pdf-on-submit v16.4.0, banking v16.8.0, Insights v3.51.0, CRM v16.5.0, Steuerbote v0.16.1, Briefbote v0.3.4 und Automatisierungsbote v0.11.3. Die Vorschläge von `bump`, Frappe auf `v16.67.1`, ERPNext auf `v16.64.0`, HRMS auf `v16.61.0`, erpnext_germany auf `v16.7.0`, erpnext_datev auf `v16.1.0`, Insights auf `v3.52.1` und CRM auf `v16.10.0` anzuheben, bleiben aus diesem Release heraus.
- Die App `erp_germany` trägt die Version `16.61.0.30`.
- Der Site-Test ist unverändert: Die neue Version von Bankbote bringt keinen DocType, keine Auswertung, kein Druckformat und keine Rolle mit (geprüft an `git diff` der Tags).
- Die Links zu Bankbote in README und [Apps](docs/apps.md), auch die des Bildes oben im README, zeigen auf das neue Tag. Der Hinweis zum Status im README nennt das Image `ghcr.io/encircle360-oss/erp-germany:16.61.0-30`.
- Der Workflow App versions schließt nach einem neuen Vorschlag die älteren, die noch offen sind, mit dem Kommentar „Überholt durch #…, den aktuellen Vorschlag.“ und löscht ihre Branches. Er schließt nur Pull Requests gegen `main` aus Branches `update/apps-<JJJJMMTT>` dieses Repositories; ohne neuen Vorschlag bleiben die älteren offen. Neu dafür ist der Befehl `superseded-proposals` von `python -m erp_germany_tools`, siehe [Entwicklung](docs/entwicklung.md#werkzeuge).

## [16.61.0-29] - 2026-12-11

### Hinzugefügt

- **ERP-Germany zeigt sich in ERPNext.** Die neue App `erp_germany` aus diesem Repository (Ordner `erp_germany/`, Apache-2.0) bringt den Arbeitsbereich „ERP-Germany“ mit einem Eintrag in der Leiste von ERPNext mit dem Logo des Projekts und einer Seitenleiste. Er zeigt das Gruppenbild der vier Boten, „Digitale Souveränität für deutsche Unternehmen.“, den Satz „Diese Installation läuft mit ERP-Germany, der Distribution von ERPNext für deutsche Unternehmen.“, die Version des Images, die Apps der Site mit ihren Versionen, Verweise auf die Arbeitsbereiche der installierten Boten und den Kasten „Über ERP-Germany“ mit Lizenz, Quelltext, Dokumentation, Fehler melden, Community (Matrix), Haftungsausschluss und encircle360.com. Die App hat keine DocTypes, Einstellungen oder geplanten Aufgaben; jeder Benutzer des Desks darf den Arbeitsbereich öffnen, ändern lässt sich über ihn nichts. Siehe [Apps](docs/apps.md#erp-germany).
- Image: Die Stufe `own` installiert die App aus dem Build-Kontext nach den eigenen Apps, und `backend` setzt die Umgebungsvariable `ERP_GERMANY_VERSION` auf die Version des Labels `org.opencontainers.image.version`, aus der die App die Version zeigt; ohne sie zeigt sie „unbekannt (läuft nicht aus einem Image von ERP-Germany)“. Siehe [Architektur](docs/architektur.md#die-app-erp_germany).
- Neue Sites aus [examples/compose.yaml](examples/compose.yaml) und dem Helm-Beispiel bekommen die App als letzte installiert. **Eine bestehende Site** bekommt sie nach dem Update mit `bench --site <site> install-app erp_germany` und `bench --site <site> migrate`, siehe [Betrieb](docs/betrieb.md#die-app-erp_germany-auf-einer-bestehenden-site).
- Die App trägt die Version des Releases in der Form von pip, `16.61.0.29` für `v16.61.0-29`. `release-check` lehnt ein Tag ab, dessen Release die App nicht trägt oder für das `CHANGELOG.md` keinen Abschnitt hat; `readme --check` und `readme --write` kennen die Zeile der App in der Tabelle „Enthaltene Apps“. Siehe [Versionierung](docs/versionierung.md#die-app-erp_germany).
- Site-Test: Er installiert die App mit allen anderen und prüft nach der Installation und nach zwei `bench migrate` Arbeitsbereich, Blöcke, Seitenleiste, Eintrag in der Leiste, Symbole, die Version des Images, die Verweise auf Englisch und Deutsch und die Rechte eines Benutzers des Desks; nginx liefert die Bilder der App aus.

### Geändert

- **Neuer Name: ERP-Germany.** Ab diesem Release heißen Projekt und Repository ERP-Germany ([encircle360-oss/erp-germany](https://github.com/encircle360-oss/erp-germany)), und das Image erscheint als `ghcr.io/encircle360-oss/erp-germany`, nur unter diesem Namen. Die Releases bis 16.61.0-28 sind unter ihrem bisherigen Namen erschienen, siehe ihre Abschnitte unten.
- Neben dem Namen bringt dieses Release die App `erp_germany` (siehe oben), die Korrekturen unter Behoben und neue Versionen von Steuerbote, Briefbote, Bankbote und Automatisierungsbote.
- [Steuerbote v0.16.1](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.16.1): Mit Frappe 16.63 und neuer bricht das Speichern einer Umsatzsteuer-Voranmeldung oder Zusammenfassenden Meldung mit Zeilen zu Belegen, einer Körperschaftsteuererklärung und eines Jahresabschlusses nicht mehr mit einem Fehler ab; das Image mit Frappe v16.61.0 war davon nicht betroffen. In den Ausdrucken bricht kein Wort mehr mitten im Wort, wenn es nicht in seine Spalte passt, und mit dem PDF-Generator PlutoPrint stehen Kopf und Fuß wieder im Rand der Seite. Fehlt dem Server die ERiC-Dokumentation, druckt der Ausdruck der Jahresmeldungen nur Regel und Bedingung. Der Block „Über Steuerbote“ verlinkt auch die Community auf Matrix. Neue DocTypes, Felder oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#steuerbote).
- [Briefbote v0.3.4](https://github.com/encircle360-oss/briefbote/releases/tag/v0.3.4): Der Block „Über Briefbote“ im Arbeitsbereich „Geschäftspost“ verlinkt auch die Community auf Matrix; der Link erscheint auf keinem Ausdruck. Kein Druckformat, kein Feld und kein Verhalten der Ausdrucke ist geändert. Einzelheiten in [Apps](docs/apps.md#briefbote).
- [Bankbote v0.14.1](https://github.com/encircle360-oss/bankbote/releases/tag/v0.14.1): Der Kasten „Über Bankbote“ verlinkt auch die Community auf Matrix. Das README sagt, was der Bankabgleich zusammen mit Automatisierungsbote tut: Bankbote allein gleicht nichts von selbst ab, mit Automatisierungsbote zeigt die Seite die Vorschläge seiner Regeln, die eine Person bestätigt oder ablehnt. Neue DocTypes, Felder oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.11.3](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.11.3), weiter optional und von den Beispielen nicht installiert: Der Kasten „Über Automatisierungsbote“ verlinkt auch die Community auf Matrix, und das README sagt, wo die App ein Sprachmodell fragt und was dessen Antwort in Schranken hält. Neue DocTypes, Felder oder Hooks kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Alles andere wie in 16.61.0-28: Frappe und ERPNext v16.61.0, HRMS v16.60.1, erpnext_germany v16.3.0, erpnext_datev v16.0.2, eu_einvoice v16.4.0, erpnext_pdf-on-submit v16.4.0, banking v16.8.0, Insights v3.51.0 und CRM v16.5.0. Die Vorschläge von `bump`, Frappe auf `v16.65.0`, ERPNext auf `v16.63.0`, HRMS auf `v16.60.3`, erpnext_germany auf `v16.4.0`, erpnext_datev auf `v16.1.0`, Insights auf `v3.51.2` und CRM auf `v16.8.0` anzuheben, bleiben aus diesem Release heraus.
- Der Site-Test prüft die vier Apps wie bisher: Ihre neuen Versionen bringen keinen DocType, keine Auswertung, kein Druckformat und keine Rolle mit (geprüft an `git diff` der Tags).
- Image: Das Label `org.opencontainers.image.title` ist `ERP-Germany`, `source`, `url` und `documentation` zeigen auf das Repository unter seinem neuen Namen. Das Startskript heißt `/usr/local/bin/erp-germany-entrypoint.sh` (im Repository `image/erp-germany-entrypoint.sh`), und der Schalter für den Flow-Server heißt `ERP_GERMANY_FLOW_SERVER`, siehe [Betrieb](docs/betrieb.md#flow-server). Die SBOMs am GitHub-Release heißen `erp-germany-v<Version>-amd64.spdx.json` und `erp-germany-v<Version>-arm64.spdx.json`.
- Werkzeuge: Das Python-Paket heißt `erp_germany_tools`, aufgerufen mit `python -m erp_germany_tools`. Die Workflows, `build.sh`, das `Containerfile` und die Dokumentation rufen es so auf. Die Builds schreiben und lesen den Cache unter `ghcr.io/encircle360-oss/erp-germany:buildcache` und `:buildcache-arm64`, der wöchentliche Scan prüft `ghcr.io/encircle360-oss/erp-germany:latest`, und `gh attestation verify` prüft dieses Release mit `--repo encircle360-oss/erp-germany`.
- Beispiel für docker compose: Image `ghcr.io/encircle360-oss/erp-germany:16`, Projektname `erp-germany`, die Volumes heißen damit etwa `erp-germany_sites`.
- Dokumentation, Vorlagen für Issues und Pull Requests, Skripte und Logo (`docs/bilder/erp-germany-logo.svg`) tragen den neuen Namen; die Apps im Image behalten ihre Namen. Der Hinweis zum Status im README nennt das Image `ghcr.io/encircle360-oss/erp-germany:16.61.0-29`. Die Links zu Steuerbote, Briefbote, Bankbote und Automatisierungsbote in README und [Apps](docs/apps.md), auch die der Bilder oben im README, zeigen auf die neuen Tags.
- README: Die Zeile unter dem Titel heißt jetzt „Digitale Souveränität für deutsche Unternehmen.“, darunter eine Zeile, was das Image enthält: Buchhaltung, Steuermeldungen an ELSTER, E-Rechnung und Bankabgleich, als fertiges Container-Image; unter den Sprunglinks steht ein Gruppenbild von Bankbote, Automatisierungsbote, Steuerbote und Briefbote (`docs/bilder/boten-team.svg`).
- README: Oben stehen jetzt ein Logo, Badges zu CI, Release, Lizenz und Image, Sprunglinks, darunter zur Tabelle der enthaltenen Apps, und eine Reihe mit Bildern aus Steuerbote, Briefbote und Bankbote, gepinnt auf die Tags im Image und mit erfundenen Beispieldaten.
- README und `ADOPTERS.md`: Der neue Abschnitt „Im Einsatz bei“ nennt, wer ERP-Germany einsetzt, mit Logo und Website; `ADOPTERS.md` beschreibt, wie man sich per Pull Request einträgt.

### Behoben

- Seit dem Umbenennen des Repositories hätten Pushes auf `main` und Release-Tags kein Image veröffentlicht: Die Workflows Image und Release prüften den alten Namen des Repositories. Sie prüfen jetzt `encircle360-oss/erp-germany`.
- Ein Build ohne Cache brach auf beiden Plattformen im Site-Test ab: Beim Installieren von ERPNext (`holidays~=0.87`) holte bench holidays 0.110, das `python-dateutil>=4` verlangt, und hob python-dateutil auf 4.0.0, obwohl Frappe `python-dateutil~=2.9.0.post0` und botocore `<3.0.0` verlangen; `pip check` meldete beides. bench installiert jede App mit einem eigenen `uv pip install`, das die Anforderungen von Frappe nicht sieht. Die Stufe `builder` schreibt deshalb die Abhängigkeiten aus der `pyproject.toml` von Frappe zum Tag `FRAPPE_BRANCH` als Constraints und nennt sie in `UV_CONSTRAINT` (`python -m erp_germany_tools.constraints`); jedes `uv pip install` von `bench init` und `bench get-app` hält sich daran, und holidays bleibt bei 0.109. Die Constraints folgen dem Pin von Frappe und kommen nicht ins Image, siehe [Architektur](docs/architektur.md#appsjson-im-build).

## [16.61.0-28] - 2026-12-03

### Geändert

- [Steuerbote v0.16.0](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.16.0): Die Tests laufen gegen die freigegebene ERiC-Dokumentation 45.2.6.0; die Voranmeldung 2027 bleibt vorläufig, weil das BMF-Schreiben mit den Vordruckmustern 2027 noch fehlt, kommt aber aus diesem Release. Die W-IdNr. in den Einstellungen Umsatzsteuer-Voranmeldung steht mit ihrem Unterscheidungsmerkmal (Feld von 11 auf 17 Zeichen, etwa `DE123456788-00001`), und jedes Jahr bekommt die Form, die es verlangt: die Voranmeldung ab 2027 die ganze Nummer, die Voranmeldung 2026 und die Jahresmeldungen die ersten elf Zeichen. `bench migrate` verlängert das Feld; vor der ersten Meldung für 2027 ergänzt man eine gespeicherte Nummer um das Unterscheidungsmerkmal. Neue DocTypes, Felder, Druckformate oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#steuerbote).
- [Bankbote v0.14.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.14.0): Das Aufnahmeformular im Bankabgleich nennt den Lieferanten unter seinem Feld mit Namen und Nummer; das README zeigt das Formular und eine Zahlung abzüglich Skonto nach dem Ende der Frist in Bildern. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.11.2](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.11.2), weiter optional und von den Beispielen nicht installiert: Der Kasten „Über Automatisierungsbote“ sagt nicht mehr, dass nichts in der App einsatzfähig sei, sondern wie der Haftungsausschluss des README, dass wer die App betreibt, für jede Buchung verantwortlich bleibt, die sie vorschlägt oder vornimmt. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Alles andere wie in 16.61.0-27: Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, Frappe auf `v16.62.2`, ERPNext auf `v16.62.0`, HRMS auf `v16.60.2`, erpnext_datev auf `v16.1.0` und CRM auf `v16.5.1` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei der Minor-Version von ERPNext, und dieses Release ändert nur die drei Apps).
- Der Site-Test ist unverändert: Die drei Versionen bringen keinen DocType, keine Auswertung, kein Druckformat und keine Rolle mit; Steuerbote verlängert nur das Feld der W-IdNr. (geprüft an `git diff` der Tags).
- Die Links zu den drei Apps zeigen auf die neuen Tags. Der Hinweis zum Status im README nennt das Image `16.61.0-28`.

### Behoben

- Dokumentation: [Apps](docs/apps.md#bankbote) sagte, Bankbote habe keine geplanten Aufgaben. Die App hat eine: Sie läuft stündlich, speichert Logos zwischen und tut nichts, solange kein Betreiber in den Abgleich-Einstellungen einen Dienst für Logos eingeschaltet hat. Gebucht wird weiter nur, wenn eine Person bestätigt.

## [16.61.0-27] - 2026-12-02

### Geändert

- [Bankbote v0.13.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.13.0): Der Bankabgleich bietet ein Skonto auch nach dem Ende seiner Frist an und nimmt es nur, wenn die Person bestätigt, dass die Gegenseite es annimmt; das Aufnahmeformular füllt den Lieferanten nach Belegen vor statt nach der Partei, die ERPNext vorschlägt, und Parteien heißen mit Namen und Nummer. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu; der Connector ist unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.11.1](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.11.1), weiter optional und von den Beispielen nicht installiert: Mit einem zweiten Modell vergleicht die Kontofrage die Anlage-Antwort so, wie die Regel sie bucht, und eine Antwort, die sich nicht lesen lässt, wird noch einmal gefragt. Neue DocTypes, Felder, Hooks oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Der Stand beider Apps folgt ihren READMEs an den neuen Tags: vor 1.0, der erste produktive Einsatz steht noch bevor. README, [Apps](docs/apps.md) und der Kommentar zu Automatisierungsbote in `examples/compose.yaml` sagen das jetzt mit dem, was ihre Tests abdecken; die Beispiele installieren Automatisierungsbote weiter nicht.
- Alles andere wie in 16.61.0-26: Steuerbote v0.15.6, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert: Keine der beiden Versionen bringt einen DocType, ein Feld, eine Auswertung, ein Druckformat oder eine Rolle mit (geprüft an `git diff` der Tags).
- Die Links zu den beiden Apps zeigen auf die neuen Tags. Der Hinweis zum Status im README nennt das Image `16.61.0-27`.

## [16.61.0-26] - 2026-12-02

### Geändert

- [Bankbote v0.12.1](https://github.com/encircle360-oss/bankbote/releases/tag/v0.12.1): Im Bankabgleich sind ein PDF und seine XML, zusammen abgelegt, ein Beleg, gleich unter welchem Namen die Site sie speichert; gepaart wird nach dem, was die Dateien sind (Verweis der E-Rechnung, Text des PDF, Namen beim Ablegen). Mit einem gewählten Kandidaten folgen Vorschau und Schaltfläche direkt darunter. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu; der Connector ist unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.11.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.11.0), weiter optional und von den Beispielen nicht installiert: Ein Beleg ohne Textebene wird zweimal aus seinen Seitenbildern gelesen, statt bei einer Person zu bleiben; Kleinbetragsrechnungen (§ 33 UStDV) ohne Empfänger, Nummer oder ausgewiesene Steuer werden als Vorschlag entworfen; ein Beleg eines inländischen Verkäufers ohne ausgewiesene Umsatzsteuer wird nicht mehr ohne Person entworfen; ein Beleg, der eine Zahlung verlangt, wird für eine Person gehalten; mit einem zweiten Modell sichert die Kontofrage wieder Belege, weil die Begründungen der Modelle nicht mehr zählen; die Einstellungen weisen einen handelnden Benutzer zurück, der die Konten seines Unternehmens nicht lesen kann. Neue DocTypes, Felder, Hooks oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Alles andere wie in 16.61.0-25: Steuerbote v0.15.6, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert: Keine der beiden Versionen bringt einen DocType, ein Feld, eine Auswertung, ein Druckformat oder eine Rolle mit (geprüft an `git diff` der Tags).
- Die Links zu den beiden Apps zeigen auf die neuen Tags. Der Hinweis zum Status im README nennt das Image `16.61.0-26`.

## [16.61.0-25] - 2026-12-02

### Geändert

- [Bankbote v0.12.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.12.0): Der Bankabgleich gewichtet, was gegen einen Kandidaten spricht (eine Nummer im Text, die zur Form der Rechnungsnummern passt, aber zu keiner Rechnung der Partei); bei gleichen offenen Rechnungen einer Partei entscheiden Text und Fälligkeit, nie das Alter; ein Steuerkonto, das keine Steuervorlage nutzt, ist ein Gegenkonto; eine Banktransaktion einer anderen Firma schaltet die Seite auf diese Firma um. Dazu Korrekturen der Belegaufnahme (Reverse Charge und innergemeinschaftlicher Erwerb mit Steuer, wählbares Buchungsdatum, erneutes Ablegen nach Stornierung, der von ERPNext gerechnete Satz in der Vorschau), Beträge im Zahlenformat der Person, ganze Steuersätze und beschriftete Datumsfilter, Bilder im README und im Connector eine einzige Uhr. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.10.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.10.0), weiter optional und von den Beispielen nicht installiert: ERPNext rechnet die Steuer des Belegentwurfs, der inländische Reverse Charge (§ 13b Abs. 2 UStG) ist ein eigener Steuerfall mit neuen Prüfungen, der Parameter „Satz des Reverse Charge“ von `documents.draft_invoice` entfällt, Seiten für Entscheidungen, Regeln und Auswertungen sind überarbeitet, Beschriftungen werden im Kontext ihres DocTypes übersetzt, ein Moduswechsel lässt erledigte Schattenentscheidungen in Ruhe, und Modelle ohne Eintrag in der Bibliothek bekommen Seitenbilder. Neue DocTypes, Felder, Hooks oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- [Steuerbote v0.15.6](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.6): Eine Voranmeldung mit widersprüchlichen Kennzahlen oder mit Steuer auf einem Konto ohne Platz ist nicht mehr „Bereit“ (neue Fehler und Prüfungen); nichts Strukturelles, kein neues Feld und keine neue Einstellung.
- Briefbote bleibt bei v0.3.3, erpnext_germany bei v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert: Keine der drei Versionen bringt einen DocType, ein Feld, eine Auswertung, ein Druckformat oder eine Rolle mit (geprüft an `git diff` der Tags).
- Die Links zu den drei Apps zeigen auf die neuen Tags. Der Hinweis zum Status im README nennt das Image `16.61.0-25`.

## [16.61.0-24] - 2026-12-01

### Geändert

- [Automatisierungsbote v0.9.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.9.0), weiter optional und von den Beispielen nicht installiert: Die Upload-Warteschlange von Frappe (Attachment Queue) ist eine Quelle des Pakets Belege, ein Beleg bekommt seine Firma aus dem Ordner oder der Standardfirma, ein PDF mit eingebetteter E-Rechnung wird ohne Modell als Daten gelesen, bei einem nicht erreichbaren Modellanbieter bleiben Belege nicht mehr liegen (Wiederholung, sichtbarer Wartezustand), Lesungen halten ihre Tokens fest, und die Engine liest auch Dateien, die eine andere Person hochgeladen hat. Neue DocTypes, Felder, Auswertungen, Druckformate oder Rollen kommen nicht dazu; neu sind Hooks an der Attachment Queue und ein Skript am Formular der Eingangsrechnung. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Alles andere wie in 16.61.0-23: Bankbote v0.11.0, Steuerbote v0.15.5, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert, denn v0.9.0 bringt keinen DocType, kein Feld, keine Auswertung, kein Druckformat und keine Rolle mit.
- Die Links zu Automatisierungsbote zeigen auf v0.9.0. Der Hinweis zum Status im README nennt das Image `16.61.0-24`.

## [16.61.0-23] - 2026-12-01

### Geändert

- **Kleine Updates für Releases der eigenen Apps.** Ein Release, das nur Steuerbote, Briefbote, Bankbote oder Automatisierungsbote ändert, ändert nur noch kleine Schichten des Images: Für Bankbote allein sind statt rund 1,38 GB nur noch 8,1 MB zu laden (`linux/amd64`). Die Bench kommt in zwei Teilen ins Image, Frappe, ERPNext und die übrigen Apps in einer großen Schicht aus der neuen Stufe `core`, was die eigenen Apps (`OWN_APPS` in `germanized/apps.py`) hinzufügen, in einer kleinen Schicht aus der Stufe `own`. Die Veröffentlichung baut nicht mehr die ganze Stufe `base` ohne Cache, sondern listet in der Stufe `debian-updates` die Updates von Debian und installiert sie in einer eigenen Schicht; die Debian-Pakete bleiben so aktuell wie bisher. `apps.json` kommt über einen Bind-Mount statt als Secret in den Build, `CACHE_BUST` entfällt. Neu sind die Befehle `split-apps`, `bench-delta`, `layer-diff` und `pin-previous` von `python -m germanized`, die Regel von `validate`, dass die eigenen Apps nach allen anderen stehen, und eine Prüfung im Workflow Image, die das Image mit Bankbote auf dem vorherigen Release ein zweites Mal baut und fehlschlägt, wenn es mehr als 60 MB neue Schichten braucht. Apps, Versionen, Pfade, Volumes, Entrypoint und Befehl bleiben gleich. Einzelheiten in [Architektur](docs/architektur.md#schichten-des-images).
- Keine Änderung an den Apps: Bankbote v0.11.0, Automatisierungsbote v0.8.0, Steuerbote v0.15.5, Briefbote v0.3.3 und erpnext_germany v16.3.0 wie in 16.61.0-22. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext). Weil sich der Aufbau des Images ändert, laden Knoten bei diesem Update einmal die große Schicht der neuen Stufe `core` (rund 1,4 GB); danach sind Updates der eigenen Apps klein.

## [16.61.0-22] - 2026-12-01

### Geändert

- [Bankbote v0.11.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.11.0): Der Bankabgleich zeigt Zeilen, Kandidaten und Formulare vollständig: eine einzeilige Kopfleiste, Bereiche bis zum Fuß des Fensters, Kandidaten in zwei Zeilen, ein überarbeitetes Aufnahmeformular. Dazu aus v0.10.1: Die Aufnahme eines Belegs bucht die Vorsteuer auch auf einem Kontenrahmen, dessen Sätze in Artikelsteuervorlagen (Item Tax Templates) stehen, und bucht nie eine Rechnung, deren Steuer nur null ist, weil kein Satz gewählt wurde. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu; der Connector ist unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.8.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.8.0), weiter optional und von den Beispielen nicht installiert: ein zweites Paket „Belege“ (Documents), das Dateien aus dem Eingangsordner ohne Modell und mit Modellschritten liest (mehrere Lesungen, ein zweites Modell, Konsens, Gegenprobe) und daraus den Entwurf einer Eingangsrechnung anlegt, den es nur bei einem sicheren Fall im Modus Automatisch bucht; ein Modell, das unter den Kandidaten einer Bankzeile wählt; der Modus Schatten, der nie ändert, was eine Person sieht oder was gebucht wird; Auswertung auch beim Anlegen eines Dokuments; die ändernden Methoden nehmen nur POST an. Die App legt das Feld `automation_decision` jetzt auch an der Eingangsrechnung an und bei Installation und Migration die Ordner „Incoming Documents“ und „To Clarify“ im Dateimanager; sie erklärt `pypdfium2==5.15.2` als Abhängigkeit, den Seitenrenderer, den das Image über Frappe schon mitbringt (Version und Lizenz im gebauten Image geprüft). Neue DocTypes, Auswertungen, Druckformate oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Alles andere wie in 16.61.0-21: Steuerbote v0.15.5, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test erwartet das Feld `automation_decision` jetzt auch an Purchase Invoice, nach der Installation und, dass es nach dem Entfernen der App weg ist; sonst ist er unverändert, denn die App bringt keinen neuen DocType, keine Auswertung, kein Druckformat und keine Rolle mit.
- Die Links zu Bankbote zeigen auf v0.11.0, die zu Automatisierungsbote auf v0.8.0. Der Hinweis zum Status im README nennt das Image `16.61.0-22`.

## [16.61.0-21] - 2026-12-01

### Geändert

- [Bankbote v0.10.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.10.0): Der Bankabgleich hat ein ruhigeres Layout, das beim Wechsel zwischen Banktransaktionen nicht springt: Zeilen der Liste in gleicher Höhe mit größerem Symbol, ein kompakter Kopf der Transaktion, Angaben in gleichbleibender Höhe mit gekürztem Text, Kandidaten in fester Gliederung, und die drei Bereiche lassen sich mit Maus und Tastatur in der Breite ändern; der Browser merkt sich die Breiten je Person. Dazu ein Werkzeug zur Entwicklung, das den Bankabgleich ohne Bench im Browser zeigt (`bankbote/tests/workbench_harness/`, mit eigener `package.json` für Entwicklungswerkzeuge); das Image installiert und bündelt es nicht. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu; der Connector ist unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- Alles andere wie in 16.61.0-20: Automatisierungsbote v0.7.0, Steuerbote v0.15.5, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert: Bankbote v0.10.0 bringt keinen DocType, keine Seite und keine Rolle mit, die der Test über seinen Namen prüft.
- Die Links zu Bankbote zeigen auf v0.10.0. Der Hinweis zum Status im README nennt das Image `16.61.0-21`.

## [16.61.0-20] - 2026-12-01

### Geändert

- [Bankbote v0.9.1](https://github.com/encircle360-oss/bankbote/releases/tag/v0.9.1), zwei Korrekturen: Der Hinweis zum Logo-Zwischenspeicher in den Abgleich-Einstellungen zeigt nach dem Speichern nicht mehr „Nicht erlaubt“, und wer den Logo-Anbieter leert, löscht damit auch den gespeicherten Schlüssel. Ein auf eine Banktransaktion gezogenes Dokument bleibt nicht mehr an der gebuchten Transaktion hängen: Noch nicht zugeordnete Dateien liegen unter `Home/Bankbote Capture/<Banktransaktion>`, und Aufnehmen, Anhängen und Entfernen gehen auch auf Sites, die angehängte Dateien schützen. Neue DocTypes, Felder, Seiten oder Rollen kommen nicht dazu; der Connector ist unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- Alles andere wie in 16.61.0-19: Automatisierungsbote v0.7.0, Steuerbote v0.15.5, Briefbote v0.3.3, erpnext_germany v16.3.0. Die Vorschläge von `bump`, CRM von `v16.5.0` auf `v16.5.1` und Frappe von `v16.61.0` auf `v16.62.0` anzuheben, bleiben aus diesem Release heraus (Frappe bleibt bei ERPNext).
- Der Site-Test ist unverändert: Bankbote v0.9.1 bringt keinen DocType, keine Seite und keine Rolle mit, die der Test über seinen Namen prüft.
- Die Links zu Bankbote zeigen auf v0.9.1. Der Hinweis zum Status im README nennt das Image `16.61.0-20`.

## [16.61.0-19] - 2026-12-01

### Geändert

- [Bankbote v0.9.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.9.0): Der Bankabgleich zeigt ein Symbol an jeder Banktransaktion, jedem Bankkonto und jedem Kandidaten (Marken, Behörden, Kategorien), nimmt ein auf eine Zeile gezogenes Dokument dort auf, kopiert die Werte einer Transaktion mit einem Klick, öffnet Verweise in einem neuen Tab, zeigt Rabatte und Zuschläge einer Zeile in der Datenansicht und zoomt PDFs richtig. Neu sind die Felder „Logo-Anbieter“ und „Schlüssel des Logo-Anbieters“ in den Abgleich-Einstellungen und ein stündlicher Hintergrundauftrag der App, der ohne eingeschalteten Anbieter nichts tut und beim Deinstallieren der App entfernt wird; ohne Anbieter macht die App keine Anfrage nach außen. Neue DocTypes, Seiten oder Rollen kommen nicht dazu. Der Connector ist seit v0.8.3 unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- erpnext_germany kommt wieder aus dem Release des Projekts, [v16.3.0](https://github.com/alyf-de/erpnext_germany/releases/tag/v16.3.0), statt aus dem Fork `encircle360-oss/erpnext_germany` (`v16.2.2-encircle360.5`). v16.3.0 enthält die Korrektur des geplanten Jobs der Prüfung der USt-IdNr. ([alyf-de/erpnext_germany#148](https://github.com/alyf-de/erpnext_germany/pull/148)) im Code des Forks unverändert. Dazu bringt es ein Feld Sprache an Geschäftsbrief und Geschäftsbriefvorlage, ein Texteditor-Feld für die Anschrift des Briefs, die Rückfrage vor dem Überschreiben durch die Vorlage und den GDPdU-Export aller Kunden und Lieferanten; neue Patches oder Custom Fields kommen nicht dazu. `apps.json`, die Zeile im README, der Hinweis zum Fork in `docs/apps.md`, `FORKS` in `germanized/apps.py` (jetzt leer), `docs/versionierung.md` und die Roadmap sind angepasst; wie ein künftiger Fork behandelt wird, steht weiter dort.
- banking ist nicht mehr Teil der Installation der Beispiele. Die App bleibt in `apps.json` und im Image und ist wie CRM optional: `examples/compose.yaml` und das Helm-Beispiel in `docs/betrieb.md` installieren sie nicht mehr, `docs/apps.md` sagt, wofür sie gut ist (EBICS-Verbindungen und SEPA-Zahlungsaufträge), wie man sie installiert, dass der Bankabgleich von Bankbote und der Bankabgleich Beta von banking auf denselben Banktransaktionen arbeiten und man eines wählt, und dass ihre Prüfungen an Bankkonto und Banktransaktion erst nach der Installation gelten. Der Hinweis zur Lizenz von fintech im README bleibt.
- **Bestehende Sites** behalten banking, wenn sie es installiert haben; ein Update entfernt nichts. Wer es nicht braucht, entfernt es nach einer Sicherung mit `bench --site <site> uninstall-app banking`. Damit gehen die eigenen Datensätze der App verloren: EBICS-Benutzer und -Anfragen, SEPA-Zahlungsaufträge und -Zahlungen, Abgleichregeln, Bankenzuordnungen und Bankeneinstellungen. Banktransaktionen, Bankkonten und Belege bleiben. Siehe [Betrieb](docs/betrieb.md#updates).
- Der Site-Test installiert weiter alle Apps aus `apps.json` und entfernt banking danach wieder: Er prüft, dass die App weg ist, ihre neun DocTypes fehlen, `bench migrate` durchläuft, das Backend antwortet und dass Bankbote (Ping, Seite des Bankabgleichs) und Automatisierungsbote (alle Teile) ohne banking bestehen.
- Automatisierungsbote bleibt bei v0.7.0, Steuerbote bei v0.15.5 und Briefbote bei v0.3.3. Der Vorschlag von `bump`, CRM von `v16.5.0` auf `v16.5.1` anzuheben, bleibt aus diesem Release heraus, ebenso Frappe `v16.62.0` (Frappe bleibt bei ERPNext auf `v16.61.0`).
- Der Site-Test ist unverändert: Bankbote v0.9.0 bringt keinen DocType, keine Seite und keine Rolle mit (`git diff v0.8.3 v0.9.0` zeigt nur Felder im vorhandenen DocType Reconciliation Settings und einen Eintrag im Scheduler); der Test prüft Ping, DocTypes und Seite des Bankabgleichs und das Entfernen der App weiter.
- Die Links zu Bankbote zeigen auf v0.9.0. Der Hinweis zum Status im README nennt das Image `16.61.0-19`.

## [16.61.0-18] - 2026-12-01

### Geändert

- [Automatisierungsbote v0.7.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.7.0), weiter optional und von den Beispielen nicht installiert: Die Oberfläche listet jeden Wert in voller Länge, wo sie ihn bisher gekürzt anbot (Dialog „Aus den Zeilen wählen“, Auswahlen der IBANs der Bankbuchungs-Einstellungen, Übersichten der eigenen Banken und des Zahlungsdienstes, Zeile einer Entscheidung), mit Suche in jedem Teil eines Werts. Die freigegebenen Methoden dahinter liefern keine maskierten IBANs und keinen Schlüssel je Wert mehr; `apply_tax_office_ibans` nimmt `ibans` und `apply_observed` nimmt `values`, wo beide `keys` nahmen. Ein Fakt eines Pakets trägt das Kennzeichen `plain` nicht mehr. Gespeicherte Bedingungen und die Hashes freigegebener Regeln ändern sich nicht, und neue DocTypes, Felder, Rollen oder Indizes kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- [Briefbote v0.3.3](https://github.com/encircle360-oss/briefbote/releases/tag/v0.3.3): Die Einrichtung empfiehlt „Gutschrift“ nicht mehr als Standard-Druckformat der Eingangsrechnung und „Zahlungsbestätigung“ oder „Quittung“ nicht mehr als Standard des Payment Entry, weil als Standard jede gewöhnliche Eingangsrechnung und jeder Zahlungsausgang nur einen Hinweis druckte; man wählt diese Formate im Druckdialog. Kein Druckformat und kein Feld ist geändert. [Apps](docs/apps.md#briefbote) nennt die Ausnahme beim Standard-Druckformat.
- Bankbote bleibt bei v0.8.3 (sein Hauptzweig hat seitdem nur die nächste Entwicklungsversion eröffnet) und Steuerbote bei v0.15.5. Der Vorschlag von `bump`, CRM von `v16.5.0` auf `v16.5.1` anzuheben, bleibt aus diesem Release heraus.
- Der Site-Test ist unverändert: Keine der beiden Versionen bringt einen DocType, eine Seite, eine Rolle, eine Auswertung oder ein Druckformat mit, das der Test über seinen Namen prüft (`git diff v0.6.0 v0.7.0` zeigt bei Automatisierungsbote keine neue JSON-Datei, `git diff v0.3.2 v0.3.3` bei Briefbote nur Dokumentation und einen Test); was er für beide prüft, gilt weiter.
- Die Links zu Automatisierungsbote zeigen auf v0.7.0, die zu Briefbote auf v0.3.3. Der Hinweis zum Status im README nennt das Image `16.61.0-18`.

## [16.61.0-17] - 2026-12-01

### Geändert

- [Bankbote v0.8.3](https://github.com/encircle360-oss/bankbote/releases/tag/v0.8.3): Der Bankabgleich zeigt die Daten eines Dokuments als Blatt neben seinem Bild, umschaltbar zwischen „Daten“ und „Belegbild“. Die Daten kommen aus einer E-Rechnung am Dokument (CII oder UBL, als XML-Datei oder im PDF), aus einer Provider-App über den neuen Hook `bankbote_document_data_providers` oder aus dem gebuchten Beleg einer Ausgangs- oder Eingangsrechnung; Länder, Steuerkategorien und Kennungen stehen in Worten, lange Texte sind gekürzt, und der Wechsel zum Bild öffnet die Datei, aus der die Daten gelesen wurden. Die App liest PDFs mit dem `pypdf`, das Frappe 16 schon mitbringt; ihre Laufzeitabhängigkeiten bleiben leer. Neue DocTypes, Seiten oder Rollen kommen nicht dazu. Der Connector ist seit v0.8.2 unverändert. Einzelheiten in [Apps](docs/apps.md#bankbote).
- Automatisierungsbote bleibt bei v0.6.0, Steuerbote bei v0.15.5 und Briefbote bei v0.3.2. Der Vorschlag von `bump`, CRM von `v16.5.0` auf `v16.5.1` anzuheben, bleibt aus diesem Release heraus.
- Der Site-Test ist unverändert: Bankbote v0.8.3 bringt keinen DocType, keine Seite und keine Rolle mit (`git diff v0.8.2 v0.8.3` zeigt keine geänderte JSON-Datei und keine Änderung an `install.py` oder `hooks.py`), was der Test über seinen Namen prüfen könnte.
- Die Links zu Bankbote zeigen auf v0.8.3. Der Hinweis zum Status im README nennt das Image `16.61.0-17`.

## [16.61.0-16] - 2026-11-30

### Geändert

- [Bankbote v0.8.2](https://github.com/encircle360-oss/bankbote/releases/tag/v0.8.2): Der Bankabgleich zeigt für ein Dokument ohne Datei seinen Ausdruck im allgemeinen Format von Frappe mit den wichtigsten Angaben darüber, das Dokument lässt sich neben der Buchung gut lesen und auf einer Taste groß ansehen, Zähler, Gruppen und Vorschläge zeigen dieselben Zeilen und die gewählte Zeile bleibt an ihrem Platz. Fälligkeit zählt nur für Rechnungen, die zur Zahlung schon bestanden; die Daten eines Kandidaten sind bezeichnet, und wo nichts gefunden wurde, sagt die Seite, was gesucht wurde. Ein Vorschlag hat eine Hauptaktion, und eine Umbuchung heißt auch auf Deutsch so. Der Connector, der nicht im Image ist, schreibt in die erste Zeile einer PayPal-Zeile, ob Geld einging oder ausging. Neue DocTypes, Seiten oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.6.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.6.0), weiter optional und von den Beispielen nicht installiert: Vorschläge aus der Historie für Zeilen, die keine andere Regel nimmt, die Fakten `direct_debit_return` und `counterparty_known_as`, Vorschläge für IBANs und Konten des Finanzamts, die Vergleiche „ist nicht eins von“ und „ist nicht“, Wendungen des Vormonats, ein aus den Rechnungen abgeleitetes Muster für Rechnungsnummern und die Gründe je Ursache für einen Vorschlag. Verbindlichkeiten aus Eröffnungsbuchungen werden richtig eingeordnet, eine Zeile kann die Vorschläge der Schnittstelle 1 nicht mehr als Ganzes scheitern lassen, und gleiche offene Verbindlichkeiten werden, wo der Text keine Periode nennt, die älteste zuerst bezahlt. Die App legt bei der Installation und bei jedem `bench migrate` jetzt direkt in der Datenbank Indizes an: wie bisher auf IBAN und Kontonummer von Bankkonto und neu auf `bank_party_iban`, `bank_party_account_number` und `bank_party_name` von Banktransaktion; sie legt dafür keine Property Setter mehr an und entfernt die Indizes beim Deinstallieren. Neue DocTypes, Auswertungen, Druckformate oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- [Steuerbote v0.15.5](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.5): Ein Kunde oder Lieferant ohne Geschäft lässt sich löschen, auch wenn Bestätigungen seiner USt-IdNr. bestehen; sie behalten seine ID in einem neuen schreibgeschützten Feld. Die automatische Prüfung nach einer Änderung des Partners fragt erst nach einer Wartezeit (neue Einstellung, vorgegeben 15 Minuten, 0 fragt sofort); dafür hat Steuerbote ein neues verborgenes Feld an Kunde und Lieferant und einen Eintrag im Scheduler, der alle fünf Minuten läuft, und entfernt seine geplanten Jobs beim Deinstallieren. `bench migrate` legt die Felder und den Eintrag an. Einzelheiten in [Apps](docs/apps.md#steuerbote).
- Briefbote bleibt bei v0.3.2; sein Hauptzweig hat seitdem nur die Dokumentation geändert. Der Vorschlag von `bump`, CRM von `v16.5.0` auf `v16.5.1` anzuheben, bleibt aus diesem Release heraus.
- Der Site-Test ist unverändert: Keine der drei Versionen bringt einen DocType, eine Seite, eine Rolle, eine Auswertung oder ein Druckformat mit, das der Test über seinen Namen prüft; die neuen Felder und der Eintrag im Scheduler von Steuerbote und die Indizes von Automatisierungsbote hat er bisher nicht geprüft, und was er für die Apps prüft, gilt weiter.
- Die Links zu Bankbote zeigen auf v0.8.2, die zu Automatisierungsbote auf v0.6.0 und die zu Steuerbote auf v0.15.5. Der Hinweis zum Status im README nennt das Image `16.61.0-16`.

## [16.61.0-15] - 2026-11-30

### Geändert

- [Bankbote v0.8.1](https://github.com/encircle360-oss/bankbote/releases/tag/v0.8.1): Der Bankabgleich zeigt das Dokument eines Kandidaten neben der Buchung, vergleicht den Namen der Gegenseite Wort für Wort mit den Namen und Aliasen der Parteien, ohne Ähnlichkeitswert, und markiert die passenden Wörter in der Zeile. Er ordnet die Kandidaten nach ihren Belegen, zeigt schwache blass und IBANs vollständig, zählt bis zu 5.000 offene Zeilen und nimmt als Geldtransitkonto nur noch ein einfaches Aktivkonto; Einstellungen mit einem anderen Konto behalten es und warnen beim nächsten Speichern. Dazu die Befunde des ersten Tests im Browser. Für PayPal-Zeilen trägt das Feld des Geschäftsvorfallcodes jetzt auch den T-Code, wenn der Connector ab v0.8.1 liefert; die App beschreibt das Feld entsprechend. Neue DocTypes, Seiten oder Rollen kommen nicht dazu, und die Rechte der Rolle `Bankbote` bleiben, wie sie waren. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.5.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.5.0), weiter optional und von den Beispielen nicht installiert: die Partei der Gegenseite aus den Stammdaten und SEPA-Kennungen aus der Beschreibung, die Aktionen Zahlung an die Partei einer IBAN, Buchung auf ein festes Konto, Rücklastschriften und Zahlungen an Finanzamt und Gemeinde, Verweis-Parameter, Rückfall-Aktionen und die Werte einer Bedingung aus den Zeilen gewählt. Ein Mensch kann bestätigen, was nur der Automatik verwehrt ist, und eine unbekannte IBAN für die Partei merken lassen; ein Wechsel des Modus wertet wartende Entscheidungen erneut aus, und neuere Fassungen der Startregeln, etwa für Nettolöhne und Sozialversicherung, werden als Entwurf angeboten. Die App legt bei der Installation und bei jedem `bench migrate` Indizes auf IBAN und Kontonummer von Bankkonto an und entfernt sie beim Deinstallieren; neue DocTypes, Auswertungen, Druckformate oder Rollen kommen nicht dazu. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Der Site-Test ist unverändert: Keine der beiden Versionen bringt etwas mit, das sich nach der Installation über seinen Namen prüfen ließe; was er für Bankbote und Automatisierungsbote prüft, gilt weiter.
- Die Links zu Bankbote zeigen auf v0.8.1, die zu Automatisierungsbote auf v0.5.0. Der Hinweis zum Status im README nennt das Image `16.61.0-15`.

## [16.61.0-14] - 2026-11-30

### Geändert

- [Bankbote v0.8.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.8.0): Die App bringt ein eigenes Abgleichwerkzeug für Banktransaktionen mit, die Seite Bankabgleich (Reconciliation Workbench, `reconciliation-workbench`) für die Rollen Accounts User und Accounts Manager in einem zweiten Modul „Bankbote Reconciliation“ mit den Abgleich-Einstellungen (Reconciliation Settings) je Unternehmen und ihren Skonto-Konten (Reconciliation Discount Account). Eine Person arbeitet dort die noch nicht abgeglichenen Banktransaktionen ab: Kandidaten mit ihren Gründen in Sätzen, die Vorschau des Belegs mit Soll und Haben, Buchen und Abgleichen in einem Schritt mit den Belegen von ERPNext, auch mit Skonto nach den Zahlungsbedingungen, und Rückgängigmachen durch Stornieren. Das Werkzeug bucht nur, wenn eine Person bestätigt, als diese Person und genau so, wie die Vorschau es zeigte; es hat keine Regeln, keine Hintergrundaufträge und keine geplanten Läufe. Mit Automatisierungsbote ab v0.4.0 zeigt es auch dessen Vorschläge. Was das Image installiert, ändert sich nicht, und der Bankabgleich Beta von banking bleibt daneben. Die Rechte der Rolle `Bankbote` bleiben, wie sie waren. Die Dokumentation von Bankbote ist jetzt englisch, einige Seiten haben neue Namen; die Links in README und [Apps](docs/apps.md#bankbote) zeigen auf die neuen Seiten zum Tag v0.8.0. Einzelheiten in [Apps](docs/apps.md#bankbote).
- [Automatisierungsbote v0.4.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.4.0), weiter optional und von den Beispielen nicht installiert: die neue Rolle Automatisierungsbote Reviewer (Automatisierungsbote Prüfer), die Vorschläge und Entscheidungen bearbeitet, ohne Regeln zu verwalten; die Schnittstelle 1 für den Bankabgleich von Bankbote, über die eine Person dort Vorschläge bestätigt oder ablehnt und Buchungen von Hand samt ihrer Rücknahme als Entscheidungen der Herkunft Person festgehalten werden; Bedingungen einer Regel in einem Dialog, dessen Eingabefeld dem Fakt folgt; die Auswahl der Ereigniscodes und IBANs des Zahlungsdienstes aus den Banktransaktionen. Neue DocTypes kommen nicht dazu, das Feld Herkunft an Entscheidung (Automation Decision) schon. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- [Steuerbote v0.15.4](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.4) und [Briefbote v0.3.2](https://github.com/encircle360-oss/briefbote/releases/tag/v0.3.2): Ihre Einträge in der Leiste von ERPNext heißen nach den Apps „Steuerbote“ und „Briefbote“, nicht mehr „Steuern“ und „Geschäftspost“; die Arbeitsbereiche „Steuern“ und „Geschäftspost“ behalten ihre Namen, und `bench migrate` spielt die neue Bezeichnung ein. [Apps](docs/apps.md#briefbote) nennt den Eintrag von Briefbote jetzt „Briefbote“ und den von Steuerbote „Steuerbote“.
- Der Site-Test prüft für Bankbote auch die Seite `reconciliation-workbench` und die DocTypes Reconciliation Settings und Reconciliation Discount Account, für Automatisierungsbote auch die Rolle Automatisierungsbote Reviewer nach der Installation und nach dem Entfernen.
- Die Links auf die Haftungsausschlüsse im README zeigen auf die neuen Tags, der von Bankbote auf den Abschnitt `#disclaimer` des englischen README. Der Hinweis zum Status im README nennt das Image `16.61.0-14`.

## [16.61.0-13] - 2026-11-30

### Geändert

- [Automatisierungsbote v0.3.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.3.0), weiter optional und von den Beispielen nicht installiert: vier Auswertungen, die nur lesen, was die App entschieden und gebucht hat (Automatische Buchungen je Monat, Geldtransit offen, Schattenvergleich, Regelverzeichnis), und das Druckformat Regelblatt an Regel für die Verfahrensdokumentation. Der geplante Durchlauf sieht die offenen Entscheidungen der letzten 60 Tage von sich aus erneut an und hält eine neue Generation nur fest, wenn sich das Ergebnis in der Sache unterscheidet. Auf einer Entscheidung ohne zutreffende Regel oder mit einem Beleg eines Menschen legt „Regel daraus anlegen“ einen vorbelegten Regelentwurf im Modus Schatten an, ohne zu speichern. Eine Regel mit unbekannten Bedingungen ist nur noch Kandidat, wenn das Bekannte sie stützt, und die Startregel für Bankgebühren nimmt auch den Abschluss des Kontos; eine Site, die die Startregeln schon geladen hat, ändert ihre Gebührenregel von Hand. Entscheidungen nennen Parteien mit Namen und Nummer, sagen, ob ihr Beleg vorgeschlagen oder gebucht ist, und zeigen bei einer abweichenden Schattenentscheidung den gebuchten Beleg neben dem vorgeschlagenen. Die App bringt dafür vier Script Reports und ein Druckformat ihres Moduls mit, keinen neuen DocType und kein neues Feld. Ihr README nennt den Stand jetzt so: im Aufbau, noch nicht einsatzfähig; die App entscheidet gebuchte Banktransaktionen nach Regeln, im Schattenbetrieb, als Vorschlag für eine Person oder, wenn sich eine Regel bewährt hat, automatisch, und ist bisher nur auf Testsites gelaufen; sie gehört weiter nicht auf eine Site mit echten Daten. README und [Apps](docs/apps.md#automatisierungsbote) geben diesen Stand wieder, statt zu sagen, die App automatisiere nichts.
- Der Site-Test prüft für Automatisierungsbote auch die vier Auswertungen und das Druckformat seines Moduls, nach der Installation und nach dem Entfernen.
- Die Links auf die Haftungsausschlüsse von Steuerbote und Briefbote im README zeigen auf die gepinnten Tags: [Steuerbote v0.15.3](https://github.com/encircle360-oss/steuerbote/blob/v0.15.3/README.md#haftungsausschluss) und [Briefbote v0.3.1](https://github.com/encircle360-oss/briefbote/blob/v0.3.1/docs/haftungsausschluss.md), wie die Links in [Apps](docs/apps.md). Die Links zu Automatisierungsbote zeigen auf v0.3.0.
- Der Hinweis zum Status im README nennt das Image `16.61.0-13`.

## [16.61.0-12] - 2026-11-30

### Geändert

- [Automatisierungsbote v0.2.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.2.0), weiter optional und von den Beispielen nicht installiert: Das Formular einer Entscheidung liest sich so, wie eine Buchhalterin sie beurteilt, mit einer Überschrift in zwei Sätzen, dem Dokument, dem vorgeschlagenen Beleg mit seinen Zeilen in Soll und Haben, den Gründen in einfachen Sätzen und den Prüfungen mit den nicht bestandenen zuerst; die Liste der Entscheidungen zeigt je Zeile Datum, Betrag, Gegenseite, einen kurzen Text des Dokuments und den Titel der Regel. Die eigenen Banken und die Verbindlichkeiten der Einstellungen für Bankbuchungen und die Parameter einer Regel werden in Editoren bearbeitet statt als JSON. Ein Verbindlichkeitskonto vom Kontotyp Tax mit der Kontenart Passiva darf jetzt für die Zahlung einer Verbindlichkeit genannt werden; jede andere Steuerzeile bleibt abgelehnt. Die App bringt dafür keinen neuen DocType und kein neues Feld mit; sie faltet die Abschnitte der Entscheidung (Automation Decision) zusammen und hat neue Methoden für die Darstellung und die Editoren. Ihr README nennt den Stand unverändert: im Aufbau, noch nichts ist einsatzfähig, die App automatisiert nichts und gehört nicht auf eine Site mit echten Daten. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- [Bankbote v0.7.1](https://github.com/encircle360-oss/bankbote/releases/tag/v0.7.1): An der App hat sich gegenüber v0.7.0 nichts geändert außer ihrer Versionsnummer in `bankbote/__init__.py`; die Korrektur von v0.7.1 betrifft den Bankbote Connector, der nicht im Image ist: PayPal-Zeilen ohne eigene Gegenseite tragen keine fremde Gegenseite und keine Artikel mehr. Das Image hebt die App trotzdem an, weil App und Connector eine Version und ein Tag teilen und `bankbote.api.ping` die Version nennt, zu der der Connector passt.
- Der Link auf den Haftungsausschluss von Bankbote im README zeigt auf das README zum Tag v0.7.1; das README auf `main` ist inzwischen englisch und hat den Anker `#haftungsausschluss` nicht mehr. Die Links in [Apps](docs/apps.md#bankbote) zeigen auf v0.7.1, die zu Automatisierungsbote auf v0.2.0.
- Der Hinweis zum Status im README nennt das Image `16.61.0-12`.

## [16.61.0-11] - 2026-11-29

### Hinzugefügt

- [Automatisierungsbote v0.1.0](https://github.com/encircle360-oss/automatisierungsbote/releases/tag/v0.1.0), neu im Image und optional: Die App automatisiert Geschäftsvorfälle in ERPNext nach Regeln, jede Entscheidung durchläuft feste Prüfungen, landet in einer Prüfliste, wenn sie nicht sicher ist, und wird in einem Entscheidungsprotokoll festgehalten; das erste Paket bucht aus Bank- und PayPal-Daten. Lizenz AGPL-3.0-or-later. **Automatisierungsbote ist im Aufbau, noch nichts davon ist einsatzfähig**, und sein README bittet, die App nicht auf einer Site mit echten Daten zu installieren. Die Beispiele installieren sie deshalb nicht, und auf Sites ohne die App ändert sich nichts. Wer sie auf einer Test-Site ausprobieren will, ergänzt `--install-app automatisierungsbote` nach `bankbote` oder installiert sie mit `bench --site <site> install-app automatisierungsbote`; meldet bench „App automatisierungsbote not in apps.txt“, siehe [Betrieb](docs/betrieb.md#updates). Bei der Installation und bei jedem `bench migrate` legt die App ihre Rollen `Automatisierungsbote Manager` und `Automatisierungsbote` und das Feld `automation_decision` an Buchungssatz und Zahlung an; dazu kommen ihre DocTypes, ein Hook auf das Buchen jedes Dokuments und ein geplanter Durchlauf alle 15 Minuten, die nur für Unternehmen mit eigenen Automatisierungs-Einstellungen etwas auswerten. Die App arbeitet mit oder ohne Bankbote und liest dessen strukturierte Bankdaten an Bank Transaction, wo die Site sie hat; Modellschritte sind optional und nutzen die Flow Models von Frappe. Entfernen mit `bench --site <site> uninstall-app automatisierungsbote` löscht alle ihre Daten. Automatisierungsbote hat eine eigene Versionsreihe und steht in `INDEPENDENTLY_VERSIONED`, so dass `bump` es innerhalb der Hauptversion 0 anhebt. Einzelheiten in [Apps](docs/apps.md#automatisierungsbote).
- Der Site-Test installiert Automatisierungsbote mit allen anderen Apps und prüft die installierte Version, die DocTypes, die beiden Rollen, den Arbeitsbereich und die Felder `automation_decision` an Journal Entry und Payment Entry. Zum Schluss entfernt er die App mit `bench --site <site> uninstall-app automatisierungsbote --yes` und prüft, dass nichts davon bleibt, dass `bench migrate` danach durchläuft und dass das Backend die Site weiter ausliefert.

### Geändert

- Der Hinweis zum Status im README nennt das Image `16.61.0-11`.

## [16.61.0-10] - 2026-11-29

### Geändert

- [Bankbote v0.7.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.7.0): Die App legt an Bank Transaction den Abschnitt „Strukturierte Bankdaten“ mit eigenen Feldern an (Ende-zu-Ende-Referenz, Mandatsreferenz, Gläubiger-ID, Geschäftsvorfallcode mit Ergänzung, Purpose Code, PayPals Bankreferenz, ID des zugehörigen PayPal-Vorgangs, Originalwährung und Originalbetrag), und `bankbote.api.ping` nennt sie. `bench migrate` legt die Felder an; sie sind nur lesbar, und nichts in ERPNext hängt von ihnen ab. Gefüllt werden sie vom Bankbote Connector ab v0.7.0, der nicht im Image ist. Zwischen v0.5.0 und v0.7.0 hat sich an der App sonst nichts geändert; die Änderungen von v0.5.1 und v0.6.0 betreffen den Connector.
- Der Site-Test prüft, dass `bankbote.api.ping` die Felder für strukturierte Bankdaten nennt.

## [16.61.0-9] - 2026-11-29

### Hinzugefügt

- **Der Flow-Server von Frappe läuft im Container des Webservers.** Flow, das Modul für Agenten in Frappe ab v16.60.0, braucht einen Dienst je Bench, den Flow-Server, und erreicht ihn nur über den Socket `/home/frappe/frappe-bench/flow-server/flow.sock`. Bisher startete ihn nur `bench migrate` oder `bench new-site` in dem Container, in dem der Befehl lief, und mit dem Container endete er; nach jedem Neustart meldete Flow „flow server unreachable“. Jetzt startet das Image ihn neben gunicorn, wenn der Befehl `gunicorn` oder `start.sh` ist, mit `bench flow-server serve` im überwachten Modus, den es in `common_site_config.json` als `flow_server_manager: supervisor` einträgt, und startet ihn mit wachsender Pause von 1 bis 60 Sekunden neu, wenn er endet. Vor dem ersten Start wartet es, bis `common_site_config.json` `db_host` und `redis_queue` nennt. Alle anderen Befehle, also Worker, Scheduler, `bench`, `configurator` und `create-site`, laufen wie bisher. `GERMANIZED_FLOW_SERVER=off` schaltet den Start ab; zurück zur Vorgabe von Frappe geht es dann mit `bench set-config -g flow_server_manager local`. Einzelheiten in [Betrieb](docs/betrieb.md#flow-server).
- `examples/compose.yaml` hat das Volume `flow-server` in `backend`, `queue-short`, `queue-long` und `scheduler`, so dass auch Hintergrund-Werkzeuge und Trigger von Flow den Flow-Server erreichen. Wer das Beispiel schon nutzt, übernimmt das Volume mit in seine `compose.yaml`.
- Der Site-Test prüft den Flow-Server: Er läuft im Backend und meldet die Site, kommt nach einem `kill` wieder, ein Ende mit Status 3 oder 4 und verwaiste Prozesse, die so enden, lassen gunicorn weiterlaufen, ein Worker erreicht ihn über das Volume als die Site, `bench migrate` in einem anderen Container lässt ihn stehen, `docker stop` endet mit Status 0, und mit `GERMANIZED_FLOW_SERVER=off` läuft gunicorn allein. Den Chat selbst prüft er nicht, der braucht einen Anbieter von Sprachmodellen.

### Geändert

- **PID 1 im Container des Webservers ist `germanized-entrypoint.sh`, nicht mehr gunicorn.** Das Skript reicht die Signale an gunicorn weiter und endet mit dessen Exit-Status; `docker stop` und SIGTERM von Kubernetes beenden gunicorn wie bisher. gunicorn als PID 1 hielte jeden verwaisten Prozess des Containers, der endet, für einen seiner Worker und beendete den Webserver, wenn einer mit Status 3 oder 4 endet. Mit `GERMANIZED_FLOW_SERVER=off` bleibt gunicorn PID 1.
- `ENTRYPOINT` ist `["/usr/local/bin/entrypoint.sh", "/usr/local/bin/germanized-entrypoint.sh"]`: erst das unveränderte Skript von frappe_docker, dann das dieses Repositories aus `image/`. Wer den Entrypoint überschreibt, wie `configurator` und `create-site` im Beispiel, bekommt keinen Flow-Server.
- [Bankbote v0.5.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.5.0): Die App im Image ist bis auf ihre Versionsnummer unverändert; `bench migrate` hat für sie nichts zu tun. Neu in v0.5.0 ist allein der Bankbote Connector, der nicht im Image ist: Er liest neben dem Hibiscus Server auch PayPal-Geschäftskonten als Quelle für Umsätze. App und Connector tragen eine gemeinsame Version, deshalb zieht das Image mit.

### Bekannte Grenzen

- **Kubernetes mit dem Helm-Chart:** Der Flow-Server läuft im Pod von gunicorn, und der Chat von Flow funktioniert. Die Pods der Worker erreichen seinen Socket nicht, denn das Chart teilt nur die Volumes `sites` und `logs`. Hintergrund-Werkzeuge von Flow liefern deshalb kein Ergebnis, und Trigger von Flow nach Zeitplan oder bei Ereignissen eines Dokuments starten keine Sitzung; beide scheitern im Worker mit „flow server unreachable“. Siehe [Flow-Server auf Kubernetes](docs/betrieb.md#flow-server-auf-kubernetes).

## [16.61.0-8] - 2026-11-29

### Hinzugefügt

- [Bankbote v0.4.0](https://github.com/encircle360-oss/bankbote/releases/tag/v0.4.0), neu im Image: elektronische Kontoauszüge als eigener Beleg Kontoauszug (Bank Statement), je Auszug eine private PDF-Datei an einem Bankkonto des Unternehmens, dazu die Rolle `Bankbote` für den Dienstbenutzer, die API `bankbote.api.ping` und `bankbote.api.deliver_statement`, die Gruppe „Kontoauszüge“ in den Verbindungen eines Bankkontos und der Arbeitsbereich „Bankbote“ mit dem Kasten „Über Bankbote“; Lizenz AGPL-3.0-or-later. Liefern kann die Auszüge der Dienst Bankbote Connector aus demselben Repository, der sie von einem Hibiscus Server liest und nicht im Image ist; ohne ihn tut die App nichts von selbst. An die App liefert der Connector ab v0.4.0 für jedes Ziel, das `statement-mode` auf `document` setzt; vorgegeben bleibt `attachment`, also Auszüge als private Anhänge am Bankkonto ohne die App. Bankbote ist noch in Entwicklung und nicht einsatzfähig. Bankbote hat eine eigene Versionsreihe und steht in `INDEPENDENTLY_VERSIONED`, so dass `bump` es innerhalb der Hauptversion 0 anhebt. Neue Sites bekommen es mit `--install-app bankbote` aus dem Beispiel, bestehende Sites mit `bench --site <site> install-app bankbote` nach dem Update; meldet bench „App bankbote not in apps.txt“, siehe [Betrieb](docs/betrieb.md#updates). Einzelheiten in [Apps](docs/apps.md#bankbote).
- **Rechte von Bank Transaction und Bank Account auf Sites mit Bankbote.** Bei der Installation und bei jedem `bench migrate` gibt Bankbote der Rolle `Bankbote` Read, Create und Submit auf Bank Transaction und Read auf Bank Account, über die Schnittstelle von Frappe, die auch der Role Permissions Manager benutzt. Dabei kopiert Frappe die Standardrechte dieser beiden DocTypes einmal nach Custom DocPerm; alle anderen Rollen behalten, was sie hatten. Von da an gelten die Rechte dieser DocTypes auf der Site als angepasst: Ändert ERPNext später ihre Standardrechte, kommt das auf der Site nicht mehr von selbst an, sondern erst nach „Zurücksetzen“ im Role Permissions Manager; der nächste `bench migrate` setzt danach die Regel der Rolle `Bankbote` wieder. Siehe [Die Rolle Bankbote](https://github.com/encircle360-oss/bankbote/blob/v0.4.0/docs/app.md#die-rolle-bankbote).
- Der Site-Test prüft Bankbote: DocType Bank Statement und Rolle `Bankbote` stehen auf der Site, `bankbote.api.ping` nennt die Version des Tags aus `apps.json`, und die Rolle hat genau Read und Create auf Bank Statement, Read, Create und Submit auf Bank Transaction und Read auf Bank Account.

### Behoben

- Dokumentation: [Betrieb](docs/betrieb.md#updates) sagt, dass `bench install-app` eine neue App aus dem Image nur nimmt, wenn sie in `sites/apps.txt` im Volume `sites` steht, wer die Datei schreibt und was zu tun ist, wo der Job `jobs.configure` des Helm-Charts abgeschaltet ist. Das betrifft Sites, die Insights oder CRM nach dem Update auf 16.61.0-7 installieren.

## [16.61.0-7] - 2026-11-27

### Hinzugefügt

- [Insights v3.51.0](https://github.com/frappe/insights/releases/tag/v3.51.0), neu im Image: Auswertungen (Business Intelligence) mit Abfragen ohne SQL, Diagrammen und Dashboards, Lizenz AGPL-3.0 laut der Lizenzdatei des Projekts. ERPNext und HRMS bringen für ihre Module Arbeitsmappen für Insights mit, die Insights importiert, und das Feld „Dashboards“ der Systemeinstellungen (vorgegeben Insights) öffnet die Standard-Dashboards dann in ihrer Fassung für Insights; ohne Insights öffnen sie klassisch. Insights hat eine eigene Versionsreihe und steht in `INDEPENDENTLY_VERSIONED`, so dass `bump` es innerhalb der Hauptversion 3 anhebt. Neue Sites bekommen es mit `--install-app insights` aus dem Beispiel, bestehende Sites mit `bench --site <site> install-app insights` nach dem Update. Insights legt Python-Pakete fest, die auch andere Apps nutzen, darunter `sqlglot~=30.22.0`; das Image hat damit sqlglot aus der Reihe 30.22 statt der neuesten Version, die Frappe über sql_metadata zulässt. Einzelheiten in [Apps](docs/apps.md#insights).
- [Frappe CRM v16.5.0](https://github.com/frappe/crm/releases/tag/v16.5.0), neu im Image und optional: ein CRM für Vertriebsteams mit Leads, Deals, Kanban-Ansicht und Telefonie über Twilio und Exotel, Lizenz AGPL-3.0. Die Beispiele installieren CRM nicht; wer es will, ergänzt `--install-app crm` oder installiert es mit `bench --site <site> install-app crm`. CRM ersetzt auf der ganzen Site die Klassen von Kontakt und E-Mail-Vorlage und bringt den Client für Twilio mit. Entfernen mit `bench --site <site> uninstall-app crm` löscht seine Daten. Einzelheiten in [Apps](docs/apps.md#crm).
- Der Site-Test installiert alle Apps des Images, auch CRM, und prüft mit `pip check`, dass sich die Python-Pakete des Images vertragen; die Version von sqlglot steht im Log. Mit Insights prüft er, dass jede Arbeitsmappe, die eine App mitbringt, auf der Site steht und dass nginx die Inseln von Insights für Desk ausliefert.

### Geändert

- Das Label `org.opencontainers.image.licenses` nennt zusätzlich `AGPL-3.0-only` für Insights und CRM.
- [HRMS v16.60.1](https://github.com/frappe/hrms/releases/tag/v16.60.1): Korrekturen, unter anderem am nicht abgerechneten Betrag einer Spesenabrechnung gegen einen Vorschuss, an der Übernahme von Zeiterfassungen bei Schichten und an E-Mails stornierter Gehaltsabrechnungen in der Warteschlange.

## [16.61.0-6] - 2026-11-26

### Geändert

- [Briefbote v0.3.1](https://github.com/encircle360-oss/briefbote/releases/tag/v0.3.1): Die beiden Falzmarken und die Lochmarke stehen auf jeder Seite eines Ausdrucks statt nur auf der ersten, auch auf Folgeseiten einer Positionstabelle, den Seiten eines Leistungsnachweises und den Folgeseiten eines Geschäftsbriefs, mit beiden PDF-Generatoren. Seitenzahlen und die Lage der Wörter ändern sich nicht. Ist „Falz- und Lochmarken drucken“ aus, trägt keine Seite Marken. Nach dem Update genügt `bench migrate`.

### Behoben

- Dependabot schlägt für den Hook shellcheck nicht mehr `v0.11.0.1` vor: Der Tag ist älter als das gepinnte `v0.11.0.1-1`, dessen Zusatz Dependabot als Vorabversion liest. Die Konfiguration nimmt genau diese Version aus; spätere Versionen kommen weiter als Vorschlag.

## [16.61.0-5] - 2026-11-26

> **Warnung: Die Umsatzsteuer einer Anzahlung steht in ERPNext doppelt in den Büchern.** Das betrifft jede Site mit ERPNext 16.61, auch ohne Briefbote: Ein Zahlungseingang mit „Advance Taxes and Charges“ bucht die Umsatzsteuer der Anzahlung beim Eingang, die Ausgangsrechnung über die ganze Leistung bucht sie noch einmal, und das Zuordnen der Anzahlung bucht am Steuerkonto nichts um. Bis eine Korrektur gebucht ist, steht die Steuer der Anzahlung zweimal im Hauptbuch, und eine Umsatzsteuer-Voranmeldung aus dem Hauptbuch zählt sie doppelt. Wie zu korrigieren ist, klärt die Steuerberatung. Gefunden und beschrieben hat das Briefbote, siehe [Anzahlungsrechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.0/docs/anzahlungsrechnung.md).

### Geändert

- [Briefbote v0.3.0](https://github.com/encircle360-oss/briefbote/releases/tag/v0.3.0): sieben neue Druckformate, „Geschäftsbrief“ für den Business Letter von erpnext_germany, „Anzahlungsrechnung“ und „Proforma-Rechnung“ aus der Proforma-Rechnung von ERPNext 16, „Zahlungsavis“ für einen Zahlungsausgang an einen Lieferanten, „Anfrage“, „Lieferantenrücksendung“ und „Packliste“, dazu die Schlussrechnung, die „Rechnung“ druckt, wenn eine Ausgangsrechnung Anzahlungen zuordnet; damit siebzehn Formate. Das Format „Geschäftsbrief“ und seine Einträge im Menü legt Briefbote nur an, wo erpnext_germany installiert ist, im Image also immer. Briefbote sagt gleiche Seitenzahlen mit beiden Generatoren nicht mehr zu: Mit wkhtmltopdf kann eine lange Tabelle eine Seite mehr brauchen als mit Chromium, der Referenz für das Druckbild. Briefbote ist Alpha; die rechtlichen Texte und Regeln der Dokumente hat noch keine Steuerberatung und keine Rechtsanwältin geprüft. Nach dem Update gilt die Liste „Nach der Aktualisierung“ der Release-Notes: `bench migrate`, Standard-Druckformate nach Wunsch, vor Anzahlungsrechnungen die Warnung lesen und „Enable Proforma Invoice“ einschalten, einmal „Einstellungen prüfen“. Einrichtung und alle Formate in [Apps](docs/apps.md#briefbote).
- Der Site-Test druckt jedes Druckformat von Briefbote mit beiden Generatoren aus den Fällen seiner Nachweise, auch die neuen, eine Proforma-Rechnung als die Kopie ihres Kundenauftrags, die ERPNext druckt, dazu die Schlussrechnung RE-2026-0401 mit ihrer Anzahlung und den Geschäftsbrief GB-2026-0002 über drei Seiten, und prüft nach dem Anlegen der Site, dass sie das Druckformat „Geschäftsbrief“ und seine Einträge im Menü hat. Gleiche Seitenzahl beider Generatoren verlangt er weiter für jeden gedruckten Fall; Abweichungen stehen mit Namen und genauen Seitenzahlen in `KNOWN_PAGE_DIFFERENCES`.

## [16.61.0-4] - 2026-11-26

### Geändert

- [Briefbote v0.2.1](https://github.com/encircle360-oss/briefbote/releases/tag/v0.2.1): ein neuer Fuß mit bis zu vier Blöcken in gleich breiten Spalten auf fester Lage jeder Seite, die frühere Einstellung „Spalten des Fußes“ ist ausgeblendet und wirkt nicht mehr. Schlusstexte bleiben mit der letzten Position und den Summen zusammen, und beide Generatoren ergeben dieselbe Seitenzahl. Summen von Mahnung, Zahlungsbestätigung und Quittung stehen unter ihren Spalten; ohne gewähltes Bankkonto bitten Rechnung und Mahnung nicht um Überweisung, sondern zeigen einen Befund. Seitenleiste und Arbeitsbereich führen zu allen Belegen, die Einstellungen Geschäftspost haben die Schaltfläche „Einstellungen prüfen“ mit einer neuen Warnung zu Blöcken des Fußes mit mehr als vier Zeilen, und das README zeigt jedes Druckformat als Beispiel. Briefbote bleibt Alpha. Nach dem Update gilt der Abschnitt „Nach der Aktualisierung“ der Release-Notes: `bench migrate` und einmal „Einstellungen prüfen“.
- [Steuerbote v0.15.3](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.3): Kunden und Lieferanten stehen überall mit Name und ID, etwa „Muster GmbH (10042)“; die Listen der USt-IdNr.-Bestätigungen haben eine Spalte für den Namen und einen Filter „Partner“, und der Patch `fill_the_party_names_of_confirmations` gibt bestehenden Bestätigungen den Namen ihres Partners. Der Dialog „Vorgaben aktualisieren“ passt wieder in seine Breite. Nach `bench migrate` sind die Schritte der Liste „Nach `bench migrate`“ in den Release-Notes zu erledigen.
- Der Site-Test druckt die acht Rechnungen aus dem Nachweis von Briefbote, deren Ende nahe am Seitenende liegt, direkt mit beiden Generatoren und verlangt gleich viele Seiten.

### Bekannte Grenzen

- Eine dieser Rechnungen, RE-2026-0121 aus dem Nachweis von Briefbote, braucht mit wkhtmltopdf eine Seite mehr als mit Chromium (4 statt 3 Seiten), auf `linux/amd64` wie auf `linux/arm64`; der Nachweis von Briefbote v0.2.1 zeigt dasselbe. Im Nachweis von Briefbote trägt die letzte Seite mit wkhtmltopdf die letzte Position, die Summen und die Zahlungsaufforderung, der Schlusstext steht also nicht allein. Chromium ist der vorgegebene Generator von Frappe 16 und dieses Images. Der Site-Test hält genau diese Seitenzahlen fest und schlägt fehl, sobald sie sich ändern; die Korrektur ist für Briefbote v0.2.2 vorgesehen.

## [16.61.0-3] - 2026-11-25

### Geändert

- [Briefbote v0.2.0](https://github.com/encircle360-oss/briefbote/releases/tag/v0.2.0): sieben neue Druckformate, „Angebot“, „Auftragsbestätigung“, „Lieferschein“, „Mahnung“ (Zahlungserinnerung und Mahnung), „Zahlungsbestätigung“, „Quittung“ und „Bestellung“, im selben Gestaltungssystem nach DIN 5008, als Entwurf mit „ENTWURF“ und storniert mit „STORNIERT“ auf jeder Seite. Die Mahnung prüft je Rechnung, seit wann Verzug besteht, und druckt Verzugszinsen und die Pauschale von 40 Euro nur, wo sie rechtmäßig sind. Neue Tabellen der Einstellungen Geschäftspost für Basiszinssätze und Mahnstufen; ein Patch trägt bei `bench migrate` die Basiszinssätze der Bundesbank ein. Briefbote setzt keine Standard-Druckformate und empfiehlt Mahnarten ohne Zinsen und Gebühr, siehe [Apps](docs/apps.md#briefbote). Briefbote ist Alpha: Die rechtlichen Texte und Regeln von Mahnung, Zahlungsbestätigung und Quittung hat noch keine Steuerberatung und keine Rechtsanwältin geprüft. Bekannte Grenze: Mit Chromium kann der Schlusssatz eines Dokuments allein auf einer letzten Seite stehen, wo wkhtmltopdf ihn noch unter den Summen unterbringt; dann unterscheidet sich die Seitenzahl um eine. Nach dem Update die Liste „Nach der Aktualisierung“ der Release-Notes abarbeiten.
- Steuerbote v0.15.2: Die Vorgaben kennen die Konten der DATEV-Ausgabe „Gültig für 2020“, die die Ausgabe 2026 nicht mehr beschriftet (Bilanzzuordnung Stand 2026.5, Kontenzuordnung Ertragsteuern Stand 2026.4); beide Stände erreichen eine bestehende Zuordnung nur über „Vorgaben aktualisieren“. Der neue Hinweis `KONTO-OHNE-STEUERSATZ` nennt für Skonti und Forderungsverluste ohne Steuersatz die Konten der Steuersätze, und der neue Schritt „Standardkonten des Unternehmens“ in „Steuerbote einrichten“ nennt Rabatt-, Abschreibungs- und Rundungskonten, die eine Meldung anhalten würden; dazu Folgearbeiten an Formularen und Vorschau, ohne Patch. Nach `bench migrate` sind die Schritte der Liste „Nach `bench migrate`“ in den [Release-Notes von Steuerbote v0.15.2](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.2) zu erledigen.
- Der Site-Test druckt jedes Druckformat von Briefbote, auch die neuen, mit beiden Generatoren, mit den Belegen aus den Nachweisen von Briefbote für Verkauf, Mahnwesen, Zahlungseingang und Einkauf. Die Ausgangsrechnung im Standard-Druckformat von ERPNext nimmt er jetzt aus dem DocType selbst, weil der Nachweis von Briefbote „Rechnung“ als Standard setzt.

## [16.61.0-2] - 2026-11-25

### Geändert

- Steuerbote v0.15.1: Die Druckformate drucken auch auf älterem Frappe mit Chromium, weil das Stylesheet kein `header-spacing` mehr setzt, und mit beiden Generatoren dieselben Seiten mit Kopf, erster Zeile und Fuß an derselben Stelle; „Drucken“ in der Druckansicht druckt dasselbe PDF wie „PDF“. Die Prüfung der Steuernummer mit ERiC beim Speichern läuft jetzt tatsächlich, Korrekturen aus der Zeit vor 0.15.0 tragen „Grundlage unbekannt“ und halten ihren Beleg an, bis sie bestätigt sind, und Kz 500 zeigt den Wortlaut des Vordrucks. Für Holdings kennzeichnet Steuerbote die Konten der Anteile und hält die Körperschaftsteuererklärung bei Erträgen aus Beteiligungen ohne Kategorie an. Nach `bench migrate` sind die Schritte der Liste „Nach `bench migrate`“ in den [Release-Notes von Steuerbote v0.15.1](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.1) zu erledigen.
- Briefbote v0.1.1: „Drucken“ in der Druckansicht druckt dasselbe PDF wie „PDF“. Logos drucken in der eingestellten Höhe als PNG, JPEG und SVG, auch ein SVG ohne Breite und Höhe; eine lange Rücksendeangabe verliert Postleitzahl und Ort nicht mehr. Jede Steuerzeile nennt Satz und Bemessungsgrundlage, auch mit den deutschen Steuervorlagen von ERPNext, und fehlt eine Pflichtangabe, sagt das Dokument oben, was fehlt. Entwürfe tragen „ENTWURF“, stornierte Belege „STORNIERT“, mit Chromium schräg über jeder Seite, mit wkhtmltopdf über der ersten, auch nach der Wandlung in PDF/A; dazu eine rechte Kante für alle Blöcke und eine breitere Spalte der Bezeichnung. Bekannt: Zahlen folgen dem Format der Site, nicht der Sprache des Dokuments, und die Wortlaute der Pflichthinweise warten auf die Prüfung durch eine Steuerberatung ([Release-Notes](https://github.com/encircle360-oss/briefbote/releases/tag/v0.1.1)).
- erpnext_pdf-on-submit v16.4.0: bettet die XML der E-Rechnung in die PDFs aller Belegarten ein, die das unterstützen, und kann das PDF in ein gewähltes Anhangfeld schreiben ([Release-Notes](https://github.com/alyf-de/erpnext_pdf-on-submit/releases/tag/v16.4.0)).
- banking v16.8.0: zeigt EBICS-Registrierungen ohne passenden EBICS-Benutzer und lässt sie entfernen, behebt Skonto-Beträge im Bankabgleich Beta und die Registrierung von EBICS-Benutzern nach Änderungen ([Release-Notes](https://github.com/alyf-de/banking/releases/tag/v16.8.0)).
- Der Site-Test verlangt für jeden Beleg von Briefbote und Steuerbote mit wkhtmltopdf und mit Chromium gleich viele Seiten. Er druckt eine Rechnung von Briefbote als Entwurf mit beiden Generatoren, wandelt sie mit dem Ghostscript des Images so in PDF/A-3, wie eu_einvoice es tut, und prüft, dass „ENTWURF“ danach noch auf den Seiten steht und quer über die Seite gemalt ist.
- [Betrieb](docs/betrieb.md#updates): Nach einem Update, sobald alle Dienste aus dem neuen Image laufen, `bench --site <site> clear-cache`. Während Dienste beider Images laufen, können die Namen der Asset-Bündel im gemeinsamen Cache auf die Dateien des anderen Images zeigen; der PDF-Generator auf Chromium-Basis meldet dann „Attempted Unauthorized File Access in PDF Generator“, und dem PDF fehlt das Druck-Stylesheet von Frappe. In dieser Zeit keine Belege anlegen.

## [16.61.0-1] - 2026-11-25

### Behoben

- PDFs mit Chromium setzen Text ohne Font-Hinting. Bisher rundete `chromium-headless-shell` die Breite jedes Zeichens einer eingebetteten Schrift auf ganze Pixel, und die Buchstaben standen ungleichmäßig weit auseinander: In den Formaten von Briefbote wich der Abstand zweier Ziffern um bis zu 5,11 % von der Breite ab, die die Schrift vorgibt, jetzt um 0,03 %, auf `linux/amd64` wie auf `linux/arm64`. Eine Einstellung in fontconfig wirkt darauf nicht, nur der Schalter `--font-render-hinting=none`, und Frappe nimmt keine eigenen Schalter an. Das Image legt deshalb an den Pfad von Chromium ein Skript, das das Programm mit diesem Schalter startet; `chromium_path` bleibt `/usr/lib/chromium/chromium-headless-shell`, siehe [Architektur](docs/architektur.md#chromium). Seitenzahlen der Formate von Briefbote ändern sich nicht, wkhtmltopdf ist nicht betroffen.
- Die Druckformate von Steuerbote v0.15.0 schlugen mit dem Generator Chromium auf Frappe v16.60.2 mit Fehler 500 fehl; ab dieser Revision drucken sie, weil Frappe v16.61.0 den Fehler behebt.

### Geändert

- Frappe v16.61.0 und ERPNext v16.61.0; HRMS bleibt auf v16.60.0, seinem neuesten Release. Mit der neuen ERPNext-Version beginnt die Revision wieder bei 1. Frappe v16.61.0 behebt unter anderem den Fehler 500 beim Drucken mit Chromium, wenn ein Druckformat `header-spacing` als Text setzt (Commit 26a97a00). Im Wartungsmodus lässt eine Site jetzt Lesen zu und lehnt nur Änderungen ab; `bench --site <site> set-config -p allow_reads_during_maintenance 0` stellt das bisherige Verhalten wieder her, siehe [Betrieb](docs/betrieb.md#updates). Alle Änderungen nennen die Release-Notes von [Frappe](https://github.com/frappe/frappe/releases/tag/v16.61.0) und [ERPNext](https://github.com/frappe/erpnext/releases/tag/v16.61.0).
- Der Site-Test druckt, was Benutzer drucken: Ein angemeldeter Benutzer lädt über nginx eine Ausgangsrechnung im Standard-Druckformat von ERPNext und je einen Beleg jedes Druckformats von Briefbote und Steuerbote als PDF herunter, mit wkhtmltopdf und mit Chromium. In den PDFs von Chromium misst er die Abstände zwischen Ziffern gegen die Breiten der Schrift, erlaubt sind 0,5 %. Bisher druckte er nur Briefbote und hätte weder die ungleichmäßigen Abstände noch den Fehler 500 von Steuerbote gefunden; beides zeigt er auf dem Stand von 16.60.0-16 an, siehe [Entwicklung](docs/entwicklung.md#lokaler-build-und-site-test).

## [16.60.0-16] - 2026-11-25

### Hinzugefügt

- [Briefbote v0.1.0](https://github.com/encircle360-oss/briefbote/releases/tag/v0.1.0), neu im Image: Druckformate für Geschäftsdokumente nach DIN 5008: Rechnung, Rechnungskorrektur, Stornorechnung und kaufmännische Gutschrift aus der Ausgangsrechnung, Gutschrift im Gutschriftsverfahren aus der Eingangsrechnung und Leistungsnachweis, siehe [Apps](docs/apps.md#briefbote). Briefbote kommt in `apps.json` vor Steuerbote; neue Sites bekommen es mit `--install-app briefbote` aus dem Beispiel, bestehende Sites mit `bench --site <site> install-app briefbote` nach dem Update.
- Der Site-Test prüft, dass nginx die Icons und Logos ausliefert, die die Hooks der Apps nennen, und druckt jedes Druckformat von Briefbote mit wkhtmltopdf und mit Chromium; jedes PDF muss den Beleg nennen und seine Schriften einbetten, in der eingebetteten Schrift Inter.
- Die Werkzeuge kennen Forks (`FORKS` in `germanized/apps.py`) mit Tags der Form `v16.2.2-encircle360.5`: `validate` und `release-check` nehmen sie an, `bump` lässt sie stehen, `check-versions` vergleicht sie mit den Releases des Originals, `readme --check` verlangt in ihrer Zeile einen Link auf das Original, und `summary` nennt sie in den Release-Notes. Eine App mit eigenen Versionsnummern darf vor ihrem ersten Release auf einen Branch zeigen; `release-check` lehnt das ab, und `bump` setzt den Branch auf das erste Release.

### Geändert

- Steuerbote v0.15.0: Bestätigung der USt-IdNrn. von Kunden und Lieferanten beim BZSt und über VIES, mit der Prüfung beim Buchen von Ausgangsrechnungen, die nach dem Update sofort aktiv ist (Lieferungen in Kz 41 und 42 ohne gültige Bestätigung vom Tag der Rechnung sperrt sie); die Steuer zu Umsätzen mit festem Steuersatz wahlweise wie gebucht; Verkäufe von Anlagegütern in Kz 81 und 86; ein gemeinsames Stylesheet aller Druckformate; die E-Bilanz mit ERiC 44.3.6.0 geprüft (nur „Prüfen“, nichts gesendet). Nach `bench migrate` sind die Schritte der Liste „Nach `bench migrate`“ in den [Release-Notes von Steuerbote v0.15.0](https://github.com/encircle360-oss/steuerbote/releases/tag/v0.15.0) zu erledigen, darunter „Vorgaben aktualisieren“ in Kontenzuordnung Umsatzsteuer und Bilanzzuordnung.
- Die Labels des Images nennen Hersteller (`vendor`), Autoren (`authors`), Projektseite (`url`) und Dokumentation (`documentation`).
- Das README fasst den Haftungsausschluss kürzer, mit Verweis auf die Abschnitte 7 und 8 der Apache License 2.0, Software Dritter, Betrieb und Datenschutz, nennt die Marken mit einem eigenen Hinweis und verweist unter „Maintainer“ auf encircle360.com.
- erpnext_germany kommt vorübergehend aus dem Fork [encircle360-oss/erpnext_germany](https://github.com/encircle360-oss/erpnext_germany), Tag `v16.2.2-encircle360.5`: v16.2.2 mit der Korrektur aus [alyf-de/erpnext_germany#148](https://github.com/alyf-de/erpnext_germany/pull/148), ohne die der geplante Job der Prüfung der USt-IdNr. nicht mehr vorankommt, sobald ein Kunde oder Lieferant eine USt-IdNr. hat, die sich nicht lesen lässt. Sobald ein Release von erpnext_germany die Korrektur enthält, zeigt `apps.json` wieder auf alyf-de/erpnext_germany. Der Name in bench bleibt `erpnext_germany`; bestehende Sites brauchen nach dem Update wie immer `bench migrate`.

## [16.60.0-15] - 2026-11-25

### Geändert

- Steuerbote v0.14.0: Die Umsatzsteuer-Voranmeldung ordnet Ausgangsrechnungen nach ihrem Leistungsdatum dem Zeitraum zu, ein Patch setzt das als Vorgabe in vorhandenen Einstellungen, und Belege für abgegebene Zeiträume erscheinen in „Nach der Abgabe geändert“; Erwerbe und Leistungen nach § 13b UStG auf Aufwandskonten bekommen ihre Bemessungsgrundlage, § 13b-Leistungen gehen nach dem Sitz des Leistenden in Kz 46 oder Kz 84; Start mit Steuerbote im laufenden Betrieb mit dem neuen Beleg „Voranmeldung vor Steuerbote“. Nach `bench migrate` bekommt die Kontenzuordnung Umsatzsteuer die neuen Spalten über „Vorgaben aktualisieren“.

## [16.60.0-14] - 2026-11-24

### Geändert

- Steuerbote v0.13.0: Tabellen aller Belege zeigen Beträge und ihre Spaltenköpfe vollständig; neue Bilder im README.
- Das Image enthält nur noch die Node.js-Pakete, die nach dem Build geladen werden: Socket.IO mit seinen Abhängigkeiten, die Bibliotheken, die der Browser aus `/assets/<app>/node_modules` lädt, und was das Speichern eines Website Themes braucht (`sass` und die Pakete, die das SCSS der Apps einbindet, etwa Bootstrap). Die `node_modules` der Oberflächen in den Apps und die Build-Werkzeuge in `node_modules` der Apps fallen weg, rund 2,5 GB, und mit ihnen die Schwachstellen, die Scanner darin melden. `bench build` und `bench get-app` im Container und Bundles von Frappe Studio gehen damit nicht mehr; die Seite `/attribution` und die SBOM von Frappe nennen für die entfernten Pakete keine Lizenz mehr, und Bibliotheken, die gebündelt in den Assets stecken, etwa Vue, sieht der Scan des Images nicht mehr, siehe [Architektur](docs/architektur.md#nodejs-pakete-nach-dem-build).
- Der Site-Test startet den Socket.IO-Server, lädt die Realtime-Handler der Apps, prüft, dass nginx die Bibliotheken aus `node_modules` ausliefert und die Verzeichnisse darunter im Image liegen, die die Assets nennen, und speichert ein eigenes Website Theme.
- [Entwicklung](docs/entwicklung.md#ci) nennt, wie lange eine Veröffentlichung je Plattform dauert.

## [16.60.0-13] - 2026-11-24

### Hinzugefügt

- Image für `linux/arm64`. Neue Tags nennen einen Index mit einem Image für `linux/amd64` und einem für `linux/arm64`, und Docker wählt das passende; die Tags bis 16.60.0-12 bleiben Images nur für `linux/amd64`. Die CI baut jede Plattform nativ, `linux/arm64` auf `ubuntu-26.04-arm`, und lässt den Site-Test und den Scan auf jeder laufen; veröffentlicht wird erst, wenn beide bestanden haben, und ein Schritt prüft, dass der Index genau die getesteten Images nennt. Die Herkunftsangabe gilt dem Index, jedes Release bekommt eine SBOM je Plattform. ERiC für Steuerbote gibt es nur für Linux x86_64: Prüfen, Testsenden und Senden über ERiC gehen weiter nur mit `linux/amd64`, die Abgabe als XML-Datei über Mein ELSTER braucht ERiC nicht.
- Der Site-Test erzeugt je ein PDF mit wkhtmltopdf und mit Chromium, dem vorgegebenen Generator von Frappe 16, und setzt dafür `chromium_path` wie das Beispiel für docker compose. Bisher erzeugte er kein PDF, und wkhtmltopdf und Chromium sind auf jeder Plattform eigene Programme.

### Geändert

- Steuerbote v0.12.0: Prüfliste für die Steuerberatung mit 105 Punkten, die vor der ersten echten Abgabe zu klären sind, und was davon heute eine Abgabe anhält; Befund der E-Bilanz, wenn die Bilanzzuordnung eine andere Version der HGB-Taxonomie nennt, mit dem Weg über „Auf neue Taxonomie heben“ oder die Version der Zuordnung; Bilder aller Belege aus den Browsertests im README. Darin auch Steuerbote v0.11.0, das in keinem Release war: Die Einrichtung füllt leere Zuordnungen mit den Vorgaben, „Vorgaben aktualisieren“ vermerkt die Vorgaben nur mit ausdrücklicher Entscheidung als übernommen, Beschreibungen und Dokumentation sind auf dem Stand aller Module.
- `examples/compose.yaml` legt keine Plattform mehr fest, Docker wählt das Image passend zum Rechner. Wer ERiC nutzt, betreibt alle Dienste aus dem Image auf `linux/amd64`, in einem Kubernetes-Cluster mit Knoten beider Plattformen per `kubernetes.io/arch: amd64` im `nodeSelector`, siehe [Apps](docs/apps.md#steuerbote).
- Die CI baut das Image je Plattform nur noch einmal und schiebt es im selben Build per Digest ohne Tag in die Registry; die Tags bekommt der Digest erst nach dem Site-Test und einer Prüfung, dass er das getestete Image ist. Bisher baute der Push ein zweites Mal und konnte dabei Schichten eines gleichzeitigen Release-Laufs aus dem gemeinsamen Cache nehmen; die Prüfung schlug dann erst fehl, als die Tags schon gesetzt waren.
- Die Herkunftsangabe nennt neben dem Index auch die Images beider Plattformen. `gh attestation verify` prüft damit auch den Digest einer Plattform, etwa `oci://ghcr.io/encircle360-oss/erpnext_germanized@sha256:<digest>`; bisher fand es dafür keine Herkunftsangabe.
- Der wöchentliche Scan von `latest` läuft je Plattform, `linux/arm64` in der neuen Kategorie `trivy-image-latest-arm64` von Code Scanning; `linux/amd64` behält `trivy-image-latest`. Solange `latest` kein Image für `linux/arm64` hat, endet dieser Scan mit einem Hinweis.
- Das `Containerfile` prüft das Paket von wkhtmltopdf vor der Installation gegen seine SHA-256-Summe, je Plattform in `WKHTMLTOPDF_SHA256_AMD64` und `WKHTMLTOPDF_SHA256_ARM64`.
- Veröffentlichungen bauen die Stufe `base` ohne Cache, die Debian-Pakete wie nginx und Chromium sind damit auf dem Stand jedes Builds. Bisher kamen sie aus dem Cache und blieben so alt wie dessen erster Build; Pull Requests nutzen den Cache weiter.
- README, [Apps](docs/apps.md) und [Roadmap](docs/roadmap.md) nennen den heutigen Umfang von Steuerbote von der Umsatzsteuer-Voranmeldung bis zu E-Bilanz und Jahresabschluss, statt „zuerst die Umsatzsteuer-Voranmeldung“; die Links auf die Dokumentation von Steuerbote und banking zeigen auf die gepinnten Tags.

## [16.60.0-12] - 2026-11-24

### Geändert

- Steuerbote v0.10.0: HGB-Taxonomie 6.10 neben 6.9 (Einrichtung beider Pakete, E-Bilanz je Wirtschaftsjahr, Regeln und Arelle-Prüfung, Vorgaben der Bilanzzuordnung für 6.10, „Auf neue Taxonomie heben“, Kontennachweis nach 6.10).

## [16.60.0-11] - 2026-11-24

### Geändert

- Steuerbote v0.9.0: Zusammenspiel der Jahresmeldungen (E-Bilanz speist Anlage GK Zeile 11 und KSt 1 F Zeilen 17/18 der Körperschaftsteuererklärung, Vergleich von E-Bilanz und festgestelltem Jahresabschluss, Umsatzhinweis der Umsatzsteuererklärung, durchgehend getesteter Jahreslauf), Wirtschaftsjahre des eigenen Unternehmens bevorzugt, Dokumentation und Sicherheitshinweise auf dem Stand aller Belege.

## [16.60.0-10] - 2026-11-24

### Geändert

- Steuerbote v0.8.0: Belege „E-Bilanz“ (Positionen der Taxonomie 6.9, Kontennachweis, Anlagenspiegel, Überleitung, XBRL, Übermittlung als Simulation) und „Jahresabschluss“ (Größenklasse, Feststellung, Vorschau der Offenlegung, XBRL für das Unternehmensregister); Vorgaben der Bilanzzuordnung für SKR03 und SKR04; Seitenleiste in Gruppen mit Icons und Arbeitsbereich mit allen Jahresmeldungen; Jahrgang 2027 für Voranmeldung und USt 1 H (vorläufig); Plattformprüfung der ERiC-Einrichtung; Dokumentation.

## [16.60.0-9] - 2026-11-23

### Geändert

- Steuerbote v0.7.0: Belege „Körperschaftsteuererklärung“ und „Gewerbesteuererklärung“ (vorläufig aus den Jahresdokumentationen 2025) mit Rückstellungsvorschlag und Kontennachweis; „Bilanzzuordnung“ je Unternehmen für E-Bilanz und Offenlegung mit Salden aus dem Hauptbuch; Kern der E-Bilanz mit Instanz, Nutzdaten und Simulation; XBRL-Datei der Offenlegung für das Unternehmensregister mit geführtem Upload; Leser der Jahresdokumentationen und Jahresprüfung aller Datenarten.

## [16.60.0-8] - 2026-11-23

### Geändert

- Steuerbote v0.6.0: Seite „Steuerbote einrichten“ mit Vorgaben, „Vorgaben aktualisieren“ und Export/Import der Kontenzuordnung; Jahresmeldungen mit „Einstellungen Jahresmeldungen“, dem Beleg „Umsatzsteuererklärung“ (USt 2 A 2026) samt Druckformat und Übermittlung als Simulation, der Kontenzuordnung Ertragsteuern mit Vorgaben für SKR03 und SKR04 und den Fristen der Jahresmeldungen in „Offene Fristen“; Rechenkerne für Körperschaftsteuer, Gewerbesteuer, Jahresabschluss nach HGB und XBRL mit Taxonomie 6.9; ERiC-Datenarten für Erklärungen und Bilanz, Versionsprüfung mit den Bibliotheksversionen aus den öffentlichen Versionsinformationen.

## [16.60.0-7] - 2026-11-23

### Geändert

- Steuerbote v0.5.0: „Steuervorlagen prüfen“ in der Kontenzuordnung, Abgleich der Voranmeldung mit Sales Register und Purchase Register (Abweichungen brauchen eine Erklärung vor der Abgabe), „USt-IdNrn. prüfen“ und Hinweise zu ungeprüften, veralteten und ungültigen Nummern an der Voranmeldung, wöchentliche Prüfung der ERiC-Laufzeiten gegen die öffentliche Mindestversionsliste von ELSTER mit Benachrichtigung der System Manager, gesperrte Entwürfe ohne Berechnen und Verwerfen; Steuerbote unterstützt die Jahre ab 2026.

## [16.60.0-6] - 2026-11-21

### Geändert

- Steuerbote v0.4.0: Zusammenfassende Meldung über ERiC (Datenart ZMDO, Teilnehmernummer in den Einstellungen, Laufzeitprüfung mit Plugin-Check), beobachtete Konten mit Stufe „Hinweis“, zwei Runden der Sicherheitsprüfung (Speichern über die API ändert keine berechneten Werte mehr, Dateischutz für Übermittlungen und USt-IdNr.-Nachweise, Zertifikat und PIN an Benutzer und Beleg gebunden, ERiC-Worker in privatem Verzeichnis) und ihre Reste, 28 Browsertests in der CI. Für Betreiber: Pfad und SHA-256 des ERiC-Archivs stehen jetzt in der `common_site_config.json` der Bench (`bench set-config -g steuerbote_eric_archive …`, `steuerbote_eric_archive_sha256 …`), nicht mehr in den ERiC-Einstellungen; Steuerbote verlangt Frappe ab 16.54.0, das Image hat v16.60.2.

### Hinzugefügt

- Ideen-Dokument [Verfahrensdokumentation](docs/ideen/verfahrensdokumentation.md): Recherche, Zielbild und Ausbauplan für eine App, die die GoBD-Verfahrensdokumentation aus einer Site erzeugt; noch nicht umgesetzt.

## [16.60.0-5] - 2026-11-21

### Geändert

- Steuerbote v0.3.0: Dauerfristverlängerung über ERiC, ZM-XML für ERiC, Fristenkalender mit Erinnerungen, Jahrgänge als Daten, Kz 70, Datenlieferant aus dem Unternehmen, Proxy für ERiC, Standard-Druckformate.

## [16.60.0-4] - 2026-11-21

### Geändert

- Steuerbote v0.2.0: Zusammenfassende Meldung mit CSV für Mein ELSTER und USt-IdNr.-Prüfung beim BZSt, Dauerfristverlängerung als Beleg.

## [16.60.0-3] - 2026-11-20

### Geändert

- Steuerbote v0.1.3: „Steuern“ steht in der Leiste von ERPNext hinter Rechnungswesen, mit eigenem Logo und Eintrag für den App-Umschalter.

## [16.60.0-2] - 2026-11-18

### Geändert

- Steuerbote v0.1.2: stornierte Belege erscheinen im Bericht „UStVA Kennzahlen“ mit „Storniert“ statt eines Drucklinks, Hinweise enden nach Namen mit Punkt mit genau einem Punkt.
- `python -m germanized` startet auch mit Python 3.12 und 3.13, weil `tags.py` seine Annotationen verzögert auswertet; unterstützt bleibt Python 3.14.
- Das erste `FROM` pinnt das Basis-Image `python:3.14-slim-trixie` zusätzlich per Digest, damit Dependabot auch neue Builds desselben Tags vorschlägt.
- Das Label `org.opencontainers.image.licenses` verbindet als SPDX-Ausdruck die Lizenz des Rezepts mit denen der Apps im Image, `Apache-2.0 AND MIT AND GPL-3.0-only AND GPL-3.0-or-later AND AGPL-3.0-or-later`; das Rezept selbst bleibt unter Apache-2.0.
- Ein Image veröffentlichen nur noch Pushes auf `main` und von Release-Tags, im Job „Build, test and publish“ des Workflows Image. Pull Requests, Läufe von Hand und Forks bauen und testen im Job „Build and test“, dessen Token nur den Scan hochladen darf; beide Jobs teilen die Composite Action `.github/actions/build-and-test`.
- Bewegliche Tags gehen nur vorwärts: Eine spätere Revision einer älteren ERPNext-Version bekommt ihr volles Tag und das Tag ihrer ERPNext-Version, nimmt aber `16` und `latest` keinem neueren Release weg.
- Dependabot aktualisiert auch die Actions der Composite Action und die Hooks von pre-commit, diese im selben Pull Request wie `requirements-dev.txt`; ein Test hält ruff und zizmor an beiden Stellen auf derselben Version.
- Dokumentation nach einem Review berichtigt: Das Beispiel für das Helm-Chart von Frappe setzt Storage Class und Datenbank und ist gegen das Chart 8.0.93 geprüft, dazu Hinweise auf `chromium_path` und darauf, dass `jobs.migrate` den Wartungsmodus auch nach einem Fehler ausschaltet. Die Apps nennen die Oberfläche wie die deutsche Übersetzung der gepinnten Versionen, etwa „Spesenabrechnung“ und „Anhänge anfügen“, und banking v16.6.4 erstellt SEPA-Zahlungsaufträge nur als XML-Datei. Steuerbote veröffentlicht Releases, die der Workflow App versions vorschlägt, und die Version von Frappe steht nur noch in `FRAPPE_BRANCH` und im README. Berichtigt sind außerdem Rundungsmethoden, Dienstreise-Regionen, PDF-Generatoren, der Scan der Konfiguration mit trivy und die Queue der Prüfung der USt-IdNr.

## [16.60.0-1] - 2026-11-18

### Hinzugefügt

- Erste Distribution: ein Image mit Frappe v16.60.2, ERPNext v16.60.0, HRMS v16.60.0, erpnext_germany v16.2.2, erpnext_datev v16.0.2, eu_einvoice v16.4.0, erpnext_pdf-on-submit v16.3.1, banking v16.6.4 und Steuerbote v0.1.1, in dieser Reihenfolge installiert.
- Rezept aus `images/custom/Containerfile` von frappe_docker v4.2.0 auf Python 3.14 und Debian trixie, mit Node.js 24, wkhtmltopdf 0.12.6.1-3, Chromium und zusätzlich Ghostscript für die PDF/A-3-Rechnungen von eu_einvoice.
- `apps.json` als einzige Liste der Apps, jede auf ein Release-Tag gepinnt.
- `build.sh` für den lokalen Build mit denselben Eingaben wie in der CI.
- Werkzeuge `python -m germanized`: `validate`, `tags`, `release-check`, `summary`, `check-versions`, `bump` und `readme`, mit 100 % Testabdeckung.
- Site-Test `tests/site/run.sh`, der alle Apps auf einer frischen Site installiert und Backend und nginx prüft.
- CI mit den Workflows Tests, Linters, Security, Image, Release und App versions. Pushes auf `main` veröffentlichen die Image-Tags `main` und `main-<sha7>`, ein Release-Tag wie `v16.60.0-1` die Tags `16.60.0-1`, `16.60.0`, `16` und `latest`.
- Beispiel für docker compose in `examples/compose.yaml`.
- Dokumentation zu Architektur, Betrieb, Versionierung, Apps, Entwicklung und Roadmap, dazu Regeln für Beiträge, Coding-Agenten und Sicherheit sowie Vorlagen für Issues und Pull Requests.
