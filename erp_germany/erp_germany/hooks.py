app_name = "erp_germany"
app_title = "ERP-Germany"
app_publisher = "encircle360 GmbH"
app_description = (
	"Shows inside ERPNext that the site runs ERP-Germany, the distribution of ERPNext for German companies"
)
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

after_uninstall = ["erp_germany.install.after_uninstall"]
