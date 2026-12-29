# Schnittstellen der App erp_germany

Die App `erp_germany` ist die deutsche Grundlage der App-Familie: Sie hält die rechtliche und steuerliche Identität eines Unternehmens an einer Stelle, nummeriert Belege je Unternehmen und bringt die Grundeinstellungen, die jedes deutsche Unternehmen braucht, als Aktion mit Vorschau. Diese Seite beschreibt, was andere Apps von ihr lesen und aufrufen dürfen. Was hier nicht steht, ist keine Schnittstelle und kann sich ohne Ankündigung ändern.

> **Stand.** Die Schnittstellen entstehen in drei Pull Requests. Solange ein Abschnitt „noch nicht gemergt“ trägt, gibt es ihn in keinem Release; Name und Form stehen aber fest, andere Apps können dagegen bauen. Ändert sich etwas, steht es hier, bevor es gemergt wird.
>
> | Teil | Abschnitt | Stand |
> |---|---|---|
> | Rechtliche und steuerliche Identität | [Identität des Unternehmens](#identität-des-unternehmens) | noch nicht gemergt |
> | Nummernkreise je Unternehmen | [Nummernkreise](#nummernkreise) | noch nicht gemergt |
> | Deutsche Grundeinstellungen | [Grundeinstellungen](#grundeinstellungen) | noch nicht gemergt |

## Regeln für Apps, die diese Schnittstellen nutzen

- **Keine Abhängigkeit beim Import.** Eine App importiert `erp_germany` nie auf Modulebene. Sie liest Felder und Tabellen über den DocType `Company` und ruft Funktionen zur Laufzeit über ihren Punktnamen auf, etwa `frappe.get_attr("erp_germany.identity.officers")(company, on)`.
- **Prüfen, ob die App da ist.** `"erp_germany" in frappe.get_installed_apps()` sagt, ob die Felder und Funktionen auf der Site sind. Ohne die App fehlen sie; eine App, die sie braucht, sagt das dem Benutzer, statt eigene Felder dafür anzulegen.
- **Datum immer übergeben.** Jede Funktion, die nach einem Stichtag fragt, bekommt ihn als Argument (`datetime.date` oder `"JJJJ-MM-TT"`); keine nimmt stillschweigend das heutige Datum. Für eine Rechnung ist der Stichtag ihr Rechnungsdatum, für eine Meldung der Stichtag des Zeitraums.
- **Nur lesen.** Die Felder und Tabellen pflegt der Benutzer am Unternehmen. Eine andere App schreibt sie nicht, außer mit einem einmaligen Patch, der Werte aus ihren eigenen alten Feldern hierher kopiert, solange das Ziel leer ist.

## Identität des Unternehmens

*Noch nicht gemergt.*

Die Identität liegt als Custom Fields und Kindtabellen am DocType `Company` von ERPNext, auf dem Reiter „Recht und Steuern“ (Legal and Tax). Sie vereinigt, was bisher Steuerbote (Einstellungen Jahreserklärungen, Einstellungen Umsatzsteuer-Voranmeldung), Briefbote (Einstellungen Geschäftspost) und Bankbote (Einstellungen Abgleich) je für sich hielten.

### Felder am Unternehmen

| Feld | Typ | Inhalt |
|---|---|---|
| `legal_form` | Select | Rechtsform: Einzelunternehmen, e.K., GbR, OHG, KG, GmbH & Co. KG, UG (haftungsbeschränkt) & Co. KG, GmbH, gGmbH, UG (haftungsbeschränkt), AG, SE, KGaA, eG, e.V., PartG, PartG mbB, Stiftung |
| `registered_office` | Data | Sitz laut Gesellschaftsvertrag oder Satzung (Ort) |
| `place_of_management` | Data | Ort der Geschäftsleitung (§ 10 AO), falls abweichend vom Sitz |
| `registered_address` | Link Address | Anschrift des Unternehmens für Meldungen und Register |
| `share_capital` | Currency | Stamm- oder Grundkapital |
| `outstanding_contributions` | Currency | Gesamtbetrag der ausstehenden Einlagen (§ 35a Abs. 1 Satz 2 GmbHG) |
| `business_purpose` | Small Text | Gegenstand des Unternehmens |
| `register_type` | Select | Registerart: HRA, HRB, GnR, PR, VR |
| `register_number` | Data | Registernummer ohne Registerart |
| `register_court` | Select oder Data | Registergericht |
| `tax_id` | Data | **Feld von ERPNext:** die USt-IdNr. des Unternehmens; ERPNext und eu_einvoice lesen sie von dort |

Die drei Felder `register_*` sind die von erpnext_germany. Ist erpnext_germany installiert, legt `erp_germany` sie nicht an, sondern nutzt sie, wie sie sind (dort ist `register_court` eine Auswahl der Registergerichte). Fehlt erpnext_germany, legt `erp_germany` Felder mit denselben Namen an, `register_court` dann als Textfeld. Wird erpnext_germany später installiert, übernimmt es diese Felder mit seinen Eigenschaften; wird es entfernt, legt `erp_germany` sie wieder an, die Werte bleiben in der Datenbank. Eine App liest also immer `company.register_type`, `company.register_number` und `company.register_court`, egal welche App das Feld angelegt hat.

### Kindtabellen am Unternehmen

Jede Zeile gilt von `from_date` (Pflicht) bis `to_date` (leer: unbefristet), beide Tage eingeschlossen.

**`officers`, DocType „Company Officer“ – Geschäftsführung, Vorstand, Aufsichtsrat**

| Feld | Typ | Inhalt |
|---|---|---|
| `officer_name` | Data | Name |
| `role` | Select | Managing Director, Executive Board Member, Executive Board Chair, Supervisory Board Member, Supervisory Board Chair, Authorised Officer, Liquidator, Personally Liable Partner, Owner |
| `representation` | Select | Sole Representation, Joint Representation, No Representation |
| `is_shareholder` | Check | zugleich Gesellschafter (Gesellschafter-Geschäftsführer) |
| `signs_annual_accounts` | Check | unterschreibt den Jahresabschluss (vorbelegt) |
| `from_date`, `to_date` | Date | Amtszeit |

**`shareholders`, DocType „Company Shareholder“ – Gesellschafter**

| Feld | Typ | Inhalt |
|---|---|---|
| `shareholder_name` | Data | Name oder Firma |
| `kind` | Select | Natural Person, Corporation, Business Partnership |
| `percent` | Percent | Anteil |
| `nominal_amount` | Currency | Nennbetrag |
| `street`, `postal_code`, `town`, `country` | Data, Data, Data, Link Country | Anschrift |
| `tax_number_state`, `tax_number` | Select, Data | Bundesland und Steuernummer des Gesellschafters |
| `tax_id_number` | Data | steuerliche Identifikationsnummer (natürliche Person) |
| `economic_id` | Data | Wirtschafts-Identifikationsnummer |
| `foreign_tax_id` | Data | ausländische Steuernummer |
| `from_date`, `to_date` | Date | gehalten von, bis |

**`establishments`, DocType „Company Establishment“ – Betriebsstätten**

| Feld | Typ | Inhalt |
|---|---|---|
| `establishment_name` | Data | Bezeichnung (optional) |
| `municipality`, `postal_code` | Data | Gemeinde und Postleitzahl |
| `municipality_key` | Data | Amtlicher Gemeindeschlüssel, acht Ziffern |
| `trade_tax_number` | Data | Hebenummer der Gemeinde |
| `address` | Link Address | Anschrift (optional) |
| `from_date`, `to_date` | Date | Bestehen |

**`tax_registrations`, DocType „Company Tax Registration“ – steuerliche Registrierungen**

| Feld | Typ | Inhalt |
|---|---|---|
| `kind` | Select | Tax Number (Steuernummer), Economic ID (W-IdNr.), Foreign VAT ID (USt-IdNr. eines anderen Staats) |
| `scope` | Select | nur bei Steuernummer: All Taxes, VAT, Income and Trade Taxes, Wage Tax |
| `state` | Select | nur bei Steuernummer: Bundesland |
| `number` | Data | die Nummer, wie der Benutzer sie eingibt |
| `elster_number` | Data, berechnet | Steuernummer im 13-stelligen Format für ELSTER |
| `tax_office` | Data | Finanzamt (Name) |
| `tax_office_number` | Data, berechnet | vierstellige Bundesfinanzamtsnummer aus der Steuernummer |
| `country` | Link Country | nur bei Foreign VAT ID |
| `valid_from`, `valid_to` | Date | Gültigkeit |

Die eigene deutsche USt-IdNr. ist keine Zeile dieser Tabelle, sondern bleibt im Feld `tax_id` von ERPNext, damit es dafür genau eine Stelle gibt.

**`tax_regimes`, DocType „Company Tax Regime“ – Besteuerung je Zeitraum**

| Feld | Typ | Inhalt |
|---|---|---|
| `small_business` | Check | Kleinunternehmer (§ 19 UStG) |
| `vat_taxation` | Select | Agreed Consideration (Soll-Versteuerung), Received Consideration (Ist-Versteuerung, § 20 UStG) |
| `permanent_extension` | Check | Dauerfristverlängerung (§§ 46–48 UStDV) |
| `from_date`, `to_date` | Date | Zeitraum |

### Prüfungen beim Speichern

- Steuernummer: zum Bundesland passendes Format, entweder wie auf dem Steuerbescheid (10 oder 11 Ziffern, mit oder ohne `/` und Leerzeichen) oder 13-stellig für ELSTER. Die Prüfziffer prüft `erp_germany` nicht, denn die Länder rechnen sie unterschiedlich.
- USt-IdNr. in `tax_id`: beginnt sie mit `DE`, müssen neun Ziffern mit gültiger Prüfziffer folgen (ISO 7064, MOD 11,10). Andere Inhalte lässt `erp_germany` unberührt.
- W-IdNr.: `DE`, neun Ziffern mit Prüfziffer wie die USt-IdNr., optional `-` und fünf Ziffern ab `00001`.
- Steuerliche Identifikationsnummer: elf Ziffern, die erste nicht 0, Prüfziffer nach ISO 7064, MOD 11,10.
- Amtlicher Gemeindeschlüssel: acht Ziffern.
- Zeiträume: `to_date` nicht vor `from_date`; keine Überschneidung bei derselben Person in derselben Funktion, demselben Gesellschafter, derselben Betriebsstätte (Gemeindeschlüssel), derselben Art und demselben Geltungsbereich einer Registrierung (All Taxes überschneidet sich mit jedem Geltungsbereich) und bei den Zeilen der Besteuerung untereinander.
- Gesellschafter: Die Anteile, die an einem Tag gleichzeitig gelten, ergeben zusammen höchstens 100 %.

### Funktionen

Alle Funktionen liegen im Modul `erp_germany.identity`, nehmen den Namen des Unternehmens und einen Stichtag und geben einfache Werte, Listen oder Dictionaries zurück (keine Dokumente). Ein unbekanntes Unternehmen löst `frappe.DoesNotExistError` aus.

| Funktion | Ergebnis |
|---|---|
| `legal_identity(company)` | Dictionary mit `company_name`, `legal_form`, `registered_office`, `place_of_management`, `registered_address`, `share_capital`, `outstanding_contributions`, `currency`, `business_purpose`, `register_type`, `register_number`, `register_court`, `vat_id` |
| `officers(company, on, roles=None)` | Liste der Funktionsträger, die am Stichtag im Amt sind, je ein Dictionary mit den Feldern der Zeile; `roles` schränkt auf diese Funktionen ein |
| `managing_directors(company, on)` | wie `officers` mit den Funktionen Managing Director, Executive Board Chair und Executive Board Member (Vorsitz zuerst) |
| `shareholders(company, on)` | Liste der Gesellschafter am Stichtag |
| `establishments(company, on)` | Liste der Betriebsstätten am Stichtag |
| `tax_registration(company, kind, on, scope=None)` | die Registrierung dieser Art am Stichtag als Dictionary oder `None`. Für `kind="VAT ID"` die USt-IdNr. aus `tax_id` (`{"kind": "VAT ID", "number": …}`). Für eine Steuernummer mit `scope` die Zeile genau dieses Geltungsbereichs, sonst die mit All Taxes |
| `tax_regime(company, on)` | die Zeile der Besteuerung am Stichtag als Dictionary (`small_business`, `vat_taxation`, `permanent_extension`, `from_date`, `to_date`) oder `None` |
| `is_small_business(company, on)` | `True`, wenn am Stichtag eine Zeile mit Kleinunternehmer gilt |
| `legal_block(company, on, lang=None)` | die Pflichtangaben für Geschäftsbriefe (§ 35a GmbHG, § 80 AktG, § 37a und § 125a HGB) und Rechnungen (§ 14 Abs. 4 Nr. 2 UStG), siehe unten |

`legal_block` gibt ein Dictionary zurück:

| Schlüssel | Inhalt |
|---|---|
| `company_name` | Name des Unternehmens |
| `legal_form`, `registered_office` | wie oben |
| `register` | Registerart und -nummer, etwa `HRB 12345` |
| `register_court` | Registergericht, etwa `Amtsgericht Musterstadt` |
| `managing_directors` | Liste der Namen der Geschäftsführung am Stichtag |
| `executive_board` | Liste der Namen des Vorstands, die oder der Vorsitzende mit dem Zusatz „(Vorsitz)“ |
| `supervisory_board_chair` | Name der oder des Vorsitzenden des Aufsichtsrats |
| `share_capital` | formatierter Betrag des Kapitals mit Währung, wenn erfasst |
| `vat_id`, `tax_number` | USt-IdNr. und Steuernummer (die für die Umsatzsteuer, sonst die für alle Steuern) |
| `lines` | dieselben Angaben als fertige Zeilen in der Sprache `lang` (ohne Angabe die des Benutzers), etwa `Sitz: Musterstadt`, `Registergericht: Amtsgericht Musterstadt, HRB 12345`, `Geschäftsführer: Erika Mustermann, Max Mustermann` |

`legal_block` steht auch Druckformaten als Jinja-Methode zur Verfügung.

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
| | `street`, `house_number`, `house_number_suffix`, `address_supplement`, `postal_code`, `city`, `country` | `Company.registered_address` (Address von ERPNext); die Hausnummer trennt Steuerbote beim Erstellen der Meldung aus `address_line1` |
| | `directors` (Annual Filing Director: `director_name`, `role`, `from_date`, `to_date`, `is_shareholder`, `signs`) | `officers`: `officer_name`, `role` (Managing Director), `from_date`, `to_date`, `is_shareholder`, `signs_annual_accounts` |
| | `shareholders` (Annual Filing Shareholder) | `shareholders` mit denselben Angaben; `street` und `postal_code_and_town` werden zu `street`, `postal_code`, `town`; `idnr` zu `tax_id_number`, `wid_nr` zu `economic_id`, `foreign_id` zu `foreign_tax_id` |
| | `establishments` (Annual Filing Establishment: `municipality`, `postal_code`, `ags`, `hebenummer`, `from_date`, `to_date`) | `establishments`: `municipality`, `postal_code`, `municipality_key`, `trade_tax_number`, `from_date`, `to_date` |
| | `years.kleinunternehmer` (je Jahr) | `tax_regimes.small_business` mit Zeitraum 1.1. bis 31.12. des Jahres |
| Steuerbote, VAT Return Settings | `state`, `tax_number`, `elster_tax_number`, `tax_office` | Zeile in `tax_registrations`: Tax Number, Geltungsbereich VAT, `state`, `number`, `tax_office`; `elster_number` wird berechnet |
| | `wid_nr` | Zeile in `tax_registrations`: Economic ID |
| | `ust_idnr` | `Company.tax_id` |
| | `taxation_type` | `tax_regimes.vat_taxation` |
| | `prepayments.dauerfristverlaengerung` (je Jahr) | `tax_regimes.permanent_extension` mit Zeitraum 1.1. bis 31.12. des Jahres |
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

## Nummernkreise

*Noch nicht gemergt.*

### Präfix des Unternehmens

| Feld | Typ | Inhalt |
|---|---|---|
| `Company.document_prefix` | Data | Präfix der Belegnummern dieses Unternehmens, etwa `MG-`; leer: das Kürzel des Unternehmens mit `-` |

Die Variable `DOCPREFIX` steht in jeder Nummernserie und jeder Regel der Dokumentenbenennung (Document Naming Rule) für dieses Präfix, gelesen aus dem Feld `company` des Belegs: `.DOCPREFIX.RE-.YYYY.-.#####` ergibt `MG-RE-2027-00001`. Frappe zählt je entstehendem Präfix, also je Unternehmen, Belegart und Jahr. Ein Beleg ohne Unternehmen bekommt ein leeres Präfix. Die Variable ist über den Hook `naming_series_variables` registriert, wie ERPNext es für `ABBR` und `FY` tut; ein Custom Field je DocType ist dafür nicht nötig.

### Einstellungen Nummernkreise

Der Single-DocType „Document Numbering Settings“ hält je Belegart eine Zeile „Numbered Document Type“ (`document_type`, `enabled`, `series`, `digits`, `naming_rule`). Für jede eingeschaltete Zeile legt `erp_germany` eine Document Naming Rule von Frappe mit dem Präfix `.DOCPREFIX.` + `series` an; ausgeschaltet wird die Regel deaktiviert, und die Belegart nummeriert wieder nach ihrer Nummernserie von ERPNext. Regeln, deren Präfix mit `.DOCPREFIX.` beginnt, gehören diesen Einstellungen.

Eine App der Familie, deren buchbare Belege ein Feld `company` haben, muss nichts tun: Die Aktion „Alle Belegarten hinzufügen“ findet jeden buchbaren DocType mit einem Link `company` auf `Company`. Eine Serie darf Felder des Belegs verwenden, etwa `.year.` für das Jahr des Zeitraums einer Meldung.

### Nummern für Kunden und Lieferanten

| Feld der Einstellungen | Inhalt |
|---|---|
| `number_customers`, `customer_from`, `customer_to` | Kunden bekommen als ID die nächste freie Nummer in diesem Bereich, etwa 10000 bis 69999 (Debitoren in DATEV) |
| `number_suppliers`, `supplier_from`, `supplier_to` | dasselbe für Lieferanten, etwa 70000 bis 99999 (Kreditoren) |

Die ID eines Kunden oder Lieferanten ist dann seine Nummer; Verknüpfungen zeigen seinen Namen (`show_title_field_in_link`). Der Zähler liegt in der Tabelle der Nummernserien unter dem Schlüssel `erp_germany.Customer` bzw. `erp_germany.Supplier`. Die Aktion „Zähler ausrichten“ setzt ihn hinter die höchste Nummer im Bereich, die schon vergeben ist, etwa nach einem Import. Die Funktion `erp_germany.numbering.align_party_counters()` tut dasselbe für eine App oder ein Skript und gibt je Art die neue Stellung des Zählers zurück.

## Grundeinstellungen

*Noch nicht gemergt.*

Der Single-DocType „German Baseline“ zeigt die Grundeinstellungen als Liste, jede einzeln abschaltbar, mit einer Vorschau dessen, was sich ändern würde, und einer Aktion „Anwenden“. Nichts davon geschieht beim Installieren oder bei `bench migrate`.

| Schlüssel | Inhalt |
|---|---|
| `rounding` | kaufmännisches Runden in den Systemeinstellungen |
| `immutable_ledger` | unveränderliches Hauptbuch; Löschen eines Belegs löscht keine Buchungen |
| `fiscal_years` | Geschäftsjahre als Kalenderjahre für das laufende und das nächste Jahr |
| `unit_codes` | Codes der UN/ECE-Empfehlung 20 an den gängigen Maßeinheiten, für E-Rechnungen; setzt die importierte Codeliste voraus |
| `payment_terms` | Zahlungsbedingungen „Sofort ohne Abzug“, „7 Tage netto“, „14 Tage netto“, „30 Tage netto“ |
| `protect_attachments` | Anhänge gebuchter Belege lassen sich nicht löschen (`protect_attached_files`) |
| `delete_rights` | nur die Rolle „Voucher Draft Deleter“ darf gebuchte Belegarten löschen; das erreicht nur Entwürfe |

### Hook für buchbare Belege anderer Apps

Eine App, deren Belege Buchungen oder Meldungen festhalten, nennt sie im Hook `erp_germany_booked_documents`, damit die Punkte `protect_attachments` und `delete_rights` sie einschließen:

```python
erp_germany_booked_documents = ["VAT Return", "Annual Accounts"]
```

Die Funktion `erp_germany.baseline.preview()` gibt je Punkt den Schlüssel, ob er eingeschaltet ist, ob er auf der Site möglich ist und die Liste der Änderungen zurück; `erp_germany.baseline.apply()` wendet die eingeschalteten Punkte an. Beide verlangen die Rolle System Manager.
