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
	"Company": {"validate": "erp_germany.identity.validate_company"},
	# eu_einvoice calls it with the drafthorse document of the e-invoice before writing the XML.
	"Sales Invoice": {"after_einvoice_generation": "erp_germany.einvoice.write_seller"},
}

jinja = {"methods": ["erp_germany.identity.erp_germany_legal_block"]}
