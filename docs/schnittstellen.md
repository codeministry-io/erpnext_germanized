# Schnittstellen der App erp_germany

Die App `erp_germany` ist die deutsche Grundlage der App-Familie: Sie hält die rechtliche und steuerliche Identität eines Unternehmens an einer Stelle, nummeriert Belege je Unternehmen und bringt die Grundeinstellungen, die jedes deutsche Unternehmen braucht, als Aktion mit Vorschau. Diese Seite beschreibt, was andere Apps von ihr lesen und aufrufen dürfen. Was hier nicht steht, ist keine Schnittstelle und kann sich ohne Ankündigung ändern.

> **Stand.** Alle drei Teile sind im Release 16.64.1-5 enthalten, die frühere Version 16.64.1-4 hat sie nicht. Name und Form stehen fest, andere Apps können dagegen bauen. Ändert sich etwas, steht es hier, bevor es gemergt wird.
>
> | Teil | Abschnitt | Stand |
> |---|---|---|
> | Rechtliche und steuerliche Identität | [Identität des Unternehmens](#identität-des-unternehmens) | auf `main`, in keinem Release |
> | Nummernkreise je Unternehmen | [Nummernkreise](#nummernkreise) | auf `main`, in keinem Release |
> | Deutsche Grundeinstellungen | [Grundeinstellungen](#grundeinstellungen) | auf `main`, in keinem Release |

## Regeln für Apps, die diese Schnittstellen nutzen

- **Keine Abhängigkeit beim Import.** Eine App importiert `erp_germany` nie auf Modulebene. Sie liest Felder und Tabellen über den DocType `Company` und ruft Funktionen zur Laufzeit über ihren Punktnamen auf, etwa `frappe.get_attr("erp_germany.identity.officers")(company, on)`.
- **Als Voraussetzung erklären.** Eine App, die ohne `erp_germany` nicht arbeiten kann, schreibt `required_apps = ["erp_germany"]` in ihre `hooks.py`. Frappe installiert `erp_germany` dann vor ihr auf der Site. Auf die Bench holen muss man `erp_germany` vorher selbst mit `bench get-app https://github.com/encircle360-oss/erp-germany`, denn bench sucht einen bloßen Namen nur unter den Organisationen `frappe` und `erpnext`, siehe [Apps](apps.md#erp-germany). `bench get-app --resolve-deps` hilft dabei nicht: Es liest die `required_apps` der anderen App und legt für jeden Eintrag eine App an (bench v5.32.0, `bench/app.py`, `make_resolution_plan`); ist `erp_germany` schon unter `apps/` der Bench, nimmt bench diese (`AppMeta.setup_details`), sonst sucht es den bloßen Namen nur unter den GitHub-Organisationen `frappe` und `erpnext` und bricht mit „erp_germany not found under frappe or erpnext GitHub accounts“ ab (`bench/utils/__init__.py`, `find_org`).
- **Prüfen, ob die App da ist.** `"erp_germany" in frappe.get_installed_apps()` sagt, ob die App auf der Site ist; `erp_germany.identity.describe()` sagt, was eine App sich darauf verlassen darf (siehe [Beim Migrieren](#beim-migrieren)). Ohne die App fehlen Felder und Funktionen; eine App, die sie braucht, sagt das dem Benutzer, statt eigene Felder dafür anzulegen. Sie prüft mit `describe()`, statt nach einzelnen Feldern zu tasten.
- **Datum immer übergeben.** Jede Funktion, die nach einem Stichtag fragt, bekommt ihn als Argument (`datetime.date` oder `"JJJJ-MM-TT"`); keine nimmt stillschweigend das heutige Datum. Für eine Rechnung ist der Stichtag ihr Rechnungsdatum, für eine Meldung der Stichtag des Zeitraums.
- **Nur lesen, mit einer Ausnahme.** Die Felder und Tabellen pflegt der Benutzer am Unternehmen. Eine andere App schreibt sie nicht, außer mit einem einmaligen Patch, der Werte aus ihren eigenen alten Feldern hierher kopiert, solange das Ziel leer ist (siehe „Werte einer anderen App einmalig übernehmen“ unter [Beim Migrieren](#beim-migrieren)). Der einzige dokumentierte Weg, zur Laufzeit zu schreiben, ist `record_tax_regime` (siehe „Eine Tatsache der Besteuerung festhalten“ unter [Kindtabellen am Unternehmen](#kindtabellen-am-unternehmen)): Damit hält etwa Steuerbote die Dauerfristverlängerung fest, wenn der Antrag darauf abgegeben ist. Alles andere bleibt für andere Apps nur lesbar.

## Identität des Unternehmens


Die Identität liegt als Custom Fields und Kindtabellen am DocType `Company` von ERPNext, auf dem Reiter „Recht und Steuern“ (Legal and Tax). Sie vereinigt, was bisher Steuerbote (Einstellungen Jahreserklärungen, Einstellungen Umsatzsteuer-Voranmeldung), Briefbote (Einstellungen Geschäftspost) und Bankbote (Einstellungen Abgleich) je für sich hielten.

### Felder am Unternehmen

| Feld | Typ | Inhalt |
|---|---|---|
| `legal_form` | Select | Rechtsform: Einzelunternehmen, e.K., GbR, eGbR, OHG, KG, GmbH & Co. KG, UG (haftungsbeschränkt) & Co. KG, AG & Co. KG, SE & Co. KG, GmbH, gGmbH, UG (haftungsbeschränkt), AG, SE, KGaA, GmbH & Co. KGaA, eG, e.V., VVaG, PartG, PartG mbB, Stiftung, Other |
| `legal_form_other` | Data | die Rechtsform als Text, wenn `legal_form` „Other“ ist, etwa eine ausländische |
| `registered_office` | Data | Sitz laut Gesellschaftsvertrag oder Satzung (Ort) |
| `place_of_management` | Data | Ort der Geschäftsleitung (§ 10 AO), falls abweichend vom Sitz |
| `share_capital` | Currency | Stamm- oder Grundkapital |
| `outstanding_contributions` | Currency | Gesamtbetrag der ausstehenden Einlagen (§ 35a Abs. 1 Satz 2 GmbHG) |
| `business_purpose` | Small Text | Gegenstand des Unternehmens |
| `filing_street`, `filing_house_number`, `filing_house_number_suffix`, `filing_address_supplement`, `filing_postal_code`, `filing_town`, `filing_country` | Data, Link Country | Anschrift für Steuererklärungen in den Teilen, die ELSTER verlangt |
| `register_type` | Select | Registerart: HRA, HRB, GnR, GsR, PR, VR |
| `register_number` | Data | Registernummer ohne Registerart |
| `register_court` | Select oder Data | Registergericht |
| `tax_id` | Data | **Feld von ERPNext:** die USt-IdNr. des Unternehmens; ERPNext und eu_einvoice lesen sie von dort. Sie hat keinen Zeitraum. Viele deutsche Einrichtungen führen hier die Steuernummer; dann steht die USt-IdNr. als Zeile „VAT ID“ der steuerlichen Registrierungen. Sobald es eine solche Zeile gibt, entscheiden die Zeilen allein; `tax_id` zählt nur, solange das Unternehmen keine Zeile „VAT ID“ hat (siehe unten). |

Die drei Felder `register_*` sind die von erpnext_germany. Ist erpnext_germany installiert, legt `erp_germany` sie nicht an, sondern nutzt sie, wie sie sind (dort ist `register_court` eine Auswahl der Registergerichte); nur die Registerart GsR (Gesellschaftsregister der eingetragenen GbR), die dort fehlt, ergänzt `erp_germany` mit einem Property Setter. Fehlt erpnext_germany, legt `erp_germany` Felder mit denselben Namen an, `register_court` dann als Textfeld. Eine App liest also immer `company.register_type`, `company.register_number` und `company.register_court`, egal welche App das Feld angelegt hat.

**Übergabe des Registergerichts.** Wird erpnext_germany nach `erp_germany` installiert, übernimmt es die Felder mit seinen Eigenschaften. `erp_germany` setzt dann jedes Registergericht, das als Text eingetragen war, auf den passenden Eintrag der Liste (gleich ohne das Wort „Amtsgericht“, ohne Rücksicht auf Groß- und Kleinschreibung und Leerzeichen); ein Gericht ohne passenden Eintrag wird geleert, mit einem Kommentar am Unternehmen und einer Meldung bei der Installation, damit sich das Unternehmen weiter speichern lässt. Wird erpnext_germany entfernt, legt `erp_germany` die Felder wieder an; die Werte bleiben in der Datenbank.

### Kindtabellen am Unternehmen

Jede Zeile gilt von `from_date` (Pflicht) bis `to_date` (leer: unbefristet), beide Tage eingeschlossen.

**Abgeleiteter erster Tag.** Jede dieser Tabellen hat das Feld `first_day_derived` (Check, „Erster Tag abgeleitet“ / „First Day Derived“), auf derselben Berechtigungsstufe wie die übrigen Felder ihrer Tabelle: bei Organen und Besteuerung Stufe 0, bei Gesellschaftern, Betriebsstätten und steuerlichen Registrierungen Stufe 1. Gesetzt wird es nur von der einmaligen Übernahme einer anderen App (siehe „Werte einer anderen App einmalig übernehmen“ unter [Beim Migrieren](#beim-migrieren)) und von einem Menschen mit dem Recht, die Tabelle zu ändern. Ein Mensch bestätigt den abgeleiteten Tag, indem er den Haken entfernt; ändert er den ersten Tag einer Zeile, entfernt das Speichern den Haken selbst, denn dann hat er den Tag nicht übernommen, sondern gesetzt. Ein Feld nur zum Lesen wäre ungeeignet: Die Bestätigung ist eine bewusste Handlung desselben Menschen, der die Zeile ändern darf. Die Seite Deutsche Grundeinstellungen nennt jede Zeile mit dem Haken (Punkt `derived_first_days`). `record_tax_regime` setzt den Haken nie; eine Zeile, deren ersten Tag das Festhalten setzt, hat ihn nicht.

**`officers`, DocType „Company Officer“ – Geschäftsführung, Vorstand, Aufsichtsrat**

| Feld | Typ | Inhalt |
|---|---|---|
| `officer_name` | Data | Name oder Firma |
| `officer_kind` | Select | Natural Person oder Company |
| `role` | Select | Managing Director, Executive Board Member, Executive Board Chair, Supervisory Board Member, Supervisory Board Chair, Authorised Officer, Liquidator, Personally Liable Partner, Owner |
| `officer_title` | Data | Bezeichnung, wie sie geschrieben werden soll, etwa „Geschäftsführerin“ (optional). `officers` gibt sie mit zurück; die Pflichtangaben von `legal_block` nennen weiter die Funktion, denn § 80 AktG verlangt etwa, den Vorsitzenden des Vorstands als solchen zu bezeichnen, was eine freie Bezeichnung nicht sicherstellt |
| `representation` | Select | Sole Representation, Joint Representation, No Representation |
| `is_shareholder` | Check | zugleich Gesellschafter (Gesellschafter-Geschäftsführer); Berechtigungsstufe 1 |
| `signs_annual_accounts` | Check | unterschreibt den Jahresabschluss (vorbelegt) |
| `firm_registered_office`, `firm_register_type`, `firm_register_number`, `firm_register_court`, `firm_managing_directors` | Data, Select, Data, Data, Small Text | nur bei einer persönlich haftenden Gesellschafterin, die ein Unternehmen ist, etwa die GmbH einer GmbH & Co. KG: Sitz, Register und ihre Geschäftsführer (ein Name je Zeile), die Geschäftsbriefe nennen müssen (§§ 125a, 177a HGB) |
| `from_date`, `to_date` | Date | Amtszeit |

**`shareholders`, DocType „Company Shareholder“ – Gesellschafter** (ganze Tabelle auf Berechtigungsstufe 1)

| Feld | Typ | Inhalt |
|---|---|---|
| `shareholder_name` | Data | Name oder Firma |
| `kind` | Select | Natural Person, Corporation, Business Partnership |
| `percent` | Percent | Anteil |
| `nominal_amount` | Currency | Nennbetrag |
| `street`, `postal_code`, `town`, `country` | Data, Data, Data, Link Country | Anschrift |
| `tax_number_state`, `tax_number` | Select, Data | Bundesland und Steuernummer des Gesellschafters (ohne Bundesland nur in der 13-stelligen Form) |
| `tax_id_number` | Data | steuerliche Identifikationsnummer (natürliche Person) |
| `economic_id` | Data | Wirtschafts-Identifikationsnummer |
| `foreign_tax_id` | Data | ausländische Steuernummer |
| `from_date`, `to_date` | Date | gehalten von, bis |

**`establishments`, DocType „Company Establishment“ – Betriebsstätten** (ganze Tabelle auf Berechtigungsstufe 1)

| Feld | Typ | Inhalt |
|---|---|---|
| `establishment_name` | Data | Bezeichnung (optional) |
| `municipality`, `postal_code` | Data | Gemeinde und Postleitzahl |
| `municipality_key` | Data | Amtlicher Gemeindeschlüssel, acht Ziffern |
| `trade_tax_number` | Data | Hebenummer der Gemeinde |
| `address` | Link Address | Anschrift (optional) |
| `from_date`, `to_date` | Date | Bestehen |

**`tax_registrations`, DocType „Company Tax Registration“ – steuerliche Registrierungen** (ganze Tabelle auf Berechtigungsstufe 1)

| Feld | Typ | Inhalt |
|---|---|---|
| `kind` | Select | Tax Number (Steuernummer), VAT ID (die eigene deutsche USt-IdNr.), Economic ID (W-IdNr.), Foreign VAT ID (USt-IdNr. eines anderen Staats) |
| `scope` | Select | nur bei Steuernummer: All Taxes, VAT, Income and Trade Taxes, Wage Tax |
| `state` | Select | nur bei Steuernummer: Bundesland; nötig für die Form des Bescheids, bei der 13-stelligen Form füllt `erp_germany` es selbst |
| `number` | Data | die Nummer, wie der Benutzer sie eingibt |
| `elster_number` | Data, berechnet | Steuernummer im 13-stelligen Format für ELSTER |
| `tax_office` | Data | Finanzamt (Name) |
| `tax_office_number` | Data, berechnet | vierstellige Bundesfinanzamtsnummer aus der Steuernummer |
| `country` | Link Country | nur bei Foreign VAT ID |
| `valid_from`, `valid_to` | Date | Gültigkeit |

Mehrere Steuernummern desselben Geltungsbereichs dürfen gleichzeitig gelten, wenn sie zu verschiedenen Finanzämtern gehören (etwa für Betriebsstätten in anderen Ländern); mehrere W-IdNrn. dürfen gleichzeitig gelten, wenn sie sich im Unterscheidungsmerkmal unterscheiden (eine je Tätigkeit). Die eigene deutsche USt-IdNr. ist keine Zeile dieser Tabelle, sondern bleibt im Feld `tax_id` von ERPNext, damit es dafür genau eine Stelle gibt; sie hat keinen Zeitraum.

**`tax_regimes`, DocType „Company Tax Regime“ – Besteuerung je Zeitraum**

| Feld | Typ | Inhalt |
|---|---|---|
| `small_business` | Check | Kleinunternehmer (§ 19 UStG) |
| `vat_taxation` | Select | Agreed Consideration (Soll-Versteuerung), Received Consideration (Ist-Versteuerung, § 20 UStG) |
| `permanent_extension` | Check | Dauerfristverlängerung (§§ 46–48 UStDV); der Betrag der Sondervorauszahlung bleibt bei der App, die die Meldung abgibt |
| `from_date`, `to_date` | Date | Zeitraum |

Ein Tag ohne Zeile heißt **unbekannt**, nicht „kein Kleinunternehmer“: Die Funktionen geben dann `None` zurück, und eine App, die die Besteuerung braucht, meldet einen Befund, statt etwas anzunehmen.

**Eine Tatsache der Besteuerung festhalten.** `erp_germany.identity.record_tax_regime(company, from_date, to_date=None, *, reason, small_business=None, vat_taxation=None, permanent_extension=None, ignore_permissions=False)` hält fest, dass die genannten Angaben vom `from_date` bis zum `to_date` gelten, ohne `to_date` ab `from_date`; nicht genannte Angaben (`None`) und Tage außerhalb des Zeitraums bleiben, wie sie sind. Der Aufrufer verantwortet die Tatsache, etwa einen abgegebenen Antrag; deshalb gilt das Festhalten für den ganzen Zeitraum, gleich ob eine Zeile vor, am oder nach dem `from_date` beginnt, und in beide Richtungen (angehakt über nicht angehakt und umgekehrt, etwa eine widerrufene Dauerfristverlängerung). Eine Zeile, die über den Rand des Zeitraums reicht, wird dort geteilt und behält außerhalb ihre Werte. Damit ändert die Funktion, was das Unternehmen bisher für diese Tage angegeben hat. Nichts davon geschieht still: `reason` (Pflicht) nennt die Tatsache, und zwar nur die Meldung und ihr Datum, etwa „Antrag auf Dauerfristverlängerung 2027, abgegeben am 10.02.2027“, denn der Kommentar am Unternehmen ist für jeden sichtbar, der das Unternehmen lesen darf; das Ergebnis `{"changed", "changes", "rows", "company_warnings"}` nennt in `changes` jede Strecke von Tagen, deren Wert sich geändert hat, mit `from_date`, `to_date`, `attribute`, `old` und `new` (`old` ist `None`, wo vorher keine Zeile die Tage abdeckte), und am Unternehmen steht ein Kommentar mit dem Grund und diesen Änderungen, neben der Version, die Frappe beim Speichern festhält. Dieselbe Tatsache noch einmal ändert nichts und schreibt keinen Kommentar. Tage, die keine Zeile abdeckt, bekommen eine neue Zeile nur, wenn alle drei Angaben genannt sind, denn erfinden lässt sich nichts; das gilt auch für ein offenes Ende hinter der letzten Zeile, etwa bei einer Zeile je Kalenderjahr. Zeilen, die das Festhalten erst erzeugt oder geteilt hat, werden mit gleichem Inhalt zusammengelegt; eine Zeile, die der Benutzer selbst angelegt hat, nie. Die Funktion speichert das Unternehmen mit allen Prüfungen beim Speichern. Der Aufrufer braucht das Recht, das Unternehmen zu ändern; ein Benutzer ohne dieses Recht, etwa einer mit Accounts User, kann nur festhalten, wenn der Aufrufer `ignore_permissions=True` übergibt, und dann verantwortet der Aufrufer die Entscheidung. Eine abgelehnte Tatsache löst `erp_germany.identity.TaxRegimeRefused` aus, eine Unterklasse von `frappe.ValidationError`, mit `code`: `tax_regime.nothing` (keine Angabe genannt), `tax_regime.range` (Ende vor Beginn), `tax_regime.value` (keine Versteuerungsart von ERP-Germany), `tax_regime.unknown_days` (Tage ohne Zeile, aber nicht alle drei Angaben genannt; die Meldung bittet, die Besteuerung dieser Tage zuerst am Unternehmen einzutragen) und `tax_regime.company_not_saved` (das Festhalten war in Ordnung, aber das Unternehmen lässt sich so nicht speichern, etwa wegen eines älteren ungültigen Werts an anderer Stelle; die Meldung enthält die des Speicherns). Hinweise, die das Speichern zu anderen Zeilen des Unternehmens gibt, erscheinen nicht beim Benutzer des Aufrufers, sondern als Texte in `company_warnings`. Im Fall `company_not_saved` setzt die Funktion auf einen Savepoint zurück: Vom Festhalten bleibt nichts halb geschrieben, und was der Aufrufer vorher in derselben Transaktion getan hat, bleibt erhalten, sodass er seine eigene Arbeit fortsetzen kann.

**Viele Tage auf einmal.** Braucht eine App die Besteuerung für viele Tage einer Liste, etwa für jede Rechnung eines Monats, holt sie mit `tax_regimes(company, from_date, to_date)` einmal die Zeilen des ganzen Zeitraums und fragt dann je Tag `erp_germany.identity_rules.regime_on(rows, day)` (`day` als `datetime.date`; das Modul braucht kein Frappe und wird erst in der Funktion importiert). Es gibt die Zeile des Tags zurück oder `None`, wenn keine Zeile den Tag abdeckt, nach derselben Regel wie `tax_regime`; ein solcher Tag ist unbekannt wie oben. Die Regel, wann eine Zeile einen Tag abdeckt, schreibt die App also nicht nach.

### Berechtigungen

| Rolle | Stufe 0 (Felder am Unternehmen, Organe, Besteuerung) | Stufe 1 (Gesellschafter, Betriebsstätten, steuerliche Registrierungen, „zugleich Gesellschafter“) |
|---|---|---|
| Accounts User und die übrigen Rollen, die ERPNext `Company` lesen lässt (etwa Sales User, Purchase User) | lesen | nicht sichtbar |
| HR Manager | lesen und ändern | nicht sichtbar |
| Accounts Manager, System Manager | lesen und ändern | lesen und ändern |

Das ist so gewollt: Stufe 0 regelt ERPNext selbst, Stufe 1 gibt `erp_germany` bei der Installation nur Accounts Manager und System Manager. Der Site-Test prüft beides für Accounts User und Accounts Manager.

Gesellschafter, Betriebsstätten, steuerliche Registrierungen und das Kennzeichen „zugleich Gesellschafter“ der Organe enthalten personenbezogene und steuerliche Daten. Sie liegen auf der Berechtigungsstufe 1 des DocTypes `Company`: die Tabellenfelder am Unternehmen und jedes Feld der Kindtabellen Company Shareholder, Company Establishment und Company Tax Registration, damit auch Listen-, Berichts- und Wertabfragen auf die Kindtabellen nichts davon zeigen. `erp_germany` gibt bei der Installation den Rollen Accounts Manager und System Manager Lesen und Schreiben auf dieser Stufe; danach lässt die App diese Rechte in Ruhe, auch bei `bench migrate`, sodass ein Administrator sie ändern kann. Wer `Company` nur auf Stufe 0 lesen darf, etwa mit der Rolle Sales User, sieht diese Felder im Formular nicht. Wer Stufe 1 lesen darf, bekommt die privaten Zeilen über das Dokument `Company` und die Funktionen unten; Listen-, Berichts- und Wertabfragen auf die Kindtabellen (`frappe.get_list`, `frappe.client.get_list`, die Berichtsansicht, `frappe.client.get_value`) geben auch ihm nur die Namen der Zeilen zurück. Das zeigt der Site-Test, die Ursache in Frappe ist nicht geklärt; andere Apps bauen deshalb weder auf solche Abfragen noch auf einen Export der Kindtabellen. Frappe führt die Berechtigungen von `Company` ab dann als eigene Regeln der Site (Custom DocPerm), mit jeder Standardregel unverändert und nur den Regeln auf Stufe 1 dazu; spätere Änderungen von ERPNext an den Standardrechten von `Company` übernimmt die Site dann nicht mehr von selbst.

Die Funktionen unten halten sich daran: `shareholders`, `establishments` und `tax_registration` (außer für die USt-IdNr.) lösen für einen Benutzer ohne Stufe 1 `frappe.PermissionError` aus, statt leer zu antworten, damit etwa eine Meldung nicht still ohne Steuernummer entsteht. Serverseitiger Code einer anderen App, der den Wert für einen eigenen Zweck braucht, übergibt ausdrücklich `ignore_permissions=True`; der Aufrufer entscheidet dann selbst, wer das Ergebnis zu sehen bekommt. `officers` und `managing_directors` geben die Organe ohne `is_shareholder` zurück. `legal_block` gibt jedem Benutzer die Pflichtangaben einschließlich der Steuernummer für die Umsatzsteuer, denn sie stehen ohnehin auf jedem Geschäftsbrief und jeder Rechnung; so druckt auch ein Benutzer ohne Stufe 1 eine Rechnung vollständig.

### Prüfungen beim Speichern

Die Prüfungen der Steuernummer und der steuerlichen Identifikationsnummer folgen dem ELSTER-Dokument „Prüfung der Steuer- und Steueridentifikationsnummer“ (Stand 16. November 2026). Jede Prüfung verhindert das Speichern, außer einer falschen Prüfziffer, die nur ein Hinweis ist.

- Steuernummer: die Form des Bescheids ihres Bundeslands nach Tabelle 4-1, mit oder ohne `/` und Leerzeichen (in Hessen auch ohne die führende 0), oder die 13-stellige Form, die ihr Bundesland selbst nennt; die formalen Prüfungen aus Abschnitt 5: Bezirk nicht 000, 998 oder 999 (in Nordrhein-Westfalen nicht 0000, 0998, 0999), Bezirk ab 100 in Bayern, Brandenburg, Mecklenburg-Vorpommern, Saarland, Sachsen, Sachsen-Anhalt und Thüringen, in Bayern nicht Bezirk 999 mit Unterscheidungsnummer 9999 und Prüfziffer 9, in Nordrhein-Westfalen Unterscheidungsnummer und Prüfziffer über 0009. Die Prüfziffer nach Abschnitt 6 und 7 (11er-Verfahren, 2er-Verfahren, modifiziertes 11er-Verfahren, Berlin A und B nach Finanzamt und Bezirk) ist ein Hinweis. Ob das Finanzamt in der Liste der von ELSTER unterstützten Finanzämter steht, prüft `erp_germany` nicht, weil es diese Liste nicht mitbringt.
- Steuerliche Identifikationsnummer: elf Ziffern; unter den ersten zehn genau eine Ziffer zwei- oder dreimal, nie dreimal hintereinander. Eine führende 0 (nur Test-Identifikationsnummern) und eine falsche Prüfziffer (ISO 7064, MOD 11,10) sind Hinweise.
- USt-IdNr. in `tax_id`: beginnt sie mit `DE`, müssen neun Ziffern folgen; eine falsche Prüfziffer ist ein Hinweis. Andere Inhalte lässt `erp_germany` unberührt.
- Zeile „VAT ID“ der steuerlichen Registrierungen: eine deutsche USt-IdNr. wie in `tax_id` geprüft; zwei Zeilen „VAT ID“ dürfen sich zeitlich nicht überschneiden. Hat `tax_id` die Form einer USt-IdNr. und stimmt mit keiner Zeile „VAT ID“ überein, wird das Speichern abgelehnt, statt still eine der beiden zu nehmen.

Ein Fehler lehnt das Speichern ab; die Meldung „Recht und Steuern: nicht gespeichert“ nennt alle Fehler und darunter, nach „Bitte prüfen Sie außerdem:“, alle Hinweise desselben Speicherns. Ein Hinweis allein, etwa eine Prüfziffer, die nicht passt, lässt das Speichern zu und erscheint orange als „Gespeichert, bitte prüfen“. Tage und Zahlen in den Meldungen stehen im Format des Benutzers.
- W-IdNr.: `DE`, neun Ziffern, optional `-` und fünf Ziffern ab `00001`; eine falsche Prüfziffer ist ein Hinweis.
- Ausländische USt-IdNr.: das Präfix ihres Landes (Griechenland `EL`, Vereinigtes Königreich `GB` oder `XI` für Nordirland), dann zwei bis dreizehn Buchstaben oder Ziffern; die Schweiz in der Form `CHE-123.456.789 MWST` (oder `TVA`, `IVA`).
- Amtlicher Gemeindeschlüssel: acht Ziffern.
- Persönlich haftende Gesellschafterin, die ein Unternehmen ist: mit Sitz.
- Zeiträume: `to_date` nicht vor `from_date`; keine Überschneidung bei derselben Person in derselben Funktion, demselben Gesellschafter, derselben Betriebsstätte (Gemeindeschlüssel), derselben W-IdNr., derselben ausländischen USt-IdNr. eines Landes, Steuernummern desselben Finanzamts und Geltungsbereichs (All Taxes überschneidet sich mit jedem Geltungsbereich) und bei den Zeilen der Besteuerung untereinander.
- Gesellschafter: Die Anteile, die an einem Tag gleichzeitig gelten, ergeben zusammen höchstens 100 %.

Platzhalter wie `DE123456789` in Beispiel- und Testdaten haben die richtige Form, aber keine gültige Prüfziffer; deshalb ist die Prüfziffer nur ein Hinweis.

**Eine Umsetzung für die Familie.** Die Prüfungen stehen im Modul `erp_germany.tax_ids`, ohne Frappe. Der Einstieg ist `validate(kind, value, state=None, country_code=None)` mit `kind` aus `tax_number`, `tax_id_number`, `vat_id`, `economic_id`, `foreign_vat_id`, `municipality_key`; es gibt eine Liste von `Finding(code, severity, value)` zurück, leer bei einer richtigen Nummer, `severity` ist `blocking` oder `warning`. Die Codes: `tax_number.needs_state`, `tax_number.not_of_state`, `tax_number.form`, `tax_number.without_tax_office` (bayerische Form des Bescheids ohne Finanzamtsnummer; nötig ist die 13-stellige Form oder die Form mit Finanzamt), `tax_number.district`, `tax_number.personal_number`, `tax_number.check_digit`, `tax_id_number.form`, `tax_id_number.test`, `tax_id_number.check_digit`, `vat_id.form`, `vat_id.check_digit`, `economic_id.form`, `economic_id.check_digit`, `foreign_vat_id.country`, `foreign_vat_id.form`, `municipality_key.form`; jeder Code auf `.check_digit` und `tax_id_number.test` ist eine Warnung, alle anderen sind Fehler. Dazu `elster_tax_number(state, number)` (Bescheid oder 13-stellig nach 13-stellig), `notice_tax_number(elster)` (13-stellig nach der Form des Bescheids des Landes), `state_of(elster, as_code=False)`, `state_name(state)` und `state_code(state)`; überall darf das Bundesland als Name oder als Kürzel (BW, BY, BE, BB, HB, HH, HE, MV, NI, NW, RP, SL, SN, ST, SH, TH) stehen. Andere Apps der Familie rufen das Modul zur Laufzeit auf, statt eigene Prüfungen zu halten; Steuerbote hat heute eine eigene und stellt auf diese um.

### Funktionen

Alle Funktionen liegen im Modul `erp_germany.identity`, nehmen den Namen des Unternehmens und einen Stichtag und geben einfache Werte, Listen oder Dictionaries zurück (keine Dokumente). Ein unbekanntes Unternehmen löst `frappe.DoesNotExistError` aus, ein leerer oder unlesbarer Stichtag `frappe.ValidationError`.

| Funktion | Ergebnis |
|---|---|
| `legal_identity(company)` | Dictionary mit `company_name`, `legal_form`, `legal_form_other`, `registered_office`, `place_of_management`, den Feldern `filing_*`, `share_capital`, `outstanding_contributions`, `currency`, `business_purpose`, `register_type`, `register_number`, `register_court`, `vat_id`; `vat_id` ist die USt-IdNr. der Zeile „VAT ID“, die zuletzt beginnt; nur ohne jede Zeile „VAT ID“ `tax_id`, wenn es die Form einer USt-IdNr. hat; sonst leer; für einen Stichtag `vat_id(company, on)` |
| `officers(company, on, roles=None)` | Liste der Funktionsträger, die am Stichtag im Amt sind, je ein Dictionary mit den Feldern der Zeile; `roles` schränkt auf diese Funktionen ein |
| `managing_directors(company, on)` | wie `officers` mit den Funktionen Managing Director, Executive Board Chair und Executive Board Member (Vorsitz zuerst) |
| `shareholders(company, on)` | Liste der Gesellschafter am Stichtag (Stufe 1) |
| `officers_between(company, from_date, to_date, roles=None)` | die Funktionsträger, die an mindestens einem Tag von `from_date` bis `to_date` (beide eingeschlossen) im Amt sind, nach ihrem ersten Tag; Rechte wie bei `officers` |
| `shareholders_between(company, from_date, to_date)` | die Gesellschafter an mindestens einem Tag des Zeitraums, nach ihrem ersten Tag (Stufe 1, `ignore_permissions` wie bei `shareholders`) |
| `establishments(company, on)` | Liste der Betriebsstätten am Stichtag (Stufe 1) |
| `tax_registration(company, kind, on, scope=None)` | die Registrierung dieser Art am Stichtag als Dictionary oder `None`, bei mehreren die erste der Tabelle (Stufe 1). Für `kind="VAT ID"` dasselbe wie `vat_id` (`{"kind": "VAT ID", "number": …}`), für jeden Benutzer. Für eine Steuernummer mit `scope` die Zeile genau dieses Geltungsbereichs, sonst die mit All Taxes |
| `vat_id(company, on)` | die eigene USt-IdNr. am Stichtag, für jeden Benutzer, denn jede Rechnung druckt sie: Gibt es Zeilen „VAT ID“ in den steuerlichen Registrierungen, die Zeile, die an dem Tag gilt, und ohne eine solche keine, damit keine USt-IdNr. vor ihrer Erteilung erscheint; ohne jede Zeile „VAT ID“ `tax_id`, wenn es die Form einer USt-IdNr. hat; sonst leer. `legal_block` und die E-Rechnung nehmen dieselbe Antwort |
| `tax_regime(company, on)` | die Zeile der Besteuerung am Stichtag als Dictionary (`small_business`, `vat_taxation`, `permanent_extension`, `from_date`, `to_date`) oder `None`, wenn sie unbekannt ist |
| `establishments_between(company, from_date, to_date)` | die Betriebsstätten an mindestens einem Tag des Zeitraums, nach ihrem ersten Tag (Stufe 1, `ignore_permissions` wie bei `establishments`) |
| `tax_regimes(company, from_date, to_date)` | die Zeilen der Besteuerung, die mindestens einen Tag von `from_date` bis `to_date` (beide eingeschlossen) abdecken, nach ihrem ersten Tag, je ein Dictionary wie bei `tax_regime`; eine leere Liste, wenn keine Zeile in den Zeitraum fällt. Ein Zeitraum, der vor seinem Beginn endet, löst `frappe.ValidationError` aus |
| `is_small_business(company, on)` | `True` oder `False`, wenn eine Zeile den Tag abdeckt, sonst `None` |
| `legal_block(company, on, lang=None)` | die Pflichtangaben für Geschäftsbriefe (§ 35a GmbHG, § 80 AktG, §§ 37a, 125a, 177a HGB) und Rechnungen (§ 14 Abs. 4 Nr. 2 UStG), für jeden Benutzer, siehe unten |

`legal_block` gibt ein Dictionary zurück:

| Schlüssel | Inhalt |
|---|---|
| `company_name` | Name des Unternehmens |
| `legal_form`, `registered_office` | wie oben; bei „Other“ der Text aus `legal_form_other` |
| `register` | Registerart und -nummer, etwa `HRB 12345` |
| `register_court` | Registergericht, etwa `Amtsgericht Musterstadt` |
| `managing_directors` | Liste der Namen der Geschäftsführung am Stichtag |
| `executive_board` | Liste der Namen des Vorstands, die oder der Vorsitzende mit dem Zusatz „(Vorsitz)“ |
| `liable_partners` | Liste der persönlich haftenden Gesellschafter, ein Unternehmen mit Sitz, Registergericht, Register und seinen Geschäftsführern |
| `supervisory_board_chair` | Name der oder des Vorsitzenden des Aufsichtsrats |
| `share_capital` | formatierter Betrag des Kapitals mit Währung, wenn erfasst |
| `vat_id`, `tax_number` | USt-IdNr. und Steuernummer (die für die Umsatzsteuer, sonst die für alle Steuern) |
| `lines` | dieselben Angaben als fertige Zeilen in der Sprache `lang` (ohne Angabe die des Benutzers), etwa `Sitz: Musterstadt`, `Registergericht: Amtsgericht Musterstadt, HRB 12345`, `Geschäftsführer: Erika Mustermann, Max Mustermann` |

`legal_block` steht auch Druckformaten als Jinja-Methode `erp_germany_legal_block` zur Verfügung.

### E-Rechnung

Ist eu_einvoice installiert, schreibt `erp_germany` die rechtlichen Angaben des Verkäufers in jede E-Rechnung einer Ausgangsrechnung, im Hook `after_einvoice_generation`, den eu_einvoice mit seinem Dokument der Bibliothek drafthorse aufruft, bevor es das XML schreibt (`erp_germany.einvoice.write_seller`). `erp_germany` importiert dafür weder eu_einvoice noch drafthorse; Briefbote schreibt die Lastschrift auf dieselbe Weise. Die Angaben gelten am Rechnungsdatum, in der Sprache der Rechnung:

- **BT-32** (Steuernummer des Verkäufers, Schema `FC`): die Steuernummer für die Umsatzsteuer, sonst die für alle Steuern, zusätzlich zur USt-IdNr. (BT-31), wie EN 16931 es erlaubt; hat eu_einvoice schon eine Steuernummer geschrieben (weil `tax_id` keine USt-IdNr. enthält), bleibt es bei dieser.
- **BT-30** (Registrierungskennung): Registerart und -nummer, etwa `HRB 12345`. Ohne Schema-Kennung, denn die Codeliste ISO 6523 hat kein Schema für das deutsche Handelsregister; das Registergericht steht in BT-33.
- **BT-33** (weitere rechtliche Angaben): die Zeilen von `legal_block` ohne Name, USt-IdNr. und Steuernummer, durch `; ` getrennt.

Welche Felder `erp_germany` schreibt, hängt vom Profil der Rechnung ab, denn eu_einvoice prüft das XML gegen das Schema des Profils: BT-30 und BT-32 in BASIC, EN 16931, XRECHNUNG und EXTENDED, BT-33 nur in EN 16931, XRECHNUNG und EXTENDED; das Schema von BASIC hat BT-33 nicht. Ein anderes Profil bekommt nichts von `erp_germany`.

Die USt-IdNr. (BT-31) schreibt eu_einvoice aus `tax_id` und lässt sie bewusst weg, wenn eine Zeile der Rechnung nicht steuerbar ist (Kategorie O, BR-O-02). `erp_germany` schreibt die USt-IdNr. von `vat_id` am Tag der Rechnung: Es ersetzt eine, die eu_einvoice geschrieben hat, und fügt sie hinzu, wo eu_einvoice keine schrieb, etwa weil `tax_id` die Steuernummer hält; eine innergemeinschaftliche Lieferung (Kategorie K) verlangt sie (BR-IC-02). Hinzugefügt wird sie nicht, wenn die Rechnung eine nicht steuerbare Zeile hat, nach derselben Prüfung, mit der eu_einvoice sie weglässt (zur Laufzeit von eu_einvoice geholt), und auch nicht, wenn sich das nicht feststellen lässt. Nennen die steuerlichen Registrierungen USt-IdNrn., aber keine gilt am Tag der Rechnung, entfernt `erp_germany` die USt-IdNr., die eu_einvoice aus `tax_id` geschrieben hat, wie die Pflichtangaben keine drucken. Der Site-Test baut eine vollständige Rechnung mit 19 % Umsatzsteuer, für die die Schematron-Prüfung von eu_einvoice in keinem Profil eine verletzte Geschäftsregel meldet, ohne und mit den Angaben des Verkäufers, und prüft Rechnungen der Kategorien K, AE und O auf die Regeln zur USt-IdNr. des Verkäufers.

### Woher die Felder kommen

Die folgenden Felder der anderen Apps haben hier ihren Platz. Jede App liest danach von hier und entfernt ihr eigenes Feld; ein einmaliger Patch der App kopiert vorhandene Werte, solange das Ziel leer ist.

| App, DocType | altes Feld | neues Feld |
|---|---|---|
| Steuerbote, Annual Filing Settings | `legal_form` | `Company.legal_form` |
| | `business_purpose` | `Company.business_purpose` |
| | `management_seat` | `Company.place_of_management` |
| | `registered_seat` | `Company.registered_office` |
| | `register_court`, `register_type`, `register_number` | `Company.register_*` (erpnext_germany oder `erp_germany`) |
| | `income_tax_number`, `elster_income_tax_number` | Zeile in `tax_registrations`: Tax Number, Geltungsbereich Income and Trade Taxes; `elster_number` wird berechnet |
| | `street`, `house_number`, `house_number_suffix`, `address_supplement`, `postal_code`, `city`, `country` | `Company.filing_street`, `filing_house_number`, `filing_house_number_suffix`, `filing_address_supplement`, `filing_postal_code`, `filing_town`, `filing_country` |
| | `directors` (Annual Filing Director: `director_name`, `role`, `from_date`, `to_date`, `is_shareholder`, `signs`) | `officers`: `officer_name`, `role` (Managing Director; der Text von `role` als Funktion geht in die Wahl der Funktion auf), `from_date`, `to_date`, `is_shareholder`, `signs_annual_accounts` |
| | `shareholders` (Annual Filing Shareholder) | `shareholders` mit denselben Angaben; `street` und `postal_code_and_town` werden zu `street`, `postal_code`, `town`; `idnr` zu `tax_id_number`, `wid_nr` zu `economic_id`, `foreign_id` zu `foreign_tax_id` |
| | `establishments` (Annual Filing Establishment: `municipality`, `postal_code`, `ags`, `hebenummer`, `from_date`, `to_date`) | `establishments`: `municipality`, `postal_code`, `municipality_key`, `trade_tax_number`, `from_date`, `to_date` |
| | `years.kleinunternehmer` (je Jahr) | `tax_regimes.small_business` mit Zeitraum 1.1. bis 31.12. des Jahres |
| Steuerbote, VAT Return Settings | `state`, `tax_number`, `elster_tax_number`, `tax_office` | Zeile in `tax_registrations`: Tax Number, Geltungsbereich VAT, `state`, `number`, `tax_office`; `elster_number` wird berechnet |
| | `wid_nr` | Zeile in `tax_registrations`: Economic ID |
| | `ust_idnr` | `Company.tax_id` |
| | `taxation_type` | `tax_regimes.vat_taxation` |
| | `prepayments.dauerfristverlaengerung` (je Jahr) | `tax_regimes.permanent_extension` mit Zeitraum 1.1. bis 31.12. des Jahres; `prepayments.sondervorauszahlung` bleibt bei Steuerbote |
| Briefbote, Business Document Settings | `registered_office` | `Company.registered_office` |
| | `register_court`, `register_number` | `Company.register_court`, `Company.register_type` und `Company.register_number` |
| | `tax_number` | `tax_registrations`, Tax Number, Geltungsbereich VAT oder All Taxes |
| | `managing_directors` (Text) | `officers` mit Managing Director |
| | `executive_board` (Text) | `officers` mit Executive Board Member oder Executive Board Chair |
| | `supervisory_board_chair` | `officers` mit Supervisory Board Chair |
| | `small_business` (ohne Zeitraum) | `tax_regimes.small_business` mit Zeitraum |
| Bankbote, Reconciliation Settings | `cash_accounting` | `tax_regimes.vat_taxation` = Received Consideration |

Bewusst bei ihrer App bleiben, weil sie die Meldung oder den Druck einstellen und nicht das Unternehmen beschreiben:

- Steuerbote: welche Meldungen in welchem Rhythmus (`period_rules`, `zm_rules`), Sondervorauszahlung (`prepayments.sondervorauszahlung`), Teilnehmernummer des BZSt, Regeln der Bestätigung von USt-IdNrn., Datenlieferant (`filer_*`), Steuerberatung (`advisor_*`), Toleranzen, Kontenrahmen und Zuordnungen, Hebesätze, Beteiligungen, Vorauszahlungen, Verlustvorträge, Größenklassen, die Angaben je Jahr außer dem Kleinunternehmer (`advisor_prepares`, `no_vat_return`, frühe Anforderungen, Feststellung, Befreiung nach § 264 Abs. 3 HGB), Rechnungslegung und Finanzbücher, ERiC und seine Zertifikate.
- Briefbote: Layout, Briefbogen, Logo, Fußzeile und welche Bankkonten gedruckt werden, Anschrift für den Briefkopf (`company_address`), Leistungsnachweis, Lieferschein, Steuerfälle der Vorlagen.
- Bankbote: alles außer `cash_accounting`.

### Beim Migrieren

`erp_germany.identity.describe()` gibt `{"app": "erp_germany", "version": …, "interface": 1, "functions": [...], "schema": True/False, "row_fields": {"first_day_derived": [...]}}` zurück und löst nie aus, auch nicht vor dem Modell-Sync oder auf einer halb migrierten Site: Dann ist `schema` `False`, und `row_fields` nennt nur Tabellen, deren DocType und Feld schon da sind. Im Einzelnen: `interface` wächst nur mit einer Änderung, die ein Aufrufer kennen muss; `functions` nennt die Funktionen von `erp_germany.identity`, die er rufen darf, darunter `may_read_private`; dazu darf er die Ausnahme `erp_germany.identity.TaxRegimeRefused` fangen; `schema` sagt, ob die Felder und Kindtabellen der Identität am Unternehmen schon da sind; `row_fields` nennt Felder der Zeilen, nach denen eine App fragen kann, mit den Tabellen, die sie haben: `{"first_day_derived": ["officers", "shareholders", "establishments", "tax_registrations", "tax_regimes"]}`. Fehlt der Schlüssel oder eine Tabelle darin, hat die Site eine ältere Version von `erp_germany`, und die App setzt das Feld nicht.

Welche Antworten das Feld tragen: die Zeilen von `officers`, `officers_between`, `managing_directors`, `shareholders`, `shareholders_between`, `establishments`, `establishments_between`, `tax_regime`, `tax_regimes` und von `tax_registration` für jede Art außer der USt-IdNr., als `True` oder `False`, denn wer eine Zeile weitergibt, etwa an eine Meldung, soll sehen können, dass ihr erster Tag noch nicht bestätigt ist. Ohne das Feld bleiben `legal_identity`, `legal_block`, `vat_id`, `tax_registration` für die USt-IdNr. und `is_small_business`: Sie geben einzelne Werte für den Druck oder eine Entscheidung zurück, und ein abgeleiteter erster Tag ändert an diesen Werten nichts.

Frappe migriert in dieser Reihenfolge: die Hooks `before_migrate` aller Apps, die Patches `pre_model_sync` aller Apps, der Modell-Sync (die DocTypes aller Apps, darunter die Kindtabellen von `erp_germany`), die Patches `post_model_sync` aller Apps, dann Fixtures und Anpassungen und zuletzt die Hooks `after_migrate`. Die Felder am Unternehmen legt `erp_germany` in `after_migrate` an, also nach den Patches anderer Apps. Ein Patch einer anderen App, der im selben `bench migrate` die Identität schreibt, etwa um Daten aus eigenen alten Feldern zu übernehmen, steht deshalb unter `[post_model_sync]` und ruft vorher `erp_germany.install.ensure_identity_schema()` auf: Sie legt die Felder an wie `after_migrate`, darf beliebig oft gerufen werden und bricht vor dem Modell-Sync mit einer Meldung ab, statt Felder ohne ihre Kindtabellen anzulegen. Danach darf sich der Patch auf die Felder und Tabellen dieser Seite verlassen; `describe()["schema"]` ist dann `True`.

**Werte einer anderen App einmalig übernehmen.** Zieht eine andere App ihre bisherigen Felder hierher um, etwa Rechtsform, Sitz, Stammkapital, Organe, Gesellschafter oder Betriebsstätten, schreibt sie über das gewöhnliche Speichern des Unternehmens, in einem eigenen Patch unter `[post_model_sync]`:

1. `erp_germany.install.ensure_identity_schema()` aufrufen.
2. Für jedes Unternehmen einen Savepoint setzen, `frappe.get_doc("Company", name)` laden und nur dort Werte setzen, wo das Ziel leer ist: ein Feld ohne Wert, eine Kindtabelle ohne Zeilen. Vorhandene Werte bleiben, auch wenn sie anders lauten.
   Den ersten Tag einer Zeile (`from_date`, bei steuerlichen Registrierungen `valid_from`) leitet die App nach dieser Regel ab, wenn ihre alten Daten keinen hatten: **Der erste Tag ist das Gründungsdatum des Unternehmens (`date_of_establishment`), wenn es gesetzt ist, sonst `date_of_incorporation`; sonst der 1. Januar des Jahres des frühesten datierten Datensatzes, den die übernehmende App hält; nie der Tag der Migration. Jede so angelegte Zeile bekommt `first_day_derived = 1`.** Die Seite Deutsche Grundeinstellungen listet sie dann für einen Menschen zum Bestätigen. Hatte die alte Angabe einen ersten Tag, übernimmt die App ihn und setzt das Feld nicht. Ob die Site das Feld hat, sagt `describe()["row_fields"]`.
3. `doc.save(ignore_permissions=True)`; das Speichern läuft mit allen Prüfungen.
4. Lehnt eine Prüfung das Unternehmen ab, auf den Savepoint zurücksetzen, ins Fehlerprotokoll nur schreiben, welches Unternehmen welche Angaben nicht bekommen hat (`frappe.log_error` mit `message`, ohne die Werte), und mit dem nächsten Unternehmen weitermachen; der Benutzer trägt die Werte dann am Unternehmen nach. Ohne `message` speichert `frappe.log_error` den Traceback, und der enthält mit der Meldung der Prüfung die abgelehnten Werte, also personenbezogene und steuerliche Daten, im Fehlerprotokoll, das mehr Benutzer lesen dürfen als Stufe 1 des Unternehmens.

Ein Beispiel:

```python
import frappe


def execute():
	from erp_germany import install

	install.ensure_identity_schema()
	for name in frappe.get_all("Company", pluck="name"):
		frappe.db.savepoint("move_identity")
		try:
			doc = frappe.get_doc("Company", name)
			if not doc.get("registered_office"):
				doc.registered_office = old_registered_office(name)
			if not doc.get("officers"):
				for row in old_managing_directors(name):
					doc.append("officers", row)
			doc.save(ignore_permissions=True)
		except frappe.ValidationError:
			frappe.db.rollback(save_point="move_identity")
			frappe.log_error(
				title=f"Identity of {name} not taken over",
				message=f"{name}: registered office and management were not taken over; enter them on the company.",
			)
```

Das ist neben `record_tax_regime` der einzige vorgesehene Weg, auf dem eine andere App die Identität schreibt, und er gilt nur für diese einmalige Übernahme.

## Steueranteil einer Zahlung

Bei Ist-Versteuerung (§ 20 UStG) wird die Umsatzsteuer mit der Zahlung fällig. Wie viel Steuer in einer Zahlung steckt, rechnet das Modul `erp_germany.vat_share`, damit die App, die den Anteil bucht, und die App, die ihn meldet, auf den Cent dasselbe Ergebnis haben. Es braucht weder Frappe noch ein Unternehmen; ob ein Unternehmen nach vereinnahmten Entgelten versteuert, sagt `tax_regime`. Beträge und Steuersatz (in Prozent) sind `decimal.Decimal`, alles andere löst `TypeError` aus.

| Funktion | Ergebnis |
|---|---|
| `tax_share(amount, rate)` | die im Betrag enthaltene Steuer, Betrag × Satz / (100 + Satz), einmal kaufmännisch auf den Cent gerundet |
| `tax_of_payment(amount, rate, *, tax, transferred, settles)` | der Teil der Steuer `tax` einer Rechnung, den diese Zahlung trägt: ihr Anteil oder, wenn sie die Rechnung ausgleicht (`settles`), der Rest, den die früheren Zahlungen (`transferred`) übrig ließen. Wäre das mehr als der Rest oder weniger als nichts, löst sie `BeyondTax` mit `amount` und `rest` aus |

- **Nur für Rechnungen mit einem Steuersatz.** Teilzahlungen auf Rechnungen mit mehreren Sätzen, Skonto, Anzahlungen und Gutschriften lehnt die aufrufende App selbst ab; das Modul kennt sie nicht.
- **Rundung.** Eine Vorschrift, die die Rundung des Anteils nennt, ist uns nicht bekannt; kaufmännisch auf den Cent ist eine Annahme. Weil die ausgleichende Zahlung den Rest trägt, ergeben die Teile zusammen immer die Steuer der Rechnung.
- **Eine App, die auch ohne `erp_germany` läuft,** ruft die Funktionen erst auf, wenn die App auf der Site ist, und sagt sonst, dass der Anteil nicht gebucht wird.
- **Testfälle.** `tests/vat_share_cases.json` enthält erfundene Fälle mit Ergebnis; andere Apps dürfen die Datei für ihre Tests übernehmen.

## Nummernkreise


### Präfix des Unternehmens

| Feld | Typ | Inhalt |
|---|---|---|
| `Company.document_prefix` | Data | Präfix der Belegnummern dieses Unternehmens, etwa `MG-`; leer: das Kürzel des Unternehmens mit `-` |

Die Variable `DOCPREFIX` steht in jeder Nummernserie und jeder Regel der Dokumentenbenennung (Document Naming Rule) für dieses Präfix, gelesen aus dem Feld `company` des Belegs: `.DOCPREFIX.RE-.YYYY.-.#####` ergibt `MG-RE-2027-00001`. Frappe zählt je entstehendem Präfix, also je Unternehmen, Belegart und Jahr. Ein Beleg ohne Unternehmen bekommt ein leeres Präfix. Die Variable ist über den Hook `naming_series_variables` registriert, wie ERPNext es für `ABBR` und `FY` tut. Weil Frappe eine Document Naming Rule vor der Nummernserie eines Belegs anwendet und ihr Präfix mit dem Beleg auflöst, braucht es kein Feld je DocType, aus dem die Serie das Präfix liest.

### Einstellungen Nummernkreise

Der Single-DocType „Document Numbering Settings“ (Einstellungen Nummernkreise, nur System Manager) hält je Belegart eine Zeile „Numbered Document Type“ (`document_type`, `enabled`, `series`, `digits`, `naming_rule`); `series` enthält weder `#` noch `DOCPREFIX`, `digits` liegt zwischen 3 und 10, und nur DocTypes mit einem Feld `company`, das auf `Company` verweist, sind erlaubt. Für jede Zeile legt `erp_germany` eine Document Naming Rule mit dem Präfix `.DOCPREFIX.` + `series`, der Priorität 100 und ohne Bedingungen an und verknüpft sie in `naming_rule`; ausgeschaltet wird die Regel deaktiviert, und die Belegart nummeriert wieder nach ihrer Nummernserie von ERPNext; eine Zeile, die entfernt wird, deaktiviert ihre Regel.

- **Welche Regeln den Einstellungen gehören.** Nur die, auf die eine Zeile verweist. Eigene Regeln eines Benutzers, auch solche mit `DOCPREFIX`, ändern die Einstellungen nie. Eine eigene Regel mit Bedingung (etwa nur für Umbuchungen) und höherer Priorität gilt weiter für die Belege, auf die ihre Bedingung passt.
- **Eine eigene Regel ohne Bedingung** mit Priorität 100 oder höher für dieselbe Belegart würde jeden Beleg benennen, bevor die Regel der Einstellungen greift. Die Einstellungen lassen sich dann nicht speichern und nennen diese Regel.
- **Gelöschte Entwürfe.** Frappe gibt beim Löschen die Nummer des letzten Belegs einer Nummernserie zurück. Für Belege, die eine Regel der Einstellungen benannt hat, tut `erp_germany` dasselbe (Hook `on_trash`): Ist der gelöschte Beleg ein Entwurf, der nie gebucht war, und der letzte seines Präfixes, bekommt der nächste seine Nummer; ein älterer hinterlässt eine Lücke, wie bei Frappe, und ein stornierter behält seine Nummer, denn er war gebucht und kann draußen schon bekannt sein. Frappe setzt nach `on_trash` den Zähler über die Nummernserie des Belegs zurück und trifft dabei den Zähler einer Regel, deren Präfix gleich lang ist; für einen gebuchten oder stornierten Beleg stellt `erp_germany` den Zähler danach wieder her (Hook `after_delete`). Wo erpnext_germany das Löschen anderer als des letzten Belegs verbietet, bleibt es dabei.
- **Berichtigte Belege** heißen wie bei Frappe nach dem ursprünglichen mit `-1`, `-2`.

Eine App der Familie, deren buchbare Belege ein Feld `company` haben, muss nichts tun: Die Aktion „Alle Belegarten hinzufügen“ findet jeden buchbaren DocType mit einem Link `company` auf `Company`. Eine Serie darf Felder des Belegs verwenden, etwa `.year.` für das Jahr des Zeitraums einer Meldung.

### Nummern für Kunden und Lieferanten

| Feld der Einstellungen | Inhalt |
|---|---|
| `number_customers`, `customer_from`, `customer_to` | Kunden bekommen als ID die nächste freie Nummer in diesem Bereich, etwa 10000 bis 69999 aus den üblichen Nummernbereichen für Debitoren und Kreditoren |
| `number_suppliers`, `supplier_from`, `supplier_to` | dasselbe für Lieferanten, etwa 70000 bis 99999 |

Die Nummer vergibt der Hook `autoname` an Customer und Supplier nach dem eigenen `autoname` von ERPNext, ist also unabhängig von „Kunden benennen nach“ in den Vertriebseinstellungen; mit „Naming Series“ dort verbraucht ERPNext vorher eine Nummer seiner eigenen Serie. Eine schon vergebene Nummer wird übersprungen, und ist der Bereich ausgeschöpft, lehnt die App das Anlegen ab. Die ID eines Kunden oder Lieferanten ist dann seine Nummer; Verknüpfungen zeigen seinen Namen (Property Setter `show_title_field_in_link`, den die App beim Abschalten wieder entfernt). Der Zähler liegt in der Tabelle der Nummernserien unter dem Schlüssel `erp_germany.Customer` bzw. `erp_germany.Supplier`; das Speichern der Einstellungen legt ihn an, hinter der höchsten Nummer im Bereich. Die Aktion „Zähler ausrichten“ und die Funktion `erp_germany.numbering.align_party_counters()` setzen ihn hinter die höchste vergebene Nummer, etwa nach einem Import, nie zurück, und geben je Art die neue Stellung zurück.

## Grundeinstellungen


Der Single-DocType „German Baseline“ (Deutsche Grundeinstellungen; ändern und anwenden darf nur System Manager, Accounts Manager darf die Seite und ihre Vorschau lesen, ohne etwas anzuwenden) zeigt die Grundeinstellungen als Liste, jede einzeln abschaltbar, mit einer Vorschau dessen, was sich ändern würde, und einer Aktion „Anwenden“, die erst nach einer Vorschau geht. Nichts davon geschieht beim Installieren oder bei `bench migrate`; ein zweites Anwenden ändert nur, was inzwischen abweicht.

| Schlüssel | Inhalt |
|---|---|
| `rounding` | kaufmännisches Runden in den Systemeinstellungen (`rounding_method`); hat die Site schon Buchungen, warnt die Vorschau, dass ab dann anders gerundet wird |
| `immutable_ledger` | unveränderliches Hauptbuch (`enable_immutable_ledger`); Löschen eines Belegs löscht keine Buchungen (`delete_linked_ledger_entries` aus) |
| `fiscal_years` | Geschäftsjahre als Kalenderjahre für das Jahr des Tags, den die Vorschau zeigt, und das nächste; ein Geschäftsjahr, das einen Teil davon schon abdeckt, verhindert das Anlegen und steht als Hinweis in der Vorschau. Das Anwenden nimmt den Tag der Vorschau, nicht den Tag des Anwendens |
| `unit_codes` | Codes der UN/ECE-Empfehlung 20 an den gängigen Maßeinheiten von ERPNext (etwa Hour → HUR, Nos → H87, Kg → KGM), in der ersten vorhandenen Codeliste der Einheiten in der Reihenfolge, in der eu_einvoice sie liest (Empfehlung 20, Empfehlung 21, Liste nach EN 16931, die eu_einvoice bei der Installation importiert); eine Einheit, die dort schon einen Code hat, bleibt |
| `payment_terms` | Zahlungsbedingungen und ihre Vorlagen „Sofort ohne Abzug“, „7 Tage netto“, „14 Tage netto“, „30 Tage netto“ mit einem Text für die Rechnung |
| `protect_attachments` | Anhänge gebuchter Belege lassen sich nicht löschen (`protect_attached_files`) |
| `delete_rights` | Löschen gebuchter Belegarten darf nur die Rolle „Voucher Deleter“ (Belege löschen). Sie bekommt je Belegart nur „Auswählen“ und „Löschen“ (Frappe verlangt in jeder Regel mindestens ein Grundrecht, „Auswählen“ ist das geringste); lesen kann ein Benutzer die Belege weiter nur über seine anderen Rollen. Löschen setzt bei diesen Belegarten für jeden Benutzer das Recht voraus, den Beleg zu lesen (Hook `on_trash`, `erp_germany.baseline.guard_delete`), auch mit Benutzerberechtigungen je Unternehmen; die Rolle löscht also nur, was ihr Benutzer über andere Rollen lesen darf. Die Prüfung gilt für die Belegarten, die die Vorschau als gebuchte Belege führt; Servercode, der mit `ignore_permissions=True` löscht, entscheidet selbst, wie bei der Prüfung des Löschrechts durch Frappe. Frappe löscht nie einen gebuchten Beleg; einen stornierten kann die Rolle löschen, solange das unveränderliche Hauptbuch aus ist. Bis die Rolle einem Benutzer zugewiesen ist, kann niemand Belege löschen; die Vorschau sagt das. Die App ändert die Rechte über die Rechteverwaltung von Frappe (Custom DocPerm); Frappe führt die Rechte dieser DocTypes ab dann als eigene Regeln der Site, spätere Änderungen ihrer Standardrechte erreichen die Site nicht mehr, auch das sagt die Vorschau |
| `derived_first_days` | nennt jede Zeile der Identität mit „Erster Tag abgeleitet“: Unternehmen, Tabelle, was die Zeile ist (Funktion, Art, Gemeindeschlüssel, ohne Namen von Personen) und ihren ersten Tag, mit dem Hinweis, den Haken am Unternehmen zu entfernen, wenn der Tag stimmt; anzuwenden gibt es nichts |
| `private_rights` | Darf keine Rolle die Stufe 1 von `Company` lesen (Gesellschafter, Betriebsstätten, steuerliche Registrierungen), meldet die Vorschau das, und das Anwenden gibt Accounts Manager und System Manager wieder Lesen und Schreiben darauf; sonst ändert der Punkt nichts. Die App gibt diese Rechte nur bei der Installation und lässt sie bei `bench migrate` in Ruhe |

### Hook für buchbare Belege anderer Apps

Gebuchte Belegarten sind die von ERPNext und HRMS, die ins Hauptbuch buchen (Ausgangs-, Eingangs- und Kassenrechnung, Buchungssatz, Zahlung, Periodenabschluss, Neubewertung, Rechnungsdiskontierung, Mahnung, die Anlagenbelege, Spesenabrechnung, Banktransaktion), soweit sie auf der Site sind. Eine App, deren Belege Buchungen oder Meldungen festhalten, nennt sie im Hook `erp_germany_booked_documents`, damit die Punkte `protect_attachments` und `delete_rights` sie einschließen:

```python
erp_germany_booked_documents = ["VAT Return", "Annual Accounts"]
```

Nur buchbare (submittable) DocTypes zählen; was der Hook sonst nennt, bleibt außen vor und steht als Hinweis in der Vorschau.

### Funktionen

`erp_germany.baseline.preview(as_of=None)` (GET) gibt `{"as_of": "JJJJ-MM-TT", "items": [...]}` zurück: den Tag, ab dem die Geschäftsjahre gezählt werden (ohne Angabe heute), und je Punkt ein Dictionary mit `item`, `title`, `description`, `enabled`, `available`, `reason` und der Liste `changes` der Änderungen und Hinweise als Text. `erp_germany.baseline.apply(as_of)` (POST) verlangt diesen Tag, wendet die eingeschalteten und möglichen Punkte an und gibt dasselbe für die angewendeten zurück. `preview` verlangt System Manager oder Accounts Manager, `apply` System Manager; sonst lehnen beide mit einem Satz ab, der die Rolle nennt (`frappe.PermissionError`). Wer die Einstellungen nicht lesen darf, landet unter derselben Adresse auf einer Seite „German Baseline“, die sagt, welche Rollen sie öffnen dürfen, statt auf der allgemeinen Meldung von Frappe.
