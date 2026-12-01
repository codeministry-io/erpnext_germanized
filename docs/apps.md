# Apps

Diese Seite beschreibt jede App im Image: wozu sie da ist, woher sie kommt, unter welcher Lizenz sie steht, was sie für Deutschland mitbringt und wo sie eingerichtet wird. Grundlage sind README und Dokumentation der Projekte zum gepinnten Tag. Welche Version im Image steckt, steht in `apps.json` und in der Tabelle im [README](../README.md#enthaltene-apps). Weicht diese Seite von der Dokumentation eines Projekts ab, gilt die des Projekts.

Die Namen der Oberfläche stehen hier so, wie die deutsche Übersetzung sie zeigt, dahinter in Klammern der englische Name des DocTypes, wo das hilft.

## Frappe

- **Repository:** [frappe/frappe](https://github.com/frappe/frappe), Lizenz MIT
- **Dokumentation:** [docs.frappe.io/framework](https://docs.frappe.io/framework)

Frappe ist das Framework unter allen Apps: Python und MariaDB auf dem Server, eine eng verbundene Oberfläche im Browser. Es bringt die Oberfläche Desk, Rollen und Berechtigungen, eine REST-API für alle DocTypes, Berichte, Druckformate, E-Mail, Hintergrundjobs und den Scheduler mit. ERPNext ist die erste Anwendung, für die Frappe gebaut wurde.

Für Deutschland:

- **Übersetzung.** `frappe/locale/de.po`, gepflegt von der Community über Crowdin. Die Sprache gilt für die Site und lässt sich je Benutzer ändern.
- **Formate.** Mit dem Land Deutschland im Einrichtungsassistenten stellt Frappe Datum `dd.mm.yyyy`, Uhrzeit `HH:mm`, Zahlen `#.###,##`, Währung EUR und Zeitzone Europe/Berlin ein.

Einrichtung:

- **Systemeinstellungen** (System Settings): Sprache, Land, Zeitzone, Datums- und Zahlenformat und Währung. „Erster Wochentag“ steht auch nach dem Assistenten auf Sonntag. Als „Rundungsmethode“ steht vor dem Assistenten „Symmetrisches Runden (alt)“, der Assistent setzt „Symmetrisches Runden“, zur Wahl steht außerdem „Kaufmännisches Runden“. Welche Rundung zur Buchhaltung passt, klärt die Firma mit ihrer Steuerberatung.
- **Druckeinstellungen** (Print Settings): Vorgabe für den PDF-Generator, siehe [Architektur](architektur.md#was-im-image-steckt).

## ERPNext

- **Repository:** [frappe/erpnext](https://github.com/frappe/erpnext), Lizenz GPL-3.0
- **Dokumentation:** [docs.frappe.io/erpnext](https://docs.frappe.io/erpnext/)

ERPNext ist das ERP-System: Buchhaltung von der Buchung bis zu den Berichten, Auftragsabwicklung mit Verkauf, Einkauf und Lager, Fertigung, Anlagenverwaltung und Projekte mit Aufgaben und Zeiterfassung. ERPNext ist eine Marke der Frappe Technologies Pvt. Ltd., siehe deren [Logo and Trademark Policy](https://github.com/frappe/erpnext/blob/v16.61.0/TRADEMARK_POLICY.md).

Für Deutschland:

- **Kontenrahmen.** Für das Land Deutschland bietet der Einrichtungsassistent die Vorlagen „SKR03 mit Kontonummern“ und „SKR04 mit Kontonummern“ an (`erpnext/accounts/doctype/account/chart_of_accounts/verified/`), dazu die allgemeinen Vorlagen „Standard“ und „Standard with Numbers“.
- **Steuervorlagen.** Legt man eine Firma mit dem Land Deutschland an, erzeugt ERPNext aus `erpnext/setup/setup_wizard/data/country_wise_tax.json` passende Vorlagen: für den Verkauf etwa Inland, Lieferungen und sonstige Leistungen in die EU und in Drittländer, Bauleistungen nach § 13b UStG und den Nullsteuersatz nach § 12 Abs. 3 UStG, für den Einkauf Inland, EU, Drittland und § 13b UStG, dazu Artikelsteuervorlagen für 19 %, 7 % und 0 %.
- **Übersetzung.** `erpnext/locale/de.po`, ebenfalls über Crowdin.

Vorlagen sind ein Anfang, keine geprüfte Einrichtung. Kontenrahmen und Steuervorlagen gehören vor der ersten Buchung zur Steuerberatung.

Einrichtung: Firma, Kontenplan und Geschäftsjahr legt der Einrichtungsassistent an, alles Weitere regeln die Buchhaltungseinstellungen (Accounts Settings) und das Unternehmen (Company).

## HRMS

- **Repository:** [frappe/hrms](https://github.com/frappe/hrms) (Frappe HR), Lizenz GPL-3.0
- **Dokumentation:** [docs.frappe.io/hr](https://docs.frappe.io/hr/introduction)

HRMS ist die Personalverwaltung: Mitarbeiter von der Einstellung über Beförderungen und Versetzungen bis zum Austrittsgespräch, Urlaub und Anwesenheit, Spesen und Vorschüsse, Leistungsbeurteilung, Gehaltsstrukturen und Gehaltsabrechnung, dazu eine mobile App. Bis Version 13 gehörten diese Module zu ERPNext.

Für Deutschland bringt HRMS keinen eigenen Teil mit; `hrms/regional` enthält nur Indien und die Vereinigten Arabischen Emirate. Deutsche Felder am Mitarbeiter, die Liste der Krankenkassen und die Dienstreisen kommen aus [erpnext_germany](#erpnext_germany). Weil einige Funktionen von erpnext_germany HRMS voraussetzen, steht HRMS in `apps.json` davor.

## erpnext_germany

- **Repository:** [alyf-de/erpnext_germany](https://github.com/alyf-de/erpnext_germany) von der ALYF GmbH, Lizenz GPL-3.0
- **Name in bench:** `erpnext_germany`

Die App sammelt regionale Anpassungen für Deutschland:

- **Berichte** „Summen- und Saldenliste“ und „Zusammenfassende Meldung“. Die Zusammenfassende Meldung führt derzeit jede Rechnung als sonstige Leistung (S). Dreiecksgeschäfte (D) und innergemeinschaftliche Lieferungen (L) sind in der CSV-Datei von Hand zu ändern.
- **Registerinformation** mit Registerart, Registergericht und Registernummer an Unternehmen, Kunde und Lieferant.
- **Prüfung der USt-IdNr.** über den Dienst VIES der Europäischen Kommission, von Hand oder automatisch: Der Scheduler prüft nach und nach jeden aktiven Kunden und Lieferanten mit USt-IdNr., dessen letzte Prüfung (USt-IdNr Prüfung, VAT ID Check) mehr als drei Monate zurückliegt; eine Prüfung ohne Ergebnis, etwa weil VIES nicht erreichbar war, wiederholt der Scheduler nach einem Tag, und eine USt-IdNr., die sich nicht lesen lässt, hält er als „Ungültige Eingabe“ fest, statt dieselben Partner alle paar Minuten erneut abzufragen. Jede Prüfung läuft als Hintergrundjob in der Queue `long`; der Worker dafür braucht Zugang zu `ec.europa.eu`.
- **Lückenlose Nummern.** Von Angeboten, Aufträgen und Ausgangsrechnungen lässt sich je Nummernkreis und Firma nur der jeweils letzte Beleg löschen. Den Schalter dazu enthalten die ERPNext-Deutschland-Einstellungen (ERPNext Germany Settings), vorgegeben ist er an.
- **Geschützte Anhänge.** An Angeboten, Aufträgen, Lieferscheinen, Rechnungen, Zahlungen, Buchungssätzen, Anlagen und weiteren Belegen lassen sich Anhänge nur löschen, solange der Beleg ein Entwurf oder storniert ist.
- **Mitarbeiter:** zusätzliche Felder, etwa für Steuerangaben, eine Liste der Konfessionen und, mit HRMS, eine Liste der deutschen Krankenkassen.
- **Geschäftsbriefe** (Business Letter) aus einer Geschäftsbriefvorlage, zum Drucken oder als E-Mail an Kunden und Lieferanten. Ab v16.3.0 hat der Brief und die Vorlage ein Feld Sprache, das die Vorlage in den Brief übernimmt, und das Feld der Anschrift (`address_display`) ist ein Texteditor-Feld; der Brief fragt vor dem Überschreiben eines Felds mit den Werten der Vorlage nach.
- **Dienstreisen** (Business Trip) mit HRMS: Verpflegungsmehraufwand nach Dienstreise-Region und Kilometerpauschale für den privaten Pkw. Eine gebuchte Dienstreise legt eine Spesenabrechnung (Expense Claim) als Entwurf an. Die Regionen mit ihren Pauschalen kommen bei der Installation als Grundliste nach dem deutschen Steuerrecht dazu. Ein Update der App kann neue Pauschalen bringen: Der Patch `import_business_trip_regions` in `patches.txt` importiert die Liste bei `bench migrate` erneut, legt fehlende Regionen an und ergänzt neue Zeiträume, ohne vorhandene Beträge zu ändern. In den Dienstreise-Einstellungen stehen die Kilometerpauschale und je eine „Art der Auslagenabrechnung“ für Verpflegungsmehraufwand und Kilometerpauschale.
- **GDPdU-Export** für die Übergabe von Daten an das Finanzamt nach § 147 Abs. 6 AO und den GoBD: je DocType eine CSV-Datei, auf Wunsch mit den Anhängen, dazu `index.xml` und die DTD, als ZIP-Datei am Export; ab v16.3.0 exportiert er alle Kunden und Lieferanten. Welche DocTypes dazugehören, entscheidet die App nicht, das klärt die Firma mit ihrer Steuerberatung.

Die DTD `gdpdu-01-03-2019.dtd` gehört nicht zur App, sie ist von der CaseWare Germany GmbH und liegt unverändert bei. Mehr steht im [README von erpnext_germany](https://github.com/alyf-de/erpnext_germany/blob/v16.3.0/README.md).

Das Image baut erpnext_germany aus dem Release des Projekts. Von v16.2.2 bis v16.3.0 kam es aus einem Fork mit der Korrektur des geplanten Jobs der Prüfung der USt-IdNr. ([alyf-de/erpnext_germany#148](https://github.com/alyf-de/erpnext_germany/pull/148)); seit v16.3.0 enthält das Release sie, und der Fork entfällt.

## erpnext_datev

- **Repository:** [alyf-de/erpnext_datev](https://github.com/alyf-de/erpnext_datev) von der ALYF GmbH, Lizenz GPL-3.0
- **Name in bench:** `erpnext_datev`

Die App verbindet ERPNext mit DATEV auf zwei Wegen:

- **DATEV Unternehmen Online.** Beim Buchen einer Ausgangsrechnung, Eingangsrechnung oder Spesenabrechnung schickt die App den Beleg per E-Mail an DATEV Unternehmen Online, als PDF des Ausdrucks oder als die Anhänge des Belegs. Einrichtung in den DATEV Unternehmen Online-Einstellungen: Integration aktivieren, unter „Absender“ das E-Mail-Konto wählen, je Belegart die Zieladresse aus DATEV Unternehmen Online eintragen und „Anhänge anfügen“ oder „Druck anfügen“ wählen. Die Absenderadresse muss die des gewählten E-Mail-Kontos sein.
- **DATEV-CSV-Export.** Der Bericht „DATEV“ zeigt die Buchungen (GL Entry) im Format von DATEV und exportiert sie mit den Stammdaten als ZIP-Datei für die Steuerberatung. Einrichtung in den DATEV-Einstellungen: Mandantennummer, Beraternummer und „Temporäre Gegenkontonummer“, empfohlen ist 9090.

ERPNext kennt keine Automatikkonten von DATEV. Mit dem Gegenkonto 9090 ist die Automatik abgeschaltet. Wer ein anderes Gegenkonto nimmt, bucht in ERPNext nur auf Konten ohne Automatik, sonst stimmt der Abzug der Umsatzsteuer nicht. DATEV und DATEV Unternehmen Online sind Marken der DATEV eG, die App ist von ihr weder geprüft noch empfohlen. Mehr steht im [README von erpnext_datev](https://github.com/alyf-de/erpnext_datev/blob/v16.0.2/README.md).

## eu_einvoice

- **Repository:** [alyf-de/eu_einvoice](https://github.com/alyf-de/eu_einvoice) von der ALYF GmbH, Lizenz GPL-3.0-or-later
- **Name in bench:** `eu_einvoice`
- **Dokumentation:** [eu_einvoice/docs](https://github.com/alyf-de/eu_einvoice/tree/v16.4.0/eu_einvoice/docs/en/eu_einvoice) im Repository

Die App erstellt und liest E-Rechnungen im Format UN/CEFACT Cross Industry Invoice (CII) in den Profilen BASIC, EN 16931, EXTENDED und XRECHNUNG. Außer bei XRECHNUNG lässt sich die XML in ein PDF einbetten (ZUGFeRD, Factur-X). UBL-Rechnungen und ein Versand über Peppol gehören nicht dazu.

- **Ausgangsrechnung.** Das Feld „E-Rechnungs-Profil“ wählt das Profil. Je nach den E-Rechnungs-Einstellungen entsteht die E-Rechnung beim Speichern oder Buchen zur Probe und wird gegen die Schematron-Regeln des Profils geprüft. „E-Rechnung herunterladen“ unter „…“ liefert die XML. Das PDF aus der Druckvorschau enthält sie eingebettet, außer beim Profil XRECHNUNG.
- **Eingangsrechnung.** Ein E-Rechnungs-Import (E Invoice Import) liest eine XML-Datei oder ein ZUGFeRD-PDF, prüft es und übernimmt Lieferant, Positionen, Steuern und Zahlungsbedingungen. Rechnungen mit formalen Fehlern lassen sich trotzdem importieren.
- **PDF/A-3.** Vor dem Einbetten wandelt die App das PDF mit Ghostscript in PDF/A-3 um. Ghostscript ist im Image, siehe [Architektur](architektur.md#ghostscript).

Einrichtung:

- **Codelisten** im Format Genericode, etwa für Zahlungsarten (UNTDID 4461), Einheiten, Steuerkategorien (UNTDID 5305), Befreiungsgründe (VATEX) und elektronische Adressen (EAS). Die XML-Datei wird zuerst heruntergeladen und dann hochgeladen; danach ordnet man die Codes Zahlungsbedingungen, Einheiten, Steuervorlagen und Konten zu.
- **Käufer-Referenz** (Buyer Reference), in Deutschland die Leitweg-ID für öffentliche Auftraggeber, an Ausgangsrechnung, Auftrag oder Kunde.
- **Elektronische Adresse** mit ihrem Schema an Unternehmen, Kunde und Lieferant; ohne Eintrag nimmt die App E-Mail-Adressen.
- **Bankverbindung** über eine Zahlungsweise vom Typ Bank mit Konto und Bankkonto, in der Vorlage der Zahlungsbedingungen gewählt.
- **E-Rechnungs-Einstellungen:** ob beim Speichern und Buchen validiert wird und was bei einem Fehler geschieht.

Die App [Compendium](https://github.com/alyf-de/compendium), die die Dokumentation in Desk unter `/app/docs` anzeigt, ist nicht im Image. Die Dokumentation steht deshalb nur im Repository.

## erpnext_pdf-on-submit

- **Repository:** [alyf-de/erpnext_pdf-on-submit](https://github.com/alyf-de/erpnext_pdf-on-submit) von der ALYF GmbH, Lizenz GPL-3.0-or-later
- **Name in bench:** `pdf_on_submit`, nicht der Name des Repositories. Unter diesem Namen steht die App in `bench --site <site> list-apps` und in `--install-app`.

Die App erzeugt beim Buchen eines Belegs ein PDF und hängt es an den Beleg. Das geht für jeden DocType, der sich drucken und buchen lässt.

Einrichtung in den PDF-on-Submit-Einstellungen: In der Tabelle „Aktiviert für“ steht eine Zeile je DocType, auf Wunsch mit eigenem Druckformat, Briefkopf, Muster für den Dateinamen und Filtern, etwa für eigene PDFs von Gutschriften. „PDF im Hintergrund erstellen“ ist vorgegeben an: Das PDF entsteht dann in einem Hintergrundjob, also nur mit laufenden Workern. Das PDF entsteht in der Sprache aus dem Feld Sprache des Belegs; an Kunden und Lieferanten lässt sich dafür eine eigene Drucksprache (Print Language) wählen. Seit v16.4.0 kann eine Zeile mit „Attach To Field“ das PDF zusätzlich in ein gewähltes Anhangfeld des Belegs schreiben, und die App bettet die XML der E-Rechnung in die PDFs aller Belegarten ein, die das unterstützen, nicht mehr nur der Ausgangsrechnung ([Release-Notes](https://github.com/alyf-de/erpnext_pdf-on-submit/releases/tag/v16.4.0)).

## banking

- **Repository:** [alyf-de/banking](https://github.com/alyf-de/banking) (ALYF Banking) von der ALYF GmbH, Lizenz GPL-3.0
- **Name in bench:** `banking`
- **Dokumentation:** [Banking Wiki](https://github.com/alyf-de/banking/wiki) und [banking/docs](https://github.com/alyf-de/banking/tree/v16.8.0/banking/docs/en/banking) im Repository
- **Optional.** banking ist im Image, aber die Beispiele installieren es nicht, siehe unten.

Die App holt Kontoauszüge als Banktransaktionen (Bank Transaction) in ERPNext und hilft, sie mit Belegen abzugleichen. Man installiert sie, wo man EBICS-Verbindungen zu Banken und SEPA-Zahlungsaufträge will; wer Bankumsätze auf anderem Weg bekommt, etwa über Bankbote, und sie im Bankabgleich von Bankbote abgleicht, braucht sie nicht.

- **Abgleich** im Bankabgleich Beta (Bank Reconciliation Tool Beta): Banktransaktionen gegen Zahlungen und Buchungssätze oder gegen offene Ausgangs- und Eingangsrechnungen, für die der Abgleich die Zahlung selbst anlegt, mit HRMS auch gegen Spesenabrechnungen. Der Abgleich ist kostenlos und arbeitet auch mit Umsätzen aus anderen Quellen.
- **Import von Hand:** CAMT-Dateien (camt.052, camt.053) und MT940-Dateien, hochgeladen im Bankabgleich Beta.
- **EBICS:** Abruf der Umsätze direkt bei der Bank, für Banken in Deutschland, Österreich, Frankreich und der Schweiz. EBICS braucht ein kostenpflichtiges Abonnement bei ALYF ([banking.alyf.de](https://banking.alyf.de/banking-pricing)) und einen EBICS-Zugang der Bank. Für diesen Zugang empfiehlt die Dokumentation die Signaturklasse T: Damit ruft ERPNext Umsätze ab, kann aber keine Zahlungen auslösen.
- **SEPA-Zahlungsaufträge** (SEPA Payment Order) im Format pain.001 für Zahlungen an Lieferanten und Mitarbeiter, aus Eingangsrechnungen und mit HRMS aus Spesenabrechnungen. Einen gebuchten Auftrag lädt man unter „Aktionen“ mit „Als XML herunterladen“ herunter und dann selbst bei der Bank hoch. Das Senden per EBICS ist in banking v16.8.0 abgeschaltet, siehe [SEPA Payment Order](https://github.com/alyf-de/banking/blob/v16.8.0/banking/docs/en/banking/sepa-payment-order.md#send-via-ebics-currently-disabled).

Für EBICS nutzt die App die Python-Bibliothek fintech, die nicht unter einer Open-Source-Lizenz steht, siehe [README](../README.md#lizenz). ALYF erwirbt dafür eine Lizenz und erhält und speichert dazu Host-ID, Partner-ID und User-ID des EBICS-Zugangs. Löscht man den EBICS-Benutzer, widerruft ALYF die Lizenz und löscht die Angaben ([EBICS-Dokumentation](https://github.com/alyf-de/banking/blob/v16.8.0/banking/docs/en/banking/ebics-integration.md)). Kundennummer und API-Token des Abonnements gehören in die Bankeneinstellungen (Banking Settings).

**Abgleich: eines von beiden.** banking mit seinem Bankabgleich Beta und der Bankabgleich (Reconciliation Workbench) von [Bankbote](#bankbote) arbeiten auf denselben Banktransaktionen. Beide buchen Zahlungen und Buchungssätze zu einer Zeile und markieren sie als abgeglichen; wer beide installiert, sollte sich für einen Weg entscheiden und die Zeilen nicht in beiden Werkzeugen bearbeiten.

**Prüfungen an Bankkonto und Banktransaktion.** Ist banking installiert, gelten seine Prüfungen auf der ganzen Site, auch für Bankbote und Automatisierungsbote: Am Bankkonto entfernt es Leerzeichen aus der IBAN und verlangt, dass ein Bankkonto des Unternehmens seine IBAN je Währung nur einmal hat, dass Konto und Gebührenkonto dieselbe Währung haben, dass die Standard-Zahlungsart auf dieses Konto bucht und, wo die automatischen Buchungen der Bankgebühren an sind, ein Gebührenkonto; an der Banktransaktion ersetzt es die Klasse durch eine eigene und prüft vor dem Buchen und beim Stornieren. Ohne banking gelten diese Prüfungen nicht (`doc_events` und `override_doctype_class` in `banking/hooks.py`).

Installieren und entfernen: Wer banking will, nimmt `--install-app banking` nach `pdf_on_submit` in `create-site` von [examples/compose.yaml](../examples/compose.yaml) oder `banking` in die Liste des Helm-Beispiels in [Betrieb](betrieb.md#auf-kubernetes) auf, oder installiert es auf einer bestehenden Site:

```bash
docker compose exec backend bench --site <site> install-app banking
```

Meldet bench dabei „App banking not in apps.txt“, fehlt die App in der Liste im Volume `sites`, siehe [Updates](betrieb.md#updates).

Eine Site, die banking schon hat, behält es, auch nach einem Update auf ein Image, dessen Beispiele es nicht mehr installieren. Entfernen geht mit `bench --site <site> uninstall-app banking`, nach einer Sicherung: Frappe löscht dann die DocTypes der App mit ihren Tabellen, also EBICS-Benutzer und -Anfragen, SEPA-Zahlungsaufträge und -Zahlungen, Abgleichregeln, Bankenzuordnungen und Bankeneinstellungen, und die Prüfungen an Bankkonto und Banktransaktion entfallen. Banktransaktionen, Bankkonten und Belege von ERPNext bleiben. Ein laufender EBICS-Zugang endet nicht von selbst: Wer ihn nicht mehr braucht, löscht vorher den EBICS-Benutzer, damit ALYF die Lizenz widerruft, siehe oben. Der Site-Test installiert die App und entfernt sie wieder, siehe [Entwicklung](entwicklung.md#lokaler-build-und-site-test).

## Insights

- **Repository:** [frappe/insights](https://github.com/frappe/insights) (Frappe Insights), Lizenz AGPL-3.0: Das sagt die Lizenzdatei [license.txt](https://github.com/frappe/insights/blob/v3.51.0/license.txt) zum gepinnten Tag, und so führt GitHub das Repository. `app_license` in `insights/hooks.py` nennt dagegen „GNU GPLv3“; maßgeblich ist die Lizenzdatei.
- **Name in bench:** `insights`
- **Dokumentation:** [docs.frappe.io/insights](https://docs.frappe.io/insights)
- **Versionen:** eine eigene Versionsreihe, im Image v3.51.0 aus der Reihe 3, freigegeben für Frappe ab 15 und vor 18 (`[tool.bench.frappe-dependencies]` in der `pyproject.toml`). Insights steht deshalb in `INDEPENDENTLY_VERSIONED`, und `bump` hebt es nur innerhalb der Hauptversion 3 an.

Insights ist ein Werkzeug für Auswertungen (Business Intelligence), mit dem auch Benutzer ohne SQL Berichte und Dashboards bauen sollen. Nach seinem [README](https://github.com/frappe/insights/blob/v3.51.0/README.md) verbindet es Daten aus mehreren Datenbanken, Dateien und Tabellen, baut Abfragen Schritt für Schritt im Query Builder mit Tabellen, Joins, Filtern und Berechnungen, zeigt Ergebnisse als Diagramme und stellt sie per Drag-and-drop zu Dashboards mit Filtern zusammen. Die Oberfläche liegt unter `/insights`. Benachrichtigungen (Insights Alert) gehen per E-Mail, Telegram oder Webhook.

- **Dashboards von ERPNext und HRMS.** ERPNext v16.61.0 bringt Arbeitsmappen für Insights mit, „Business Overview“, „Receivables“, „Assets“, „Buying“, „Selling“ und „Stock“, HRMS v16.60.1 „Attendance“, „Employee Lifecycle“, „Expense Claims“, „Recruitment“, „Human Resource“ und „Payroll“ (jeweils unter `<modul>/insights_workbook/`). Insights importiert die Arbeitsmappen, die die installierten Apps mitbringen, bei seiner Installation und nach jedem `bench migrate` (`insights/migrate.py`). Das Feld „Dashboards“ der Systemeinstellungen von Frappe v16.61.0, Insights oder Classic, vorgegeben Insights, legt fest, wie die Standard-Dashboards öffnen, die eine Fassung für Insights mitbringen; ohne die App Insights öffnen sie klassisch. Dafür ergänzt Insights Dashboard, Dashboard-Diagramm (Dashboard Chart) und Zahlenkarte (Number Card) um ein Feld, das auf ein Dashboard oder Diagramm von Insights zeigt, und Desk zeigt diese als Inseln (`insights/desk.py`).
- **Datenbanken.** Die eigene Datenbank der Site ist als Datenquelle „Site DB“ dabei. Für weitere Quellen bringt Insights die Python-Bibliothek ibis mit den Treibern für DuckDB, MariaDB und MySQL, SQLite, ClickHouse und PostgreSQL mit. BigQuery, das das README nennt, und MSSQL stehen in der `pyproject.toml` von v3.51.0 auskommentiert; ihre Treiber sind nicht im Image.
- **Datenspeicher.** Tabellen, die Insights in seinen eigenen Speicher importiert, legt es als DuckDB-Datei unter `private/files/insights_data_warehouse/insights.duckdb` der Site ab, im Container also im Volume `sites`. Sie ist eine Kopie der Quelldaten und kommt mit `bench backup --with-files` in die Sicherung.
- **Telemetrie.** Insights meldet Ereignisse über die Telemetrie von Frappe ([docs/telemetry.md](https://github.com/frappe/insights/blob/v3.51.0/docs/telemetry.md)). Frappe v16.61.0 sendet nur, wenn `pulse_api_key` in der Konfiguration steht und in den Systemeinstellungen „Allow Sending Usage Data for Improving Applications“ an ist (`frappe/utils/telemetry/pulse/client.py`). Das Image und die Beispiele setzen `pulse_api_key` nicht.

Im Image:

- **Python-Pakete.** Insights legt einige Pakete eng fest, die auch andere Apps nutzen: `sqlglot~=30.22.0`, `SQLAlchemy==2.0.41`, `pandas~=2.3.3` und `duckdb~=1.4.3`, dazu `ibis-framework~=11.0.0`, `python-telegram-bot==21.4` und `psycopg[binary]` (`pyproject.toml`). sqlglot kommt sonst nur über sql_metadata, eine Abhängigkeit von Frappe, die `sqlglot>=30.12.0,<31.0.0` zulässt, ins Image; mit Insights gilt deshalb die Version aus der Reihe 30.22, nicht die neueste, die Frappe allein bekäme. Der Site-Test prüft mit `pip check`, dass sich alle Pakete des Images vertragen, und schreibt die Version von sqlglot ins Log.
- **Oberfläche.** Die Oberfläche unter `/insights` und die Inseln für Desk baut der Build des Images aus `insights/frontend`. Der Site-Test prüft, dass beide Inseln in `assets.json` stehen und nginx sie ausliefert, und dass jede Arbeitsmappe, die eine App mitbringt, auf der Site steht.

## CRM

- **Repository:** [frappe/crm](https://github.com/frappe/crm) (Frappe CRM), Lizenz AGPL-3.0: Das sagt die Lizenzdatei [LICENSE](https://github.com/frappe/crm/blob/v16.5.0/LICENSE) zum gepinnten Tag, `app_license` in `crm/hooks.py` nennt „AGPLv3“.
- **Name in bench:** `crm`
- **Dokumentation:** [docs.frappe.io/crm](https://docs.frappe.io/crm)
- **Versionen:** die Reihe v16 für Frappe 16 (`frappe >=16.0.0,<17.0.0`), im Image v16.5.0. Das „Latest release“ auf GitHub kann ein Release der Reihe v15 sein; `check-versions` und `bump` bleiben wie bei jeder App auf der Hauptversion von Frappe.
- **Optional.** CRM ist im Image, aber die Beispiele installieren es nicht, siehe unten.

Frappe CRM ist ein CRM für Vertriebsteams. Nach seinem [README](https://github.com/frappe/crm/blob/v16.5.0/README.md) bündelt es Leads und Deals mit Aktivitäten, Kommentaren, Notizen und Aufgaben auf einer Seite, zeigt sie in einer Kanban-Ansicht und in eigenen Ansichten mit Filtern, Sortierung und Spalten. Eingebaut sind Telefonie über Twilio und Exotel, auch mit Aufzeichnung der Gespräche; WhatsApp geht über die App Frappe WhatsApp, die nicht im Image ist. Die Oberfläche liegt unter `/crm`. CRM hat eigene DocTypes wie CRM Lead und CRM Deal, neben Lead und Chance (Opportunity) aus ERPNext.

- **ERPNext.** Die Anbindung an ERPNext steht in den ERPNext CRM Settings und ist vorgegeben aus. Eingeschaltet arbeitet sie mit ERPNext auf derselben oder einer anderen Site, kann beim Wechsel eines Deals in einen gewählten Status einen Kunden anlegen und gleicht Artikel in beide Richtungen ab (`crm/fcrm/doctype/erpnext_crm_settings`).
- **Anreicherung über die Website** (Domain Enrichment). CRM kann die öffentliche Website eines Leads, Deals oder einer Organisation abrufen und daraus Felder wie Name, Beschreibung, Logo, Branche, E-Mail-Adressen, Telefonnummern und Profile in sozialen Netzwerken füllen, ohne Dienste Dritter ([README der Anreicherung](https://github.com/frappe/crm/blob/v16.5.0/crm/domain_enrichment/README.md)). Für neue Datensätze geschieht das automatisch nur, wenn in den CRM Enrichment Settings „Auto-enrich new records“ an ist; vorgegeben ist es aus. Die Abrufe gehen vom Server der Site aus ins Internet.
- **Eingriffe in Frappe.** CRM ersetzt die Klassen von Kontakt (Contact) und E-Mail-Vorlage (Email Template) durch eigene, erweitert Datenimport (Data Import) und Zuweisungsregel (Assignment Rule) und regelt, wer Datenimporte sieht (`override_doctype_class`, `extend_doctype_class` und `permission_query_conditions` in `crm/hooks.py`). Das gilt auf der ganzen Site, auch für ERPNext. Keine andere App im Image ersetzt diese Klassen.
- **Python-Pakete.** CRM bringt `twilio==8.5.0`, den Client für Twilio, und `tldextract` mit (`pyproject.toml`).

Installieren und entfernen: Wer CRM will, nimmt `--install-app crm` nach `insights` in `create-site` von [examples/compose.yaml](../examples/compose.yaml) oder `crm` in die Liste des Helm-Beispiels in [Betrieb](betrieb.md#auf-kubernetes) auf, oder installiert es auf einer bestehenden Site:

```bash
docker compose exec backend bench --site <site> install-app crm
```

Meldet bench dabei „App crm not in apps.txt“, fehlt die App in der Liste im Volume `sites`, siehe [Updates](betrieb.md#updates).

Entfernen geht mit `bench --site <site> uninstall-app crm`. Das löscht alle Daten von CRM auf der Site, also vorher sichern, siehe [Sicherungen](betrieb.md#sicherungen).

## Bankbote

- **Repository:** [encircle360-oss/bankbote](https://github.com/encircle360-oss/bankbote) von der encircle360 GmbH, Lizenz AGPL-3.0-or-later
- **Name in bench:** `bankbote`
- **Dokumentation:** [Die App für ERPNext](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/app.md) und [docs](https://github.com/encircle360-oss/bankbote/tree/v0.8.3/docs) im Repository
- **Ein Repository, zwei Teile:** An der Wurzel liegt die Frappe-App `bankbote`, unter `connector/` der Dienst Bankbote Connector, mit einer Version und einem Tag für beide. `bench get-app` klont das ganze Repository, installiert wird nur das Python-Paket `bankbote/`. Der Connector ist nicht im Image; er läuft als eigener Dienst neben dem Hibiscus Server.

Bankbote bringt elektronische Kontoauszüge von einem Hibiscus Server nach ERPNext 16. Die App gibt ERPNext einen eigenen Beleg für die Auszüge, die Rolle des Dienstbenutzers und die Methode, über die der Bankbote Connector einen Auszug liefert, und ab v0.8.0 ein eigenes Abgleichwerkzeug für Banktransaktionen:

| Was | Name | Wofür |
|---|---|---|
| DocType | Kontoauszug (Bank Statement) | ein Auszug als private PDF-Datei an einem Bankkonto des Unternehmens; ein Bankkonto hält jeden Inhalt nur einmal |
| Rolle | `Bankbote` | die Rolle des Dienstbenutzers, mit dem der Connector liefert |
| API | `bankbote.api.ping`, `bankbote.api.deliver_statement` | die installierte Version der App und die Lieferung eines Auszugs |
| Felder an Bank Transaction | Abschnitt „Strukturierte Bankdaten“ | Ende-zu-Ende-Referenz, Mandatsreferenz, Gläubiger-ID, Geschäftsvorfallcode mit Ergänzung, Purpose Code, PayPals Bankreferenz und die ID des zugehörigen PayPal-Vorgangs, dazu Originalwährung und Originalbetrag, die noch keine Quelle füllt; nur lesbar, vom Connector ab v0.7.0 gefüllt, wenn die App sie hat |
| Modul Bankbote Reconciliation (Abgleich) | Seite `reconciliation-workbench`, Bankabgleich (Reconciliation Workbench) | das Abgleichwerkzeug für die Rollen Accounts User und Accounts Manager, siehe unten |
| DocTypes des Abgleichs | Abgleich-Einstellungen (Reconciliation Settings) mit Skonto-Konten (Reconciliation Discount Account) | je Unternehmen Geldtransitkonto, Gebührenkonto, Zeitfenster für Umbuchungen, Muster für Rechnungsnummern und die Konten des Skontos je Steuersatz |
| Verbindungen am Bankkonto | Gruppe „Kontoauszüge“ | die Auszüge eines Bankkontos im Formular des Bankkontos, neben dem, was ERPNext dort zeigt |
| Arbeitsbereich und Seitenleiste | Bankbote | Kontoauszüge, Banktransaktionen und Bankkonten, ab v0.8.0 der Bankabgleich und seine Einstellungen, mit einem Eintrag in der Leiste von ERPNext und dem Kasten „Über Bankbote“ mit der installierten Version |

Ohne den Connector tut die App nichts von selbst: Sie hat keine geplanten Aufgaben, schickt keine E-Mails und ergänzt Dokumente von ERPNext außer um die Felder der strukturierten Bankdaten an Bank Transaction weder um Felder noch um Skripte; der Bankabgleich bucht nur, wenn eine Person bestätigt. Umsätze liefert der Connector als eingereichte Banktransaktionen (Bank Transaction) über die REST-API von ERPNext, mit oder ohne die App. An die App liefert der Connector ab v0.4.0 für jedes Ziel, das `statement-mode` auf `document` setzt; vorgegeben bleibt `attachment`, also Auszüge als private Anhänge am Bankkonto ohne die App. Siehe [Anhang oder Dokument](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/operation.md#attachment-or-document) und [Kontoauszüge von Anhängen auf Dokumente umstellen](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/operation.md#switching-statements-from-attachments-to-documents).

**Status: in Entwicklung, noch nicht einsatzfähig.** Gegen eine echte Bank und ein produktives ERPNext ist Bankbote noch nicht gelaufen, siehe [README von Bankbote](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/README.md).

**Bankabgleich.** Ab v0.8.0 bringt Bankbote ein eigenes Abgleichwerkzeug mit, die Seite Bankabgleich (Reconciliation Workbench, `/app/reconciliation-workbench`) für die Rollen Accounts User und Accounts Manager. Dort arbeitet eine Person die noch nicht abgeglichenen Banktransaktionen eines Unternehmens ab: je Transaktion die passenden Kandidaten mit ihren Gründen in Sätzen (offene Rechnungen, gebuchte Belege, das Gegenstück einer Umbuchung zwischen eigenen Konten, das Paar einer PayPal-Überweisung), die Vorschau des Belegs mit Soll und Haben, Buchen und Abgleichen in einem Schritt, auch mit Skonto, und Rückgängigmachen durch Stornieren. Gebucht wird nur mit den Belegen von ERPNext, immer als die angemeldete Person und genau so, wie die Vorschau es zeigte; Regeln, Hintergrundaufträge oder geplante Läufe hat das Werkzeug nicht. Eingerichtet wird es je Unternehmen in den Abgleich-Einstellungen. Ist [Automatisierungsbote](#automatisierungsbote) ab v0.4.0 installiert, zeigt die Seite auch dessen Vorschläge zu Bankzeilen und meldet ihm, was eine Person von Hand gebucht hat; ohne ihn ändert sich nichts. Ab v0.8.1 zeigt die Seite das Dokument eines Kandidaten neben der Buchung, vergleicht den Namen der Gegenseite Wort für Wort mit den Namen der Parteien und markiert die passenden Wörter, ordnet die Kandidaten nach ihren Belegen und zeigt schwache blass, und das Geldtransitkonto muss ein einfaches Aktivkonto sein. Ab v0.8.2 zeigt die Seite für ein Dokument ohne Datei seinen Ausdruck mit den wichtigsten Angaben darüber, das Dokument lässt sich neben der Buchung gut lesen und groß ansehen, Zähler, Gruppen und Vorschläge zeigen dieselben Zeilen und die gewählte Zeile bleibt an ihrem Platz, Fälligkeit zählt nur für Rechnungen, die zur Zahlung schon bestanden, die Daten eines Kandidaten sind bezeichnet, wo nichts gefunden wurde, sagt die Seite, was gesucht wurde, ein Vorschlag hat eine Hauptaktion, und eine Umbuchung heißt auch auf Deutsch so. Der Connector schreibt in der ersten Zeile einer PayPal-Zeile, ob Geld einging oder ausging. Ab v0.8.3 zeigt die Seite die Daten eines Dokuments als Blatt neben seinem Bild, umschaltbar zwischen „Daten“ und „Belegbild“: aus einer E-Rechnung (CII oder UBL, als XML-Datei oder im PDF), aus einer Provider-App über den Hook `bankbote_document_data_providers` oder aus dem gebuchten Beleg, mit Ländern, Steuerkategorien und Kennungen in Worten. Für das PDF nimmt die App das `pypdf`, das Frappe schon mitbringt; neue Laufzeitabhängigkeiten kommen nicht dazu. Der Bankabgleich Beta von [banking](#banking) bleibt daneben unverändert, wo man banking installiert; die Beispiele installieren banking nicht mehr, und beide Werkzeuge arbeiten auf denselben Banktransaktionen, man wählt eines. Siehe [The Reconciliation Workbench](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/reconciliation.md) und [Early payment discount](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/reconciliation.md#early-payment-discount).

**Rechte von Bank Transaction und Bank Account.** Bei der Installation und bei jedem `bench migrate` gibt die App der Rolle `Bankbote` Read, Create und Submit auf Bank Transaction und Read auf Bank Account. Sie setzt diese Rechte über dieselbe Schnittstelle von Frappe, die der Role Permissions Manager benutzt: Die erste Regel an einem DocType kopiert dessen Standardrechte einmal nach Custom DocPerm, und alle anderen Rollen behalten, was sie hatten. Von da an gelten die Rechte dieser beiden DocTypes auf der Site als angepasst, so wie nach einer Änderung von Hand. Ändert ERPNext später die Standardrechte von Bank Transaction oder Bank Account, kommt das auf einer solchen Site nicht mehr von selbst an, sondern erst, wenn jemand im Role Permissions Manager für den DocType „Zurücksetzen“ wählt; der nächste `bench migrate` setzt danach die Regel der Rolle `Bankbote` wieder. Die App nimmt nie ein Recht weg. Auf Kontoauszüge hat die Rolle Read und Create aus der Definition des DocTypes. Einzelheiten in [Die Rolle Bankbote](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/app.md#the-role-bankbote).

Einrichtung: Den Dienstbenutzer anlegen und ihm die Rolle `Bankbote` geben, wie [Der Dienstbenutzer in ERPNext](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/operation.md#the-service-user-in-erpnext) es beschreibt; die Rechte der Rolle setzt die App selbst. Die Konfiguration des Connectors steht in der [Dokumentation von Bankbote](https://github.com/encircle360-oss/bankbote/tree/v0.8.3/docs).

Auf einer bestehenden Site installiert man die App nach dem Update auf ein Image mit Bankbote so:

```bash
docker compose exec backend bench --site <site> install-app bankbote
```

Meldet bench dabei „App bankbote not in apps.txt“, fehlt die App in der Liste im Volume `sites`, siehe [Updates](betrieb.md#updates).

Entfernen geht mit `bench --site <site> uninstall-app bankbote`. Frappe löscht dann die DocTypes Bank Statement und Reconciliation Settings mit ihren Tabellen, die Seite Bankabgleich, den Arbeitsbereich und die Seitenleiste, die App ihren Eintrag in der Leiste und den Kasten „Über Bankbote“. Es bleiben die Dateien der Kontoauszüge als private Dateien und die Rolle `Bankbote` mit ihren Rechten auf Bank Transaction und Bank Account, siehe [Entfernen](https://github.com/encircle360-oss/bankbote/blob/v0.8.3/docs/app.md#removal).

Im Image: Der Site-Test prüft, dass die App installiert ist, dass die DocTypes Bank Statement, Reconciliation Settings und Reconciliation Discount Account, die Seite `reconciliation-workbench` und die Rolle `Bankbote` da sind, dass `bankbote.api.ping` die Version des gepinnten Tags nennt und dass die Rolle genau die Rechte der Absätze oben hat.

## Automatisierungsbote

- **Repository:** [encircle360-oss/automatisierungsbote](https://github.com/encircle360-oss/automatisierungsbote) von der encircle360 GmbH, Lizenz AGPL-3.0-or-later
- **Name in bench:** `automatisierungsbote`
- **Dokumentation:** [Dokumentation](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/index.md) und [README](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/README.de.md) im Repository, auf Deutsch und Englisch
- **Versionen:** eine eigene Versionsreihe ab v0.1.0, im Image v0.7.0. Die App steht wie Steuerbote, Briefbote und Bankbote in `INDEPENDENTLY_VERSIONED`, `bump` hebt sie innerhalb der Hauptversion 0 an.
- **Voraussetzungen:** Frappe 16 und ERPNext 16 (`required_apps` und `[tool.bench.frappe-dependencies]`), Python 3.14 wie im Image.
- **Optional.** Automatisierungsbote ist im Image, aber die Beispiele installieren es nicht, siehe unten.

Automatisierungsbote automatisiert Geschäftsvorfälle in ERPNext nach Regeln. Nach seinem [README](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/README.de.md) durchläuft jede Entscheidung feste Prüfungen, landet in einer Prüfliste, wenn sie nicht sicher ist, und wird in einem Entscheidungsprotokoll festgehalten. Das erste Paket, Buchhaltung, bucht aus Bank- und PayPal-Daten: Umbuchungen zwischen eigenen Konten, die Zahlung einer offenen Rechnung, Gebühren sowie Zahlungen an Behörden und Löhne gegen gebuchte Verbindlichkeiten.

**Status: im Aufbau, noch nicht einsatzfähig.** So nennt ihr [README](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/README.de.md) den Stand ab v0.3.0: Die App entscheidet gebuchte Banktransaktionen nach Regeln, im Schattenbetrieb, als Vorschlag für eine Person oder, wenn sich eine Regel bewährt hat, automatisch, und ist bisher nur auf Testsites gelaufen. Ihr README bittet, sie nicht auf einer Site mit echten Daten zu installieren, und ihr [Haftungsausschluss](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/README.de.md#haftungsausschluss) sagt, dass sie nicht für die echte Buchhaltung verwendet werden darf.

Was die App auf einer Site anlegt:

| Was | Name | Wofür |
|---|---|---|
| DocTypes des Kerns | Regel (Automation Rule) mit Bedingung (Automation Rule Condition), Entscheidung (Automation Decision) mit Prüfung (Automation Decision Check), Automatisierungs-Einstellungen (Automation Company Settings) | Regelversionen, die ein Manager schreibt und freigibt; das Entscheidungsprotokoll, das nur die App schreibt; die Einstellungen je Unternehmen mit seinem handelnden Benutzer |
| DocTypes des Pakets Buchhaltung | Einstellungen für Bankbuchungen (Bank Posting Settings) mit Gesperrte Gegenseite (Bank Posting Stop Counterparty) | die Einstellungen des Pakets je Unternehmen mit ihrer Sperrliste |
| Rollen | Automatisierungsbote Manager, Automatisierungsbote Reviewer (Automatisierungsbote Prüfer), Automatisierungsbote | wer Regeln freigibt und Entscheidungen bearbeitet; wer Vorschläge und Entscheidungen bearbeitet, ohne Regeln zu verwalten; der handelnde Benutzer, in dessen Namen die App Dokumente erzeugt |
| Felder an ERPNext | `automation_decision` an Buchungssatz (Journal Entry) und Zahlung (Payment Entry) | verknüpft einen Beleg des Pakets mit der Entscheidung, für die er gebucht wurde; schreibgeschützt, die einzigen Felder, die die App DocTypes von ERPNext hinzufügt |
| Auswertungen (Script Reports) | Automatische Buchungen je Monat (Automatic Postings by Month), Geldtransit offen (Open Money in Transit), Schattenvergleich (Shadow Comparison), Regelverzeichnis (Rule Register) | Auswertungen des Moduls, die nur lesen, was die App entschieden und gebucht hat, siehe unten |
| Druckformat | Regelblatt (Rule Sheet) an Regel (Automation Rule) | eine Regelversion zum Drucken oder als PDF für die Verfahrensdokumentation, siehe unten |
| Hooks | `on_submit` jedes Dokuments, ein geplanter Durchlauf alle 15 Minuten | die Engine, die gebuchte Dokumente im Hintergrund auswertet, siehe unten |
| Arbeitsbereich und Seitenleiste | Automatisierungsbote | mit der Karte „Offene Vorschläge“, den Auswertungen, einem Eintrag in der Leiste des Desks und dem Kasten „Über Automatisierungsbote“ mit der installierten Version |

Die Rollen, die Felder `automation_decision` und ab v0.5.0 die Indizes auf IBAN und Kontonummer von Bankkonto (Bank Account), ab v0.6.0 auch auf die Gegenseitenfelder `bank_party_iban`, `bank_party_account_number` und `bank_party_name` von Banktransaktion (Bank Transaction), legt die App bei der Installation und bei jedem `bench migrate` an. Der Hook auf das Buchen gilt für jedes Dokument der Site, lässt das Buchen aber nie scheitern und plant eine Auswertung nur ein, wenn ein Auslöser eines Pakets gilt, für das Paket Buchhaltung also für gebuchte Banktransaktionen (Bank Transaction), und das Unternehmen in seinen Automatisierungs-Einstellungen Dokumente auswertet. Ohne solche Einstellungen wertet die App nichts aus. Ausgewertet wird als handelnder Benutzer des Unternehmens im Hintergrund, also in einem Worker; automatisch ausgeführt wird nur ein sicherer Fall einer Regel im Modus Automatisch, solange das Unternehmen die automatische Ausführung erlaubt; sonst bleibt es bei einer Entscheidung im Protokoll, etwa einem Vorschlag in der Prüfliste. Siehe [Engine](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/engine.md) und [Betrieb](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/operation.md).

- **Stammdaten und neue Aktionen.** Ab v0.5.0 kennt das Paket Buchhaltung die Partei der Gegenseite aus den Stammdaten, also den Kunden, Lieferanten oder Mitarbeiter, dessen eigenes Bankkonto genau die IBAN oder Kontonummer der Zeile trägt, nie über den Namen, und liest Ende-zu-Ende-Referenz, Mandatsreferenz und Gläubiger-ID aus der Beschreibung, wo das Feld leer ist. Neue Aktionen: Zahlung an die Partei einer IBAN, Buchung auf ein festes Konto (etwa Gebühren des Zahlungsdienstes), Rücklastschriften, die nur vorgeschlagen werden, und Zahlungen an und Erstattungen von Finanzamt und Gemeinde, nach Steuern und Zeiträumen ihres Textes aufgeteilt. Dazu Verweis-Parameter, Rückfall-Aktionen, die höchstens einen Vorschlag ergeben, und die Werte einer Bedingung aus den Zeilen gewählt. Siehe [Die Partei der Gegenseite](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#die-partei-der-gegenseite), [Zahlung an die Partei einer IBAN](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#zahlung-an-die-partei-einer-iban), [Finanzamt und Gemeinde](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#finanzamt-und-gemeinde) und [Verweis-Parameter](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/rules.md#verweis-parameter).
- **Werte vollständig.** Ab v0.7.0 listet die Oberfläche jeden Wert in voller Länge, wo sie ihn bisher gekürzt anbot, etwa im Dialog „Aus den Zeilen wählen“ und in den Auswahlen der IBANs der Bankbuchungs-Einstellungen, jetzt mit Suche in jedem Teil eines Werts; die freigegebenen Methoden dahinter liefern keine maskierten IBANs und keine Schlüssel mehr und nehmen die gewählten Werte (`apply_tax_office_ibans` nimmt `ibans`, `apply_observed` nimmt `values`). Gespeicherte Bedingungen und die Hashes freigegebener Regeln ändern sich nicht.
- **Vorschläge aus der Historie und genauere Gründe.** Ab v0.6.0 schlägt die Startregel `bank.history.<Unternehmen>` für eine Zeile, die keine andere Regel nimmt, die Buchung vor, die die letzten früheren Zeilen derselben Gegenseite einhellig bekamen, und nennt jede frühere Buchung, auf der sie beruht; sie bleibt ein Vorschlag. Dazu die Fakten `direct_debit_return` und `counterparty_known_as`, mit denen Rücklastschriften, Gebühren und eigene Konten, Steuerkonten und Zahlungsdienste nicht mehr zwei Regeln treffen, Vorschläge für IBANs und Konten des Finanzamts, die Vergleiche „ist nicht eins von“ und „ist nicht“, Wendungen des Vormonats, ein Muster für Rechnungsnummern, das die App aus den Rechnungen des Unternehmens ableitet, und Verbindlichkeiten aus Eröffnungsbuchungen. Ein Vorschlag sagt je Ursache, warum er nur ein Vorschlag ist; gleiche offene Verbindlichkeiten werden, wo der Text keine Periode nennt, die älteste zuerst bezahlt. Die Indizes legt die App jetzt direkt in der Datenbank an und nicht mehr über `add_index` von Frappe, das außerhalb von Installation und Migration einen Property Setter auf ERPNexts DocType zurückließe. Siehe [Vorschläge aus der Historie](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#vorschläge-aus-der-historie).
- **Was ein Mensch immer bestätigen kann.** Ab v0.5.0 ist jede Prüfung des Pakets entweder eine, die nur die Automatik sperrt, oder eine, die die Bücher schützt. Die erste Art macht einen Vorschlag und verwehrt einem Menschen das Bestätigen nie; die zweite verwehrt es weiter. Beim Bestätigen der Zahlung einer Rechnung von einer unbekannten IBAN kann ein Mensch die IBAN für die Partei merken lassen. Ein Wechsel des Modus einer Regel lässt ihre wartenden Entscheidungen im neuen Modus erneut auswerten, und Startregeln laden bietet neuere Fassungen einer Startregel als Entwurf an, etwa die neuen Startregeln für Nettolöhne und Sozialversicherung. Siehe [Was ein Mensch immer bestätigen kann und was nie](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/operation.md#was-ein-mensch-immer-bestätigen-kann-und-was-nie) und [Startregeln](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#startregeln).
- **Rolle Prüfer.** Ab v0.4.0 gibt es die Rolle Automatisierungsbote Reviewer (Automatisierungsbote Prüfer) für eine Buchhaltung, die Vorschläge abarbeitet, ohne Regeln zu verwalten: Sie liest Entscheidungen, Regeln, Einstellungen und Auswertungen, bestätigt, auch mit eigenen Werten, lehnt ab und macht Entscheidungen rückgängig, lässt Dokumente erneut auswerten und speichert Regelentwürfe, die nur ein Manager freigibt. Regeln schreiben, freigeben oder stilllegen, Modi und Einstellungen ändern und den Durchlauf starten darf sie nicht. Installation und `bench migrate` legen die Rolle an, das Entfernen der App entfernt sie. Siehe [Rollen](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/operation.md#rollen).
- **Schnittstelle für den Bankabgleich von Bankbote.** Ab v0.4.0 bietet die App über den Hook `bankbote_reconciliation_providers` die Schnittstelle 1 an, über die das Abgleichwerkzeug von [Bankbote](#bankbote) ab v0.8.0 die offenen Vorschläge zu Bankzeilen zeigt, einen Vorschlag bestätigt oder ablehnt und aus einer Entscheidung einen Regelentwurf speichert. Bucht eine Person einen Beleg im Abgleichwerkzeug von Hand, hält die App das als Entscheidung der Herkunft Person mit dem fest, was die Person gezeigt bekam, und auch, wenn der Beleg rückgängig gemacht wird; das Dokument ist dann wieder offen für die Engine. Ohne Bankbote ändert sich nichts. Siehe [Schnittstelle für das Abgleichwerkzeug von Bankbote](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/bankbote-interface.md) und [Entscheidungen von Hand](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/data-model.md#entscheidungen-von-hand).
- **Eingaben, die dem Fakt folgen.** Ab v0.4.0 legt man eine Bedingung einer Regel in einem Dialog an, dessen Eingabefeld dem Fakt folgt, etwa eine Auswahl, eine Verknüpfung, ein Datum oder eine Zahl; Ändern an einem Vorschlag zeigt ein Feld je Parameter der Aktion, und die Felder Modell, Auslöser, Aktion und Prompt-Vorlage bieten ihre Einträge an, sobald sie sichtbar sind. Die Einstellungen für Bankbuchungen wählen die Ereigniscodes und die IBANs des Zahlungsdienstes aus den Banktransaktionen. Siehe [Bedingungen](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/data-model.md#bedingungen) und [Die Ereigniscodes und IBANs des Zahlungsdienstes auswählen](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#die-ereigniscodes-und-ibans-des-zahlungsdienstes-auswählen).
- **Auswertungen und Regelblatt.** Ab v0.3.0 hat die App vier Auswertungen, jede für ein Unternehmen und nur für den, der dessen Entscheidungen oder Regeln lesen darf: Automatische Buchungen je Monat mit der Zählung je Monat, Regelversion und Währung und der Monatsliste jeder ausgeführten Entscheidung mit ihrem Beleg; Geldtransit offen mit den Teilen von Umbuchungen, deren Gegenstück nicht gebucht ist, neben dem Saldo des Geldtransitkontos; Schattenvergleich mit den Schattenentscheidungen jeder Regelversion und dem Urteil der Trefferquoten-Schwelle; und Regelverzeichnis mit jeder Regelversion, ihrem Hash, ihrer Freigabe und ihrem Ende. Keine davon schreibt etwas. Das Druckformat Regelblatt, über die Schaltfläche Regelblatt im Formular einer Regel, zeigt eine Regelversion für die Verfahrensdokumentation mit ihren Bedingungen in Worten, ihrer Aktion und ihren Parametern, ihren Prüfungen, ihrem Modellschritt und ihrem Verlauf. Siehe [Auswertungen](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/reports.md) und [Für die Verfahrensdokumentation](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/reports.md#für-die-verfahrensdokumentation).
- **Zweiter Blick auf offene Entscheidungen.** Ab v0.3.0 sieht der geplante Durchlauf die offenen Entscheidungen der letzten 60 Tage von sich aus erneut an, etwa eine Zahlung, die vor ihrer Rechnung kam: höchstens 25 je Unternehmen und Mal, ohne zu schreiben, und eine neue Generation hält er nur fest, wenn sich das Ergebnis in der Sache unterscheidet; in Automatisch bucht er, was sicher geworden ist, wie eine erste Auswertung. Er fragt nie ein Modell und lässt Entscheidungen, die eine Person bearbeitet hat, Dokumente mit einer ausgeführten oder rückgängig gemachten Entscheidung und fehlgeschlagene Ausführungen in Ruhe. Siehe [Zweiter Blick auf offene Entscheidungen](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/engine.md#zweiter-blick-auf-offene-entscheidungen).
- **Regel daraus anlegen.** Ab v0.3.0 öffnet der Manager auf einer Entscheidung, auf die keine Regel zutraf, oder zu deren Dokument ein Mensch einen Beleg gebucht hat, einen neuen Regelentwurf im Modus Schatten, vorbelegt mit dem Auslöser, Bedingungen auf den Fakten, die den Fall erkennen, der Aktion, die der gebuchte Beleg nahelegt, und einem Schlüssel; gespeichert wird erst, wenn der Manager speichert. Siehe [Eine Regel aus einer Entscheidung](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/rules.md#eine-regel-aus-einer-entscheidung).
- **Kandidaten und Startregeln.** Ab v0.3.0 ist eine Regel, deren Bedingungen unbekannt sind, nur Kandidat, wenn das Bekannte sie stützt; sonst nennt die Entscheidung die Regel mit den Fakten, die ihr fehlten (`rule_not_evaluated`). Die Startregel für Bankgebühren nimmt auch den Abschluss des Kontos durch die Bank, und eine Zeile, die Zinsen nennt, entscheidet ein Mensch. Eine Site, die die Startregeln schon geladen hat, ändert ihre Gebührenregel von Hand. Siehe [Ergebnisse](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/rules.md#ergebnisse) und [Startregeln](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#startregeln).
- **Entscheidungen zum Lesen.** Ab v0.2.0 beginnt das Formular einer Entscheidung mit dem, was ein Mensch braucht, um sie zu beurteilen: einer Überschrift in zwei Sätzen, dem Dokument mit dem, was bekannt ist und was nicht, dem vorgeschlagenen Beleg mit seinen Zeilen in Soll und Haben, den Gründen in einfachen Sätzen, den Prüfungen mit den nicht bestandenen zuerst und dem, was geschah; die gespeicherten Felder sind darunter zusammengefaltet. Die Liste der Entscheidungen zeigt je Zeile Datum, Betrag, Gegenseite, einen kurzen Text des Dokuments und den Titel der Regel. Ab v0.3.0 sagt die Überschrift, ob der Beleg vorgeschlagen, gebucht, gebucht und zurückgenommen, mit eigenen Werten gebucht ist oder im Modus Schatten gebucht würde; eine Partei steht mit Namen und Nummer da, der Status einer Schattenentscheidung heißt stimmt überein, weicht ab oder noch nicht verglichen, und eine abweichende zeigt den Beleg, den ein Mensch gebucht hat, neben dem, der gebucht worden wäre. Siehe [Betrieb](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/operation.md).
- **Bearbeiten ohne JSON.** Ab v0.2.0 bearbeitet man die eigenen Banken und die Verbindlichkeiten der Einstellungen für Bankbuchungen und die Parameter einer Regel in Dialogen statt als JSON; Übernehmen nennt jedes Problem mit seiner Zeile und setzt nur das Feld, gespeichert und geprüft wird wie bisher. Siehe [Die eigenen Banken und die Verbindlichkeiten bearbeiten](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#die-eigenen-banken-und-die-verbindlichkeiten-bearbeiten) und [Parameter](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/rules.md#parameter).
- **Steuerkonten.** Ab v0.2.0 darf ein Verbindlichkeitskonto der Einstellungen für Bankbuchungen vom Kontotyp Tax sein, wenn seine Kontenart Passiva ist, und nur die Sollbuchung einer Verbindlichkeitszahlung darf es bebuchen; jede andere Steuerzeile bleibt abgelehnt, und die Startregeln enthalten weiterhin keine Regel für die Umsatzsteuer-Vorauszahlung. Siehe [Steuerkonten](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#steuerkonten).
- **Mit oder ohne Bankbote.** Das Paket Buchhaltung liest die Banktransaktion aus den Standardfeldern von ERPNext 16. Die strukturierten Felder, die [Bankbote](#bankbote) ab v0.7.0 an Bank Transaction anlegt, etwa `bankbote_end_to_end_id` und `bankbote_paypal_bank_reference_id`, liest es zusätzlich, wo die Site sie hat; ohne sie ist der Wert unbekannt. Siehe [Was das Paket liest](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/accounting.md#was-das-paket-liest).
- **Modellschritte sind optional.** Eine Regel kann einem Sprachmodell eine begrenzte Frage stellen, nur wenn das Unternehmen Modellschritte in seinen Automatisierungs-Einstellungen erlaubt. Die Modelle richtet man im Flow-Modul von Frappe mit Flow Provider und Flow Model ein; die App bringt dafür keinen eigenen DocType mit und ruft das Modell im Hintergrundauftrag auf, ohne den Flow-Server. Welches Modell verwendet wird, und damit, wohin die Fakten gehen, die eine Vorlage sendet, wählt der Betreiber. Siehe [Modellschritte](https://github.com/encircle360-oss/automatisierungsbote/blob/v0.7.0/docs/de/model-steps.md#einrichtung).

Installieren und entfernen: Wer Automatisierungsbote ausprobieren will, nimmt `--install-app automatisierungsbote` nach `bankbote` in `create-site` von [examples/compose.yaml](../examples/compose.yaml) oder `automatisierungsbote` in die Liste des Helm-Beispiels in [Betrieb](betrieb.md#auf-kubernetes) auf, oder installiert es auf einer bestehenden Site:

```bash
docker compose exec backend bench --site <site> install-app automatisierungsbote
```

Meldet bench dabei „App automatisierungsbote not in apps.txt“, fehlt die App in der Liste im Volume `sites`, siehe [Updates](betrieb.md#updates).

Entfernen geht mit `bench --site <site> uninstall-app automatisierungsbote`. Frappe löscht dann die Tabellen der DocTypes der App, das Entscheidungsprotokoll eingeschlossen, und das Modul mit Arbeitsbereich, Seitenleiste, den vier Auswertungen und dem Regelblatt; die App entfernt ihren Eintrag in der Leiste, den Kasten „Über Automatisierungsbote“, die Felder `automation_decision` an Buchungssatz und Zahlung, die Indizes an Bankkonto, alle drei Rollen mit jeder Zuweisung und jedem Recht, Historie und Zeitleiste ihrer DocTypes, den geplanten Durchlauf mit seinem Protokoll und die Einträge der Engine im Error Log (`automatisierungsbote/install.py`). Das löscht alle Daten der App auf der Site, also vorher sichern, siehe [Sicherungen](betrieb.md#sicherungen).

Im Image: Der Site-Test installiert die App mit allen anderen auf einer frischen Site und prüft, dass sie mit der Version des gepinnten Tags installiert ist, dass ihre DocTypes, ihre vier Auswertungen, ihr Druckformat Regelblatt, ihre drei Rollen, ihr Arbeitsbereich und die Felder `automation_decision` an Buchungssatz und Zahlung da sind. Zum Schluss entfernt er sie mit `bench --site <site> uninstall-app automatisierungsbote --yes` und prüft, dass DocTypes, Auswertungen, Druckformat, Rollen, Arbeitsbereich und Felder weg sind, dass `bench migrate` danach durchläuft und dass das Backend die Site weiter ausliefert.

## Briefbote

- **Repository:** [encircle360-oss/briefbote](https://github.com/encircle360-oss/briefbote), Lizenz AGPL-3.0-or-later
- **Name in bench:** `briefbote`
- **Dokumentation:** [docs](https://github.com/encircle360-oss/briefbote/tree/v0.3.3/docs) im Repository

Briefbote bringt Druckformate für die Geschäftsdokumente deutscher Unternehmen nach DIN 5008 mit den Angaben, die das Gesetz verlangt, siebzehn in v0.3.3, darunter die Schlussrechnung als Variante der „Rechnung“:

| Druckformat | Beleg (DocType) | Wofür |
|---|---|---|
| [Rechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/rechnung.md) | Ausgangsrechnung (Sales Invoice) | Rechnung, Rechnungskorrektur, Stornorechnung oder kaufmännische Gutschrift, je nach Beleg |
| [Gutschrift](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/gutschrift.md) | Eingangsrechnung (Purchase Invoice) | Gutschrift im Gutschriftsverfahren |
| [Leistungsnachweis](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/leistungsnachweis.md) | Ausgangsrechnung (Sales Invoice) | die Stunden einer Rechnung aus ihren Stundenzetteln |
| [Angebot](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/angebot.md) | Angebot (Quotation) | Angebot mit „Gültig bis“ und Alternativpositionen |
| [Auftragsbestätigung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/auftragsbestaetigung.md) | Kundenauftrag (Sales Order) | Bestätigung mit Liefertermin und Zahlungsbedingungen |
| [Lieferschein](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/lieferschein.md) | Lieferschein (Delivery Note) | an die Lieferanschrift, mit Empfangsbestätigung, Preise nur nach Einstellung |
| [Mahnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/mahnung.md) | Mahnung (Dunning) | Zahlungserinnerung und Mahnung nach Mahnstufe, Verzugszinsen und Pauschale nur, wo sie rechtmäßig sind |
| [Zahlungsbestätigung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/zahlungsbestaetigung.md) | Zahlungseingang (Payment Entry) | Bestätigung eines gebuchten Zahlungseingangs |
| [Quittung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/zahlungsbestaetigung.md) | Zahlungseingang (Payment Entry) | Quittung nach § 368 BGB mit Linien für die Unterschrift |
| [Bestellung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/bestellung.md) | Bestellung (Purchase Order) | Bestellschein mit Lieferterminen und Lieferanschrift |
| [Anfrage](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/anfrage.md) | Anfrage (Request for Quotation) | Anfrage an Lieferanten ohne Preise, mit Bedarfsterminen |
| [Lieferantenrücksendung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/lieferantenruecksendung.md) | Rücksendung eines Wareneingangs (Purchase Receipt) | Rücksendung an den Lieferanten mit der zurückgehenden Menge |
| [Packliste](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/packliste.md) | Packliste (Packing Slip) | Packstücke eines Lieferscheins mit Gewichten |
| [Zahlungsavis](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/zahlungsavis.md) | Zahlungsausgang (Payment Entry, Pay) | Ankündigung einer Überweisung an einen Lieferanten mit seinen Rechnungen |
| [Anzahlungsrechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/anzahlungsrechnung.md) | Proforma-Rechnung (Proforma Invoice) zum Kundenauftrag | Rechnung über eine Anzahlung vor der Leistung (§ 14 Abs. 5 UStG) |
| [Proforma-Rechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/proforma-rechnung.md) | Proforma-Rechnung (Proforma Invoice) zum Kundenauftrag | Proforma-Rechnung, ausdrücklich keine Rechnung im Sinne des § 14 UStG |
| [Schlussrechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/rechnung.md#anzahlungen-und-schlussrechnung) | Ausgangsrechnung (Sales Invoice) | Variante der „Rechnung“, die erhaltene Anzahlungen abzieht |
| [Geschäftsbrief](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/geschaeftsbrief-format.md) | Geschäftsbrief (Business Letter) von erpnext_germany | freier Brief; Briefbote legt das Format nur an, wo erpnext_germany installiert ist, im Image also immer |

**Status: Alpha, in Entwicklung, noch nicht einsatzfähig.** Die rechtlichen Texte und Regeln der Dokumente hat noch keine Steuerberatung und keine Rechtsanwältin geprüft; jede Seite der Dokumentation von Briefbote führt unter „Offen für die fachliche Prüfung“, was vor dem echten Einsatz zu klären ist.

> **Warnung: Die Umsatzsteuer einer Anzahlung steht in ERPNext doppelt in den Büchern.** Das gilt für jede Site mit ERPNext 16.61, auch ohne Briefbote. Ein Zahlungseingang mit „Advance Taxes and Charges“ bucht die Umsatzsteuer der Anzahlung beim Eingang, die Ausgangsrechnung über die ganze Leistung bucht sie noch einmal, und das Zuordnen der Anzahlung bucht am Steuerkonto nichts um. Bis eine Korrektur gebucht ist, steht die Umsatzsteuer der Anzahlung zweimal im Hauptbuch, ERPNext führt die Schlussrechnung um sie zu hoch offen, und eine Umsatzsteuer-Voranmeldung aus dem Hauptbuch zählt sie doppelt. Briefbote druckt den Restbetrag nach § 14 Abs. 5 UStG und korrigiert die Bücher nicht; wie zu korrigieren ist, klärt die Steuerberatung. Einzelheiten stehen in der Dokumentation [Anzahlungsrechnung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/anzahlungsrechnung.md).

Einrichtung, siehe [Einrichtung](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/einrichtung.md):

- Nach der Installation steht in der Leiste von ERPNext „Briefbote“, bis v0.3.1 „Geschäftspost“. Der Eintrag öffnet den Arbeitsbereich „Geschäftspost“; dort gibt es je Unternehmen die Einstellungen Geschäftspost (Business Document Settings) mit Briefform, Papier, Logo, Angaben für den Fuß, Bankkonten, Steuerfällen, Basiszinssätzen, Mahnstufen und den Einstellungen des Lieferscheins. Die Schaltfläche „Einstellungen prüfen“ sagt, was fehlt, etwa ein Bankkonto oder ein Block des Fußes, der mehr als vier Zeilen bräuchte.
- **Fuß.** Seit v0.2.1 ordnet der Fuß seine bis zu vier Blöcke selbst in gleich breiten Spalten, je höchstens vier Zeilen; die frühere Einstellung „Spalten des Fußes“ ist ausgeblendet und wirkt nicht mehr. Ohne gewähltes Bankkonto bitten Rechnung und Mahnung nicht um Überweisung, sondern zeigen oben einen Befund.
- **Standard-Druckformate setzt die App nicht.** Wer die Formate von Briefbote als Standard will, setzt sie je DocType über „Customize Form“ (Feld Default Print Format), seit v0.3.0 auch für Geschäftsbrief, Anfrage, Packzettel und Zahlungsausgang. Ausnahmen seit v0.3.3: „Gutschrift“ (nur eine als Gutschriftsverfahren gekennzeichnete Eingangsrechnung) und „Zahlungsbestätigung“ und „Quittung“ (nur ein gebuchter Zahlungseingang eines Kunden) werden nie als Standard gesetzt, sondern im Druckdialog gewählt, denn als Standard druckte jede gewöhnliche Eingangsrechnung und jeder Zahlungsausgang nur einen Hinweis; siehe [Gutschrift](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/gutschrift.md#drucken).
- **Anzahlungs- und Proforma-Rechnungen.** Vor dem Einsatz die Warnung oben und die Grenzen auf der Seite „Anzahlungsrechnung“ lesen, dann in den Selling Settings „Enable Proforma Invoice“ einschalten und für Anzahlungsrechnungen einen eigenen Nummernkreis anlegen. Die Anzahlungsrechnung ist ein PDF, keine E-Rechnung.
- **Geschäftsbrief.** Das Druckformat und seine Einträge im Menü legt Briefbote nur an, wo erpnext_germany installiert ist; im Image ist das immer so, und `bench migrate` legt sie auf bestehenden Sites an.
- **Mahnarten ohne Zinsen und Gebühr.** Briefbote empfiehlt, in jeder Mahnart (Dunning Type) Zinssatz und Mahngebühr auf 0 zu setzen. Dann bucht ERPNext keine Zinsen ab Fälligkeit, und jede Mahnung erinnert an die offenen Rechnungen; Verzugszinsen und die Pauschale von 40 Euro druckt die Mahnung nur, wo sie rechtmäßig sind.
- **Basiszinssätze.** Ein Patch trägt bei `bench migrate` die Basiszinssätze der Bundesbank in bestehende Einstellungen ein; zum 1. Januar und 1. Juli kommt der neue Satz von Hand dazu.

Im Image:

- **PDF-Generatoren.** Die Formate legen keinen Generator fest; es gilt der Generator der Druckeinstellungen. Falz- und Lochmarken stehen seit v0.3.1 auf jeder Seite eines Ausdrucks, mit beiden Generatoren, vorher nur auf der ersten. Schlusstexte bleiben mit der letzten Position und den Summen zusammen. Gleich viele Seiten mit beiden Generatoren sagt Briefbote seit v0.3.0 nicht mehr zu: wkhtmltopdf 0.12.6 lässt nach einem Seitenumbruch Leerraum unter der ersten Zeile einer Tabelle, so dass ein Dokument mit wkhtmltopdf eine Seite mehr brauchen kann, etwa die Rechnung RE-2026-0121 aus dem Nachweis von Briefbote (4 statt 3 Seiten). Chromium ist der vorgegebene Generator. Entwürfe und stornierte Belege tragen „ENTWURF“ oder „STORNIERT“ mit Chromium schräg über jeder Seite, mit wkhtmltopdf über der ersten, auch nach der Wandlung in PDF/A durch eu_einvoice. Der Site-Test druckt jedes Format mit beiden Generatoren, dazu die Schlussrechnung mit ihrer Anzahlung, einen Geschäftsbrief über drei Seiten und die Rechnungen, deren Ende nahe am Seitenende liegt. Er verlangt jeweils gleich viele Seiten, außer bei den Fällen, die er mit ihren genauen Seitenzahlen als bekannte Abweichung führt, und prüft das Zeichen eines Entwurfs nach der Wandlung.
- **Schrift.** Die Formate setzen Inter und betten die Schrift als Data-URL ein, so dass ein Ausdruck nicht von den Schriften des Images abhängt und nichts aus dem Netz lädt. Der Site-Test prüft, dass die PDFs nur eingebettete Schriften enthalten, Inter, wo die Einstellungen die eingebettete Schrift wählen.

Für Ausdrucke gilt der [Haftungsausschluss von Briefbote](https://github.com/encircle360-oss/briefbote/blob/v0.3.3/docs/haftungsausschluss.md).

## Steuerbote

- **Repository:** [encircle360-oss/steuerbote](https://github.com/encircle360-oss/steuerbote), Lizenz AGPL-3.0-or-later
- **Name in bench:** `steuerbote`
- **Dokumentation:** [docs](https://github.com/encircle360-oss/steuerbote/tree/v0.15.5/docs) im Repository

Steuerbote bringt Steuermeldungen aus ERPNext an ELSTER: die Umsatzsteuer-Voranmeldung, die Dauerfristverlängerung mit Sondervorauszahlung und die Zusammenfassende Meldung, dazu die Jahresmeldungen, also Umsatzsteuer-, Körperschaftsteuer- und Gewerbesteuererklärung und E-Bilanz, und den Jahresabschluss mit der XBRL-Datei für die Offenlegung im Unternehmensregister. Prüfen, Testsenden und Senden über ERiC gehen nur mit `linux/amd64`, siehe unten. Die Voranmeldung rechnet es aus dem Hauptbuch und vergleicht Beleg für Beleg die gebuchte Steuer mit der Steuer, die sich aus der Bemessungsgrundlage ergibt. Die Vorgaben für SKR03 und SKR04 enthalten auch die Kontonummern der SKR-Vorlagen von ERPNext. In der Leiste von ERPNext steht die App als „Steuerbote“, bis v0.15.3 „Steuern“; der Eintrag öffnet den Arbeitsbereich „Steuern“.

Die automatische Prüfung der USt-IdNr. von Kunden und Lieferanten fragt nach einer Änderung des Partners ab v0.15.5 erst nach einer Wartezeit, vorgegeben 15 Minuten, einstellbar in den Einstellungen der Umsatzsteuer-Voranmeldung; dafür hat die App ein verborgenes Feld an Kunde und Lieferant und einen Eintrag im Scheduler, der alle fünf Minuten läuft, siehe [Die Wartezeit nach einer Änderung](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/docs/ust-idnr-pruefung.md#die-wartezeit-nach-einer-änderung). Ein Partner ohne Geschäft lässt sich löschen, auch wenn Bestätigungen seiner USt-IdNr. bestehen; sie behalten seine ID als Text, siehe [Einen Partner löschen](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/docs/ust-idnr-pruefung.md#einen-partner-löschen). Die App entfernt ihre geplanten Jobs beim Deinstallieren.

**Status: in Entwicklung, nicht einsatzfähig.** Ohne eigene Hersteller-ID läuft jede Übermittlung über ERiC nur als Simulation. Bis dahin geht die Voranmeldung als XML-Datei und die Zusammenfassende Meldung als CSV-Datei über den Import in Mein ELSTER, siehe [Abgabe über Mein ELSTER](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/docs/abgabe-mein-elster.md) und [Zusammenfassende Meldung](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/docs/zm.md). Den Vordruck USt 1 H und die Erklärungen trägt man nach dem Druckformat in Mein ELSTER von Hand ein; eine E-Bilanz nimmt Mein ELSTER nicht an, ihre XBRL-Datei geht an die Steuerberatung.

Im Image:

- **ERiC ist nicht dabei.** ERiC, die Bibliothek der Finanzverwaltung für die Übermittlung, darf nur als Teil des eigenen Produkts weitergegeben werden. Jeder Betreiber lädt ERiC für Linux x86_64 selbst aus dem ELSTER-Entwicklerbereich und richtet es in den ERiC-Einstellungen ein, siehe [ERiC](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/docs/eric.md).
- **Plattform.** ERiC braucht Linux x86_64 mit glibc ab 2.28 und mindestens 5 GiB freien Speicher. Das Image für `linux/amd64` ist auf Debian trixie gebaut, das glibc 2.41 mitbringt. Im Image für `linux/arm64` ist Steuerbote installiert, ERiC läuft dort aber nicht; was ERiC braucht, also Prüfen, Testsenden und Senden an ELSTER, geht nur mit `linux/amd64`. Wer ERiC nutzt, betreibt deshalb alle Dienste aus dem Image auf `linux/amd64`, in einem Kubernetes-Cluster mit Knoten beider Plattformen per `kubernetes.io/arch: amd64` im `nodeSelector` jedes Dienstes und Jobs des Charts. Die Abgabe als XML-Datei über Mein ELSTER braucht ERiC nicht und geht auf beiden Plattformen.
- **Ablage.** Die eingerichtete Laufzeit liegt außerhalb jeder Site in `sites/eric` der Bench, im Container also im Volume `sites`. Sie bleibt bei einem Wechsel des Images erhalten, `bench backup` sichert sie aber nicht. `steuerbote_eric_root` in `common_site_config.json` legt ein anderes Verzeichnis fest.
- **Worker.** Die Einrichtung von ERiC sowie Prüfen, Testsenden und Senden laufen als Hintergrundjobs in der Queue `long`, im Beispiel also im Dienst `queue-long`. Das Archiv von ERiC muss deshalb in diesem Container liegen; am einfachsten im Volume `sites`, das alle Dienste teilen.

Für Steuermeldungen gilt der [Haftungsausschluss von Steuerbote](https://github.com/encircle360-oss/steuerbote/blob/v0.15.5/README.md#haftungsausschluss).

## Zusammenspiel der Apps

- **HRMS und erpnext_germany:** Dienstreisen legen Spesenabrechnungen von HRMS an, die Krankenkassen hängen an HRMS. Deshalb kommt HRMS zuerst.
- **erpnext_datev und erpnext_pdf-on-submit:** Wer für dieselbe Belegart beide nutzt, wählt in den DATEV Unternehmen Online-Einstellungen „Anhänge anfügen“. PDF on Submit hängt das PDF an, und erpnext_datev schickt diesen Anhang.
- **banking und erpnext_germany:** erpnext_germany ergänzt die Eingangsrechnung um „Dienstreise“, „Dienstreise-Mitarbeiter“ und „An Mitarbeiter zahlen“. Das letzte Feld markiert eine Rechnung, die ein Mitarbeiter vorgestreckt hat, mit oder ohne Dienstreise. Sind „Dienstreise-Mitarbeiter“ und „An Mitarbeiter zahlen“ gesetzt, geht ein SEPA-Zahlungsauftrag dazu an den Mitarbeiter statt an den Lieferanten; banking zeigt dann statt „Lieferanten-Bankkonto“ das Feld „Mitarbeiter-Bankkonto“.
- **banking und HRMS:** Banktransaktionen lassen sich gegen offene Spesenabrechnungen abgleichen, und aus einer genehmigten Spesenabrechnung entsteht direkt ein SEPA-Zahlungsauftrag.
- **ERPNext und Steuerbote:** Die Vorgaben von Steuerbote für SKR03 und SKR04 kennen die Kontonummern der SKR-Vorlagen von ERPNext.
- **Briefbote und erpnext_germany:** Briefbote nimmt die Registerangaben des Unternehmens aus erpnext_germany, wenn die Einstellungen Geschäftspost keine haben, und den Grund einer Steuerbefreiung aus dem Feld `tax_exemption_reason` der Ausgangsrechnung, wenn der Steuerfall keinen nennt.
- **Insights, ERPNext und HRMS:** Insights importiert die Arbeitsmappen, die ERPNext und HRMS mitbringen, und die Standard-Dashboards öffnen in ihrer Fassung für Insights, solange „Dashboards“ in den Systemeinstellungen auf Insights steht.
- **CRM und Insights:** CRM v16.5.0 bringt selbst eine Arbeitsmappe „CRM“ für Insights mit (`crm/fcrm/insights_workbook`), die Insights bei der Installation von CRM importiert.
- **CRM und ERPNext:** CRM legt auf Wunsch Kunden in ERPNext an und gleicht Artikel ab, siehe [CRM](#crm). Lead und Chance von ERPNext bleiben daneben bestehen; welches CRM eine Firma nutzt, entscheidet sie.
- **Bankbote und banking:** Die Banktransaktionen, die der Bankbote Connector liefert, gleicht der Bankabgleich Beta von banking ab wie Umsätze aus anderen Quellen. Ab v0.8.0 bringt Bankbote mit dem Bankabgleich (Reconciliation Workbench) ein eigenes Abgleichwerkzeug für dieselben Banktransaktionen mit, siehe [Bankbote](#bankbote); welches man nutzt, entscheidet der Betreiber; banking ist optional und wird von den Beispielen nicht installiert, siehe [banking](#banking).
- **Bankbote und Automatisierungsbote:** Ab Bankbote v0.8.0 und Automatisierungsbote v0.4.0 zeigt der Bankabgleich von Bankbote die Vorschläge der Regeln von Automatisierungsbote, bestätigt oder lehnt sie ab und meldet Automatisierungsbote, was eine Person von Hand gebucht oder rückgängig gemacht hat. Automatisierungsbote bleibt optional; ohne ihn bucht man im Bankabgleich von Hand.
- **Automatisierungsbote und Bankbote:** Das Paket Buchhaltung von Automatisierungsbote liest die strukturierten Bankdaten, die Bankbote an Bank Transaction anlegt und der Bankbote Connector füllt, wo die Site sie hat, siehe [Automatisierungsbote](#automatisierungsbote).
- **Briefbote, eu_einvoice und erpnext_pdf-on-submit:** eu_einvoice bettet sein XML auch in das PDF eines Druckformats von Briefbote ein, wenn es über den PDF-Download entsteht. PDF on Submit hängt beim Buchen ein PDF mit dem Druckformat seiner Einstellungen an; mit „Rechnung“ entsteht so das PDF, das aufbewahrt wird.

## Nicht im Image

- **ERiC** für Steuerbote, aus Lizenzgründen, siehe oben.
- **Compendium**, die Anzeige der Dokumentation von eu_einvoice und banking in Desk.
- **Weitere Apps.** Vorschläge für Apps, die deutsche Unternehmen brauchen, gehen als Issue an dieses Repository, siehe [Roadmap](roadmap.md).
