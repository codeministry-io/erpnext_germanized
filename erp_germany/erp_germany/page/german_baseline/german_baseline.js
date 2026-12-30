// The desk opens the settings German Baseline under this route for a user who may read them; anyone else reaches
// this page instead, which says who may open the settings.
frappe.pages["german-baseline"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("German Baseline"), single_column: true });
	$(page.body).html(
		`<p class="text-muted">${frappe.utils.escape_html(
			__("The page German Baseline is open to the roles System Manager and Accounts Manager; only System Manager may apply it."),
		)}</p>`,
	);
};
