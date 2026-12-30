app_name = "erp_germany"
app_title = "ERP-Germany"
app_publisher = "encircle360 GmbH"
app_description = "German base of ERP-Germany: the legal and tax identity of a company, and the workspace that shows the distribution"
app_email = "oss@encircle360.com"
app_license = "Apache-2.0"

required_apps = ["frappe/erpnext"]

# The icon of the module on the rail of ERPNext (dock/erp_germany) and in the header of its sidebar: the logo.
app_include_icons = ["/assets/erp_germany/icons/erp-germany-icons.svg"]

# The two blocks of the workspace ERP-Germany are Custom HTML Blocks, which have no module; bench migrate imports
# them anew each time, and removing the app removes them (erp_germany.install.after_uninstall).
fixtures = [
	{"dt": "Custom HTML Block", "filters": [["name", "in", ["Übersicht ERP-Germany", "Über ERP-Germany"]]]}
]

after_install = ["erp_germany.install.after_install"]
after_migrate = ["erp_germany.install.after_migrate"]
after_app_install = ["erp_germany.install.after_app_install"]
after_app_uninstall = ["erp_germany.install.after_app_uninstall"]
after_uninstall = ["erp_germany.install.after_uninstall"]

doc_events = {
	"Company": {
		"validate": ["erp_germany.identity.validate_company", "erp_germany.numbering.validate_company"]
	},
	"Customer": {"autoname": "erp_germany.numbering.number_party"},
	"Supplier": {"autoname": "erp_germany.numbering.number_party"},
	# Frappe reverts the counter of a deleted document by its naming series, not by the Document Naming Rule that named it.
	# A booked voucher may be deleted only by a user who may read it; then a draft gives its number back.
	"*": {
		"on_trash": ["erp_germany.baseline.guard_delete", "erp_germany.numbering.revert_counter"],
		"after_delete": "erp_germany.numbering.keep_counter",
	},
	# eu_einvoice calls it with the drafthorse document of the e-invoice before writing the XML.
	"Sales Invoice": {"after_einvoice_generation": "erp_germany.einvoice.write_seller"},
}

# DOCPREFIX in a naming series or a Document Naming Rule is the document prefix of the document's company.
naming_series_variables = {"DOCPREFIX": "erp_germany.numbering.document_prefix"}

jinja = {"methods": ["erp_germany.identity.erp_germany_legal_block"]}
