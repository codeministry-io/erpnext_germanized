<div align="center">

<img src="docs/bilder/erp-germany-logo.svg" alt="" width="88" height="88">

# ERP-Germany

**Digitale Souveränität für deutsche Unternehmen.**

Freies ERP auf Basis von ERPNext: Buchhaltung, Steuermeldungen an ELSTER, E-Rechnung und Bankabgleich in eigener Hand, als fertiges Container-Image.

[![Tests](https://github.com/encircle360-oss/erp-germany/actions/workflows/tests.yml/badge.svg)](https://github.com/encircle360-oss/erp-germany/actions/workflows/tests.yml)
[![Build](https://github.com/encircle360-oss/erp-germany/actions/workflows/build.yml/badge.svg)](https://github.com/encircle360-oss/erp-germany/actions/workflows/build.yml)
[![Security](https://github.com/encircle360-oss/erp-germany/actions/workflows/security.yml/badge.svg)](https://github.com/encircle360-oss/erp-germany/actions/workflows/security.yml)
[![Release](https://img.shields.io/github/v/release/encircle360-oss/erp-germany?label=Release&color=blue)](https://github.com/encircle360-oss/erp-germany/releases/latest)
[![Letzter Commit](https://img.shields.io/github/last-commit/encircle360-oss/erp-germany?label=Letzter%20Commit)](https://github.com/encircle360-oss/erp-germany/commits/main)
[![Lizenz](https://img.shields.io/github/license/encircle360-oss/erp-germany?label=Lizenz)](LICENSE)
[![Image](https://img.shields.io/badge/ghcr.io-erp--germany-blue?logo=docker&logoColor=white)](https://github.com/encircle360-oss/erp-germany/pkgs/container/erp-germany)
[![ERPNext 16](https://img.shields.io/badge/ERPNext-16-0089FF)](https://github.com/frappe/erpnext)
[![Matrix](https://img.shields.io/badge/Matrix-Chat%20beitreten-0dbd8b?logo=matrix&logoColor=white)](https://matrix.to/#/#oss:encircle360.com)

[Enthaltene Apps](#enthaltene-apps) · [Schnellstart](#schnellstart) · [Im Einsatz bei](#im-einsatz-bei) · [Dokumentation](#dokumentation) · [Community](#mitwirken-und-community)

<a href="docs/bilder/boten-team.svg"><img src="docs/bilder/boten-team.svg" width="820" alt="Bankbote, Automatisierungsbote, Steuerbote und Briefbote reichen ihre Arbeit von Hand zu Hand weiter: Kontoauszug, Regel, Steuermeldung und Briefe"></a>

Die Boten für digitale Souveränität in deutschen Unternehmen: [Bankbote](https://github.com/encircle360-oss/bankbote), [Automatisierungsbote](https://github.com/encircle360-oss/automatisierungsbote), [Steuerbote](https://github.com/encircle360-oss/steuerbote) und [Briefbote](https://github.com/encircle360-oss/briefbote) arbeiten Hand in Hand.

<table width="820">
  <tr>
    <td align="center" valign="bottom" width="336">
      <a href="https://raw.githubusercontent.com/encircle360-oss/steuerbote/v0.17.1/docs/bilder/voranmeldung.png"><img src="https://raw.githubusercontent.com/encircle360-oss/steuerbote/v0.17.1/docs/bilder/voranmeldung.png" width="336" alt="Umsatzsteuer-Voranmeldung Oktober 2026 nach Berechnen: die Kennzahlen 81, 46, 47, 21, 67 und 83 mit Betrag laut Vordruck, Korrektur und gemeldetem Betrag, darunter die Summen mit Umsatzsteuer, Vorsteuer und Kz 83, bereit zur Abgabe"></a><br>
      <sub><a href="https://github.com/encircle360-oss/steuerbote">Steuerbote</a>: ELSTER</sub>
    </td>
    <td align="center" valign="bottom" width="200">
      <a href="https://raw.githubusercontent.com/encircle360-oss/briefbote/v0.5.0/docs/bilder/beispiele/rechnung.png"><img src="https://raw.githubusercontent.com/encircle360-oss/briefbote/v0.5.0/docs/bilder/beispiele/rechnung.png" width="148" alt="Rechnung RE-2026-0117 an die Kunde Muster AG mit Logo, Rücksendeangabe, Anschriftfeld und Informationsblock mit Bestellung, Leistungszeitraum und USt-IdNr., vier Positionen zu 19 % und 7 %, Nettobetrag, Umsatzsteuer je Satz und Gesamtbetrag, Zahlungsaufforderung mit Fälligkeit und 2 % Skonto, im Fuß Anschrift, Kontakt, Register und Geschäftsführung, USt-IdNr. und Bankverbindung"></a><br>
      <sub><a href="https://github.com/encircle360-oss/briefbote">Briefbote</a>: Druckformate</sub>
    </td>
    <td align="center" valign="bottom" width="279">
      <a href="https://raw.githubusercontent.com/encircle360-oss/bankbote/v0.18.0/docs/bilder/abgleich-ein-kandidat.png"><img src="https://raw.githubusercontent.com/encircle360-oss/bankbote/v0.18.0/docs/bilder/abgleich-ein-kandidat.png" width="279" alt="Der Bankabgleich mit der Liste der Banktransaktionen nach Fundlage gruppiert, ein Zahlungseingang über 1.190,00 € mit markierter Rechnungsnummer im Text und markierter IBAN, ein Kandidat, die Ausgangsrechnung RE-2027-0003 mit bestätigter Nummer, Betrag, IBAN, Frist und Name, daneben der Druck dieser Rechnung"></a><br>
      <sub><a href="https://github.com/encircle360-oss/bankbote">Bankbote</a>: Bankabgleich</sub>
    </td>
  </tr>
</table>

<sub>Die Bilder stammen aus den enthaltenen Apps und zeigen erfundene Beispieldaten.</sub>

</div>

> **Status: erstes Release, frühes Stadium.** Das Image `ghcr.io/encircle360-oss/erp-germany:16.64.1-8` enthält alle Apps aus der Tabelle unten und besteht den Site-Test der CI. Es ist für Tests und erste Installationen gedacht; Rückmeldungen über Issues, Discussions oder Matrix sind willkommen, siehe [Roadmap](docs/roadmap.md).

ERP-Germany ist ERPNext für deutsche Unternehmen als fertiges Container-Image: Frappe, ERPNext und HRMS mit Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote und Automatisierungsbote, dazu Frappe Insights und Frappe CRM sowie die deutschen Apps von ALYF, in einem versionierten Image für die GitHub Container Registry. In ERPNext zeigt sich die Distribution selbst: Der Arbeitsbereich „ERP-Germany“ nennt die Version des Images und die Apps der Site, siehe [Apps](docs/apps.md#erp-germany).

Steuermeldungen an ELSTER übernimmt die enthaltene App [Steuerbote](https://github.com/encircle360-oss/steuerbote): Umsatzsteuer-Voranmeldung, Dauerfristverlängerung und Zusammenfassende Meldung, Umsatzsteuer-, Körperschaftsteuer- und Gewerbesteuererklärung und E-Bilanz, dazu den Jahresabschluss mit der Offenlegung für das Unternehmensregister. Die Übermittlung über ERiC geht nur mit `linux/amd64`. Steuerbote verweist in seinem README umgekehrt auf dieses Image.

Druckformate für Geschäftsdokumente nach DIN 5008 bringt die enthaltene App [Briefbote](https://github.com/encircle360-oss/briefbote): Angebot, Auftragsbestätigung, Proforma- und Anzahlungsrechnung, Lieferschein, Packliste, Rechnung mit Schlussrechnung, Rechnungskorrektur, Stornorechnung und kaufmännischer Gutschrift, Leistungsnachweis, Mahnung, Zahlungsbestätigung, Quittung, Zahlungsavis, Anfrage, Bestellung, Lieferantenrücksendung, die Gutschrift im Gutschriftsverfahren und den Geschäftsbrief, siehe [Apps](docs/apps.md#briefbote).

Elektronische Kontoauszüge bringt die enthaltene App [Bankbote](https://github.com/encircle360-oss/bankbote) als eigenen Beleg Kontoauszug (Bank Statement) an das Bankkonto eines Unternehmens. Liefern kann sie der Dienst Bankbote Connector aus demselben Repository, der sie von einem Hibiscus Server liest und nicht im Image ist; ohne ihn tut die App nichts von selbst. An die App liefert der Connector ab v0.4.0 für jedes Ziel, das `statement-mode` auf `document` setzt; vorgegeben bleibt `attachment`, also Auszüge als private Anhänge am Bankkonto ohne die App. Ab v0.8.0 bringt die App mit der Seite Bankabgleich ein eigenes Abgleichwerkzeug für Banktransaktionen mit, das nur bucht, wenn eine Person bestätigt. Bei der Installation und bei jedem `bench migrate` gibt die App ihrer Rolle `Bankbote` Rechte auf Bank Transaction und Bank Account, deren Rechte damit auf der Site angepasst sind, siehe [Apps](docs/apps.md#bankbote).

Geschäftsvorfälle in ERPNext nach Regeln automatisieren soll die optionale App [Automatisierungsbote](https://github.com/encircle360-oss/automatisierungsbote): Jede Entscheidung durchläuft feste Prüfungen, landet in einer Prüfliste, wenn sie nicht sicher ist, und wird in einem Entscheidungsprotokoll festgehalten; das erste Paket bucht aus Bank- und PayPal-Daten. Nach ihrem README steht die App vor 1.0, und ihr erster produktiver Einsatz steht noch bevor: Sie entscheidet gebuchte Banktransaktionen und eingehende Belege nach Regeln, eine neue Regel beginnt im Modus Schatten, und ohne eine Person wird nichts ausgeführt, bis das Unternehmen die automatische Ausführung erlaubt. Sie ist optional, und die Beispiele installieren sie nicht, siehe [Apps](docs/apps.md#automatisierungsbote).

## Was ERP-Germany ist

- **Ein Image.** Frappe, ERPNext, HRMS, die Apps von ALYF, Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote, Insights, CRM und Automatisierungsbote stecken zusammen in `ghcr.io/encircle360-oss/erp-germany`. Backend, Frontend, Websocket, Worker und Scheduler starten aus demselben Image mit unterschiedlichen Befehlen, wie bei den Images von [frappe_docker](https://github.com/frappe/frappe_docker).
- **Deutsche Apps.** Registerangaben, Prüfung der USt-IdNr., Summen- und Saldenliste, DATEV-Export, E-Rechnungen nach XRechnung und ZUGFeRD, Bankanbindung, elektronische Kontoauszüge, die Steuermeldungen an ELSTER von der Umsatzsteuer-Voranmeldung bis zur E-Bilanz und Druckformate nach DIN 5008 kommen als eigene Apps dazu, siehe [Enthaltene Apps](#enthaltene-apps).
- **Versionen aus `apps.json`.** Jede App ist auf ein Release-Tag gepinnt, nie auf einen Branch. `apps.json` ist die einzige Liste der Apps. Das Tag von Frappe steht als Vorgabe von `FRAPPE_BRANCH` im `Containerfile`.
- **Updates durch Tag-Wechsel.** Ein Update ist ein anderes Image-Tag und danach `bench migrate`. Sites, Dateien und Datenbank liegen in Volumes und bleiben erhalten.
- **Flow ohne Handgriffe.** Im Container des Webservers startet das Image den Flow-Server von Frappe, den das Agenten-Modul Flow ab Frappe v16.60.0 braucht, und startet ihn neu, wenn er endet, auch nach jedem Neustart des Containers. Mit docker compose erreichen ihn auch Worker und Scheduler; auf Kubernetes mit dem Helm-Chart nur der Pod des Webservers. `ERP_GERMANY_FLOW_SERVER=off` schaltet das ab, siehe [Betrieb](docs/betrieb.md#flow-server).
- **Site-Test in der CI.** Vor jeder Veröffentlichung installiert die CI alle Apps auf einer frischen Site, druckt mit wkhtmltopdf und mit Chromium die Formate von ERPNext, Briefbote und Steuerbote und prüft, dass das Backend antwortet. Ein Image, das den Test nicht besteht, wird nicht veröffentlicht.
- **SBOM und Provenance.** Zu jedem veröffentlichten Image erzeugt die CI eine Stückliste der enthaltenen Pakete (SBOM) und eine signierte Herkunftsangabe (Build Provenance), die `gh attestation verify` prüft.
- **`linux/amd64` und `linux/arm64`.** Releases nach 16.60.0-12 und `main` gibt es für beide Plattformen: Ihre Tags nennen einen Index mit je einem Image, und Docker wählt das passende. Die Releases bis 16.60.0-12 gibt es nur für `linux/amd64`. Die CI baut jede Plattform nativ und lässt den Site-Test auf jeder laufen. ERiC für Steuerbote gibt es nur für Linux x86_64: Prüfen, Testsenden und Senden über ERiC gehen nur mit `linux/amd64`, die Abgabe als XML-Datei über Mein ELSTER geht auch mit `linux/arm64`, siehe [Steuerbote](docs/apps.md#steuerbote).

## Enthaltene Apps

Frappe ist das Framework unter allen Apps. Die Apps stehen in der Reihenfolge von `apps.json`, in der sie auch installiert werden. Zuletzt steht erp_germany, die App dieses Repositories: Das Image baut sie aus diesem Repository, das selbst die App ist, statt aus `apps.json`, und ihre Version folgt dem Release des Images, siehe [Versionierung](docs/versionierung.md#die-app-erp_germany). Auf einer eigenen Bench holt man sie mit `bench get-app https://github.com/encircle360-oss/erp-germany`, siehe [Apps](docs/apps.md#erp-germany).

| App | Version | Zweck | Lizenz |
|---|---|---|---|
| [frappe](https://github.com/frappe/frappe) | v16.68.0 | Full-Stack-Webframework mit Python und MariaDB, auf dem ERPNext und alle anderen Apps laufen. | MIT |
| [erpnext](https://github.com/frappe/erpnext) | v16.64.1 | ERP-System mit Buchhaltung, Auftragsabwicklung und Lager, Fertigung, Anlagenverwaltung und Projekten. | GPL-3.0 |
| [hrms](https://github.com/frappe/hrms) | v16.62.0 | Personal und Lohn (Frappe HR) mit Mitarbeiterverwaltung, Urlaub und Anwesenheit, Spesen, Leistungsbeurteilung und Gehaltsabrechnung. | GPL-3.0 |
| [erpnext_germany](https://github.com/alyf-de/erpnext_germany) | v16.7.0 | Deutsche Anpassungen wie Summen- und Saldenliste, Zusammenfassende Meldung, Registerangaben, Prüfung der USt-IdNr., Geschäftsbriefe, Dienstreisen und GDPdU-Export. | GPL-3.0 |
| [erpnext_datev](https://github.com/alyf-de/erpnext_datev) | v16.1.0 | Schickt Belege beim Buchen per E-Mail an DATEV Unternehmen Online und exportiert Buchungen im DATEV-CSV-Format. | GPL-3.0 |
| [eu_einvoice](https://github.com/alyf-de/eu_einvoice) | v16.5.0 | Erstellt und liest E-Rechnungen im Format UN/CEFACT CII in den Profilen BASIC, EN 16931, EXTENDED und XRECHNUNG, außer bei XRECHNUNG auch eingebettet in ein PDF (ZUGFeRD, Factur-X). | GPL-3.0-or-later |
| [erpnext_pdf-on-submit](https://github.com/alyf-de/erpnext_pdf-on-submit) | v16.4.0 | Erzeugt beim Buchen eines Belegs ein PDF und hängt es an den Beleg. | GPL-3.0-or-later |
| [banking](https://github.com/alyf-de/banking) | v16.9.0 | Holt Bankumsätze per EBICS in ERPNext, erstellt SEPA-Zahlungsaufträge und gleicht Umsätze mit Belegen ab, wobei EBICS ein Abonnement bei ALYF braucht und der Abgleich nicht; optional, die Beispiele installieren es nicht. | GPL-3.0 |
| [insights](https://github.com/frappe/insights) | v3.52.2 | Auswertungen (Business Intelligence) mit Abfragen ohne SQL, Diagrammen und Dashboards; die Standard-Dashboards von ERPNext und HRMS öffnen in ihrer Fassung für Insights. | AGPL-3.0 |
| [crm](https://github.com/frappe/crm) | v16.10.0 | CRM für Vertriebsteams mit Leads, Deals, Kanban-Ansicht und Telefonie über Twilio und Exotel; optional, die Beispiele installieren es nicht. | AGPL-3.0 |
| [bankbote](https://github.com/encircle360-oss/bankbote) | v0.18.0 | Elektronische Kontoauszüge als private PDF-Dateien am Bankkonto eines Unternehmens (Beleg Kontoauszug, Bank Statement), dazu die Rolle `Bankbote` für den Dienstbenutzer und die API, über die der Bankbote Connector die Auszüge von einem Hibiscus Server liefert, wenn ein Ziel `statement-mode: document` setzt; ohne den Connector tut die App nichts von selbst. Dazu die Seite Bankabgleich, auf der eine Person Banktransaktionen mit vorgeschlagenen Belegen, Vorschau und Skonto bucht und abgleicht. Gibt der Rolle Rechte auf Bank Transaction und Bank Account, deren Rechte damit auf der Site angepasst sind; vor 1.0, der erste produktive Einsatz steht noch bevor. | AGPL-3.0-or-later |
| [forderungsbote](https://github.com/encircle360-oss/forderungsbote) | v0.1.0 | Der Anspruch nach der Rechnung: SEPA-Lastschriftmandate mit Gläubiger-Identifikationsnummer und der Markierung „Per SEPA-Lastschrift eingezogen“ an der Zahlungsart, Mahnung nach Stufen mit ERPNexts Mahnung (Dunning) und Mahnart (Dunning Type) sowie Verzugszinsen aus einem Basiszinssatz mit Datum; braucht ERPNext ab 16.64.1 und Frappe ab 16.63.0, Alpha, noch in Entwicklung und nicht einsatzfähig. | AGPL-3.0-or-later |
| [versandbote](https://github.com/encircle360-oss/versandbote) | v0.1.1 | Versendet Belege nach Regeln: Eine Versandregel (Dispatch Rule) schickt einen Beleg beim Buchen oder auf Anforderung per E-Mail an den Kontakt des Belegs, ein Feld oder feste Adressen, mit gespeicherter Datei oder Druckformat und dem Text einer E-Mail-Vorlage; jeder Versand hinterlässt einen Versand (Dispatch) mit Empfängern, Prüfsumme der Anhänge, Versuchen und Status; Alpha, noch in Entwicklung und nicht einsatzfähig. | AGPL-3.0-or-later |
| [kanzleibote](https://github.com/encircle360-oss/kanzleibote) | v0.1.1 | Übergibt die Buchhaltung eines Unternehmens an seine Steuerkanzlei: je Unternehmen und Zeitraum eine Übergabe (Handover) mit dem Buchungsstapel im DATEV-Format, den Belegbildern und einer Beleg-ID je Beleg, die jede Buchung mit ihrem Bild verknüpft, gebaut aus den gebuchten Belegen und Hauptbucheinträgen von ERPNext; die Kanzlei lädt gebuchte Übergaben auf einer eigenen Seite herunter. Braucht Frappe und ERPNext ab 16.52.0 und das unveränderliche Hauptbuch; Connector und Desktop aus demselben Repository sind nicht im Image. Vor 1.0, noch in Entwicklung und nicht einsatzfähig; optional, die Beispiele installieren es nicht. | AGPL-3.0-or-later |
| [automatisierungsbote](https://github.com/encircle360-oss/automatisierungsbote) | v0.12.0 | Automatisiert Geschäftsvorfälle in ERPNext nach Regeln: Jede Entscheidung durchläuft feste Prüfungen, landet in einer Prüfliste, wenn sie nicht sicher ist, und wird in einem Entscheidungsprotokoll festgehalten; das erste Paket bucht aus Bank- und PayPal-Daten, mit Auswertungen und einem Regelblatt für die Verfahrensdokumentation. Vor 1.0, der erste produktive Einsatz steht noch bevor; optional, die Beispiele installieren sie nicht. | AGPL-3.0-or-later |
| [briefbote](https://github.com/encircle360-oss/briefbote) | v0.5.0 | Druckformate für Geschäftsdokumente deutscher Unternehmen nach DIN 5008 mit den Pflichtangaben: siebzehn Formate vom Angebot über Anzahlungs-, Schluss- und Proforma-Rechnung, Lieferschein, Packliste und Mahnung bis zu Anfrage, Bestellung, Zahlungsavis und Geschäftsbrief; Alpha, noch in Entwicklung und nicht einsatzfähig. | AGPL-3.0-or-later |
| [steuerbote](https://github.com/encircle360-oss/steuerbote) | v0.17.1 | Steuermeldungen aus ERPNext an ELSTER: Umsatzsteuer-Voranmeldung, Dauerfristverlängerung, Zusammenfassende Meldung, Umsatzsteuer-, Körperschaftsteuer- und Gewerbesteuererklärung, E-Bilanz und Jahresabschluss mit Offenlegung für das Unternehmensregister; Übermittlung über ERiC nur mit `linux/amd64`, noch in Entwicklung und nicht einsatzfähig. | AGPL-3.0-or-later |
| [erp_germany](https://github.com/encircle360-oss/erp-germany/tree/main/erp_germany) | 16.64.1.8 | Deutsche Grundlage der Boten: rechtliche und steuerliche Identität des Unternehmens am Unternehmen, Nummernkreise je Unternehmen und die Deutschen Grundeinstellungen mit Vorschau, siehe [Schnittstellen](docs/schnittstellen.md). Zeigt außerdem in ERPNext, dass die Site mit ERP-Germany läuft: der Arbeitsbereich ERP-Germany mit dem Gruppenbild der Boten, der Version des Images, den Apps der Site mit ihren Versionen, Verweisen auf die Arbeitsbereiche der installierten Boten und dem Kasten „Über ERP-Germany“. Kommt aus diesem Repository (Ordner `erp_germany/`), mit den Kindtabellen der Identität am Unternehmen, den Einstellungen Nummernkreise und den Deutschen Grundeinstellungen, ohne geplante Aufgaben. | Apache-2.0 |

Was jede App mitbringt und wo sie eingerichtet wird, steht in [Apps](docs/apps.md).

## Im Einsatz bei

<p align="center">
  <a href="https://encircle360.com/?ref=github-erp-germany"><img src="docs/bilder/adopters/encircle360.png" alt="encircle360 GmbH" width="240"></a>
  <a href="https://www.perform-me.de/"><img src="docs/bilder/adopters/performme.png" alt="PerformMe Digital GmbH" width="240"></a>
  <a href="https://codeministry.de/"><img src="docs/bilder/adopters/codeministry.png" alt="codeministry, Marcello Muscara" width="240"></a>
</p>

Wer ERP-Germany einsetzt, steht in [ADOPTERS.md](ADOPTERS.md); dort steht auch, wie man sich einträgt.

## Schnellstart

Du brauchst Docker mit dem Compose-Plugin auf einem Rechner mit `linux/amd64` oder `linux/arm64`. Das Beispiel nutzt das Tag `16`, also das neueste Release mit ERPNext 16; für den Dauerbetrieb trägst du unter `x-erpnext` das volle Tag ein, etwa `16.60.0-1`, siehe [Versionen und Updates](#versionen-und-updates).

1. Lege ein Verzeichnis an und hol das Beispiel [examples/compose.yaml](examples/compose.yaml):

   ```bash
   mkdir erpnext && cd erpnext
   curl -fsSLO https://raw.githubusercontent.com/encircle360-oss/erp-germany/main/examples/compose.yaml
   ```

2. Ersetze in `compose.yaml` unter `x-site` beide `CHANGE_ME`: das Root-Passwort der Datenbank und das Passwort des Benutzers Administrator.

3. Starte alle Dienste und sieh dem Anlegen der Site zu:

   ```bash
   docker compose up -d
   docker compose logs -f create-site
   ```

   Der Dienst `create-site` legt beim ersten Start die Site `erp.localhost` an und installiert die Apps in der Reihenfolge von `apps.json` und zuletzt `erp_germany`, alle außer den optionalen Apps banking, Frappe CRM und Automatisierungsbote, siehe [banking](docs/apps.md#banking), [CRM](docs/apps.md#crm) und [Automatisierungsbote](docs/apps.md#automatisierungsbote). Das dauert einige Minuten, danach beendet sich der Dienst.

4. Öffne <http://localhost:8080> und melde dich als `Administrator` mit dem Passwort aus Schritt 2 an.

5. Der Einrichtungsassistent fragt zuerst nach Sprache, Land, Zeitzone und Währung. Wähle die Sprache Deutsch und das Land Deutschland. Der Assistent schlägt dann die Zeitzone Europe/Berlin und die Währung EUR vor und stellt Datum und Zahlen auf `dd.mm.yyyy` und `#.###,##`.

6. Danach legt der Assistent dein Benutzerkonto und die Firma an. Als Kontenplan bietet ERPNext für Deutschland die Vorlagen „SKR03 mit Kontonummern“ und „SKR04 mit Kontonummern“ an. Welcher Kontenrahmen passt, klärst du mit deiner Steuerberatung.

Sprache und Land lassen sich später in den Systemeinstellungen ändern, die Sprache zusätzlich für jeden Benutzer. Was für den Dauerbetrieb dazukommt, also Reverse Proxy, Sicherungen und Updates, steht in [Betrieb](docs/betrieb.md).

## Versionen und Updates

Die Image-Tags entstehen aus Git-Tags der Form `v<ERPNext-Version>-<Revision>`, etwa `v16.60.0-1`:

| Image-Tag | Zeigt auf |
|---|---|
| `16.60.0-1` | genau dieses Release |
| `16.60.0` | die neueste Revision zu ERPNext 16.60.0 |
| `16` | das neueste Release mit ERPNext 16 |
| `latest` | das neueste Release, auch über eine neue Hauptversion hinweg |
| `main`, `main-<sha7>` | Builds des Branches `main`, kein Release |

- **Pinne das volle Tag**, etwa `16.60.0-1`, oder den Digest. Bewegliche Tags wie `16` oder `latest` bringen beim nächsten Pull neue App-Versionen, ohne dass jemand `bench migrate` ausführt.
- **Ein Update ist ein Tag-Wechsel.** Sicherung anlegen, neues Tag eintragen, Container neu erzeugen und `bench --site <site> migrate` ausführen. Die Schritte stehen in [Betrieb](docs/betrieb.md#updates).
- **Die Revision** zählt die Releases zu einer ERPNext-Version. Eine neue Revision bringt etwa neue Versionen der anderen Apps, ein neues Frappe oder ein neues Basis-Image. Die Release-Notes nennen alle Versionen.
- **Zurück** geht es nur mit der Sicherung von vor dem Update, denn `bench migrate` ändert die Datenbank.

Schema, Release-Prozess und die Bedeutung der beweglichen Tags beschreibt [Versionierung](docs/versionierung.md).

## Eigenes Image

Wer andere Apps oder Versionen braucht, baut das Image selbst. Dafür braucht es Docker mit Buildx und Python 3.14.

1. Repository forken und klonen.
2. `apps.json` anpassen: Apps hinzufügen, entfernen oder andere Tags eintragen. `python3 -m erp_germany_tools validate` prüft die Datei.
3. Bauen und testen:

   ```bash
   ./build.sh                                     # builds erp-germany:local
   ./build.sh --platform linux/arm64              # the same for linux/arm64, best on an ARM machine
   ./tests/site/run.sh erp-germany:local          # installs every app on a test site
   ```

4. Nach `docker login` in die eigene Registry schieben:

   ```bash
   ./build.sh --tag registry.example.com/erp/erp-germany:16.60.0-1 --push
   ```

Was beim Hinzufügen oder Entfernen einer App sonst zu tun ist, steht in [Entwicklung](docs/entwicklung.md#eine-app-hinzufügen-oder-entfernen).

## Dokumentation

- [Architektur](docs/architektur.md): Stufen des Containerfile, `apps.json` im Build, Schichten des Images, Inhalt des Images, Herkunft der deutschen Teile
- [Betrieb](docs/betrieb.md): docker compose, Kubernetes, Volumes, Sicherungen, Updates, Scheduler und Worker, Flow-Server, Reverse Proxy
- [Versionierung](docs/versionierung.md): Tags, Revisionen, Release-Prozess, Pinnen
- [Apps](docs/apps.md): jede App mit Zweck, Lizenz, deutschen Besonderheiten und Einrichtung
- [Entwicklung](docs/entwicklung.md): Aufbau, Werkzeuge, Tests, CI, lokaler Build, Apps hinzufügen und entfernen
- [Roadmap](docs/roadmap.md): Stand und nächste Schritte
- [Idee: Verfahrensdokumentation](docs/ideen/verfahrensdokumentation.md): eine GoBD-Verfahrensdokumentation aus den Einstellungen und Protokollen der Site erzeugen; Recherche und Ausbauplan, noch nicht umgesetzt
- [Changelog](CHANGELOG.md), [Mitwirken](CONTRIBUTING.md), [Hinweise für Coding-Agenten](AGENTS.md), [Sicherheit](SECURITY.md)

## Mitwirken und Community

### Beiträge sind willkommen

ERP-Germany lebt davon, dass Menschen das Image in ihren Firmen, Branchen und Umgebungen betreiben und zurückmelden, was fehlt. Du kannst

- **Maintainer werden**, für einen Bereich (etwa den Betrieb auf Kubernetes oder eine App) oder das ganze Projekt,
- **Apps vorschlagen**, die deutsche Unternehmen brauchen,
- **den Betrieb testen**, mit docker compose, Kubernetes oder deiner eigenen Umgebung,
- **Pull Requests** für Fehlerbehebungen, Werkzeuge und Dokumentation stellen,
- **Dokumentation und Beispiele** verbessern,
- **Fehler melden** oder Funktionen vorschlagen.

Jeder Beitrag zählt. Du musst kein ERPNext-Profi sein, wir helfen beim Einstieg.

### So geht es

1. Repository forken und einen Branch anlegen
2. Änderung samt Tests schreiben (Test zuerst, siehe [Mitwirken](CONTRIBUTING.md))
3. Lokal prüfen: `pre-commit run --all-files` und `pytest`, bei Änderungen am Image zusätzlich `./build.sh` und `./tests/site/run.sh erp-germany:local`
4. Pull Request mit kurzer Beschreibung und Quelle stellen, etwa den Release-Notes einer App
5. Review gemeinsam durchgehen, bis es passt

### Maintainer werden

Wer dauerhaft Verantwortung übernehmen möchte, zeigt das am einfachsten durch Pull Requests und Hilfe in Issues und Discussions und schreibt dann an **oss@encircle360.com**. Ein Bereich reicht, es muss nicht das ganze Projekt sein.

## Support und professionelle Dienstleistungen

### Community-Support

- **Matrix:** [#oss:encircle360.com](https://matrix.to/#/#oss:encircle360.com) für den direkten Austausch mit Maintainern und Nutzern
- **Issues:** [Fehler und Wünsche zu ERP-Germany](https://github.com/encircle360-oss/erp-germany/issues)
- **Discussions:** [Fragen und Austausch](https://github.com/encircle360-oss/erp-germany/discussions)
- **Fehler in Frappe, ERPNext oder einer der Apps** bitte beim jeweiligen Projekt melden: [frappe/frappe](https://github.com/frappe/frappe/issues), [frappe/erpnext](https://github.com/frappe/erpnext/issues), [frappe/hrms](https://github.com/frappe/hrms/issues), [alyf-de/erpnext_germany](https://github.com/alyf-de/erpnext_germany/issues), [alyf-de/erpnext_datev](https://github.com/alyf-de/erpnext_datev/issues), [alyf-de/eu_einvoice](https://github.com/alyf-de/eu_einvoice/issues), [alyf-de/erpnext_pdf-on-submit](https://github.com/alyf-de/erpnext_pdf-on-submit/issues), [alyf-de/banking](https://github.com/alyf-de/banking/issues), [frappe/insights](https://github.com/frappe/insights/issues), [frappe/crm](https://github.com/frappe/crm/issues), [encircle360-oss/bankbote](https://github.com/encircle360-oss/bankbote/issues), [encircle360-oss/automatisierungsbote](https://github.com/encircle360-oss/automatisierungsbote/issues), [encircle360-oss/briefbote](https://github.com/encircle360-oss/briefbote/issues), [encircle360-oss/steuerbote](https://github.com/encircle360-oss/steuerbote/issues). Fehler im Image, im Beispiel und in den Werkzeugen gehören in die Issues dieses Repositories.

### Professioneller Support

Für Einführung, Betrieb, Updates, Anpassungen oder Schulung rund um ERPNext und dieses Image: **hello@encircle360.com**

## Haftungsausschluss

Rezept, Werkzeuge und Beispiele stehen unter der [Apache License 2.0](LICENSE) und werden ohne jede Gewährleistung bereitgestellt, „wie besehen“ (Abschnitt 7 der Lizenz). Die Maintainer, die encircle360 GmbH und alle Mitwirkenden haften nicht für Schäden aus der Nutzung, etwa Datenverlust, Ausfallzeiten, Steuernachzahlungen oder Bußgelder, soweit das Gesetz es erlaubt (Abschnitt 8 der Lizenz).

- **Software Dritter.** Das Image enthält Frappe, ERPNext, HRMS, die Apps von ALYF, Insights, CRM, Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote, Automatisierungsbote und ihre Pakete. Für sie gelten ihre eigenen Lizenzen, Gewährleistungsausschlüsse und Hinweise, siehe [Lizenz](#lizenz); für Steuerbote etwa dessen [Haftungsausschluss](https://github.com/encircle360-oss/steuerbote/blob/v0.17.1/README.md#haftungsausschluss), für Briefbote dessen [Haftungsausschluss](https://github.com/encircle360-oss/briefbote/blob/v0.5.0/docs/haftungsausschluss.md), für Bankbote dessen [Haftungsausschluss](https://github.com/encircle360-oss/bankbote/blob/v0.18.0/README.md#disclaimer), für Kanzleibote dessen [Haftungsausschluss](https://github.com/encircle360-oss/kanzleibote/blob/v0.1.1/docs/de/haftungsausschluss.md), für Automatisierungsbote dessen [Haftungsausschluss](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.12.0/README.de.md#haftungsausschluss).
- **Betrieb und Datenschutz.** Wer das Image betreibt, ist für Betrieb, Sicherungen, Updates, die Sicherheit der Installation und den Datenschutz verantwortlich.
- **Keine Steuer- oder Rechtsberatung.** Ein grüner Site-Test zeigt, dass sich alle Apps installieren lassen, PDFs entstehen und das Backend antwortet, nicht, dass jede Funktion richtig rechnet. Lass Kontenrahmen, Steuereinstellungen und Abläufe von deiner Steuerberatung prüfen.

### Marken

ERPNext und Frappe sind Marken der Frappe Technologies Pvt. Ltd., DATEV ist eine Marke der DATEV eG. ERP-Germany ist ein unabhängiges Projekt der encircle360 GmbH, steht mit der Frappe Technologies Pvt. Ltd., der ALYF GmbH und der DATEV eG nicht in Verbindung und wird von ihnen weder unterstützt noch empfohlen. Der Name ERPNext beschreibt hier nur, welche Software das Image enthält.

Für den Einsatz mit zugesichertem Support und Reaktionszeiten sprich uns an: **hello@encircle360.com**

## Lizenz

Dieses Repository steht unter der [Apache License 2.0](LICENSE) (Apache-2.0). Das `Containerfile` basiert auf `images/custom/Containerfile` aus [frappe_docker](https://github.com/frappe/frappe_docker) v4.2.0 und steht wie das Original unter der MIT-Lizenz (Copyright Frappe Technologies Pvt. Ltd.). Ihr Text liegt in [LICENSES/frappe_docker.MIT.txt](LICENSES/frappe_docker.MIT.txt).

Das Image enthält die App `erp_germany` aus diesem Repository, ebenfalls unter Apache-2.0, und Software unter eigenen Lizenzen. Frappe steht unter MIT, ERPNext und HRMS unter GPL-3.0, die Apps von ALYF unter GPL-3.0 oder GPL-3.0-or-later, Insights und CRM unter AGPL-3.0, Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote und Automatisierungsbote unter AGPL-3.0-or-later, wie es die Tabelle unter [Enthaltene Apps](#enthaltene-apps) für jede App nennt. Dazu kommen die Python- und Node-Pakete der Apps und die Debian-Pakete des Basis-Images, jeweils unter ihrer eigenen Lizenz. Die SBOM eines Images listet diese Pakete auf. Den Quelltext von Frappe und jeder App gibt es öffentlich auf GitHub, jeweils zum gepinnten Tag.

Eine Ausnahme ist das Python-Paket [fintech](https://www.joonis.de/fintech/), das die App banking voraussetzt. Es steht unter keiner Open-Source-Lizenz, PyPI führt es als „Free To Use But Restricted“. Für EBICS erwirbt ALYF mit dem Abonnement eine Lizenz dafür, siehe die [EBICS-Dokumentation von banking](https://github.com/alyf-de/banking/blob/v16.8.0/banking/docs/en/banking/ebics-integration.md).

Das Label `org.opencontainers.image.licenses` des Images verbindet als SPDX-Ausdruck die Lizenz des Rezepts mit denen der Apps im Image: `Apache-2.0 AND MIT AND GPL-3.0-only AND GPL-3.0-or-later AND AGPL-3.0-only AND AGPL-3.0-or-later`. Das Rezept selbst bleibt unter Apache-2.0, das `Containerfile` unter MIT. Die Python-, Node- und Debian-Pakete darunter behalten ihre eigenen Lizenzen, siehe oben.

## Maintainer

ERP-Germany wird von der **[encircle360 GmbH](https://encircle360.com/?ref=github-erp-germany)** entwickelt und gepflegt, zusammen mit allen Mitwirkenden. Für Einführung, Hosting, Betrieb und Unterstützung ist die encircle360 GmbH unter [encircle360.com](https://encircle360.com/?ref=github-erp-germany) erreichbar, ohne Gewähr wie unter [Haftungsausschluss](#haftungsausschluss) beschrieben.

## Credits

Danke an alle, auf deren Arbeit dieses Image aufsetzt:

- [frappe_docker](https://github.com/frappe/frappe_docker) für das Rezept des Images,
- die Frappe Technologies Pvt. Ltd. für [Frappe](https://github.com/frappe/frappe), [ERPNext](https://github.com/frappe/erpnext), [HRMS](https://github.com/frappe/hrms), [Insights](https://github.com/frappe/insights) und [CRM](https://github.com/frappe/crm),
- die [ALYF GmbH](https://github.com/alyf-de) für ihre Apps für Deutschland,
- die ERPNext-Community. Die deutsche Übersetzung von Frappe, ERPNext und HRMS entsteht dort über [Crowdin](https://crowdin.com/project/frappe), nicht in diesem Repository.

Alle Mitwirkenden stehen in der [Contributors-Liste](https://github.com/encircle360-oss/erp-germany/graphs/contributors).
