// Preview shows per item what applying would change, without writing anything, and the day the fiscal years are
// counted from (erp_germany.baseline.preview); Apply is offered only after a preview, asks once more and applies the
// items switched on with that same day (erp_germany.baseline.apply). Both work on the saved switches.
frappe.ui.form.on("German Baseline", {
	// The rows of the items keep the English title the app writes; the table shows it in the user's language.
	setup() {
		const title = frappe.meta.docfield_map["German Baseline Item"]?.title;
		if (title) {
			title.formatter = (value) => frappe.utils.escape_html(__(value || ""));
		}
	},
	refresh(frm) {
		const saved = () => {
			if (frm.is_dirty()) {
				frappe.msgprint(__("Save the settings first."));
				return false;
			}
			return true;
		};
		const render = (result, empty) =>
			`<p>${frappe.utils.escape_html(__("Fiscal years counted from {0}", [frappe.datetime.str_to_user(result.as_of)]))}</p>` +
			(result.items || [])
				.map((report) => {
					const changes = report.changes.length
						? `<ul>${report.changes.map((text) => `<li>${frappe.utils.escape_html(text)}</li>`).join("")}</ul>`
						: `<p class="text-muted">${frappe.utils.escape_html(empty)}</p>`;
					const state = !report.enabled
						? __("switched off")
						: !report.available
							? frappe.utils.escape_html(report.reason)
							: "";
					return `<h5>${frappe.utils.escape_html(report.title)}</h5><p class="text-muted">${state}</p>${changes}`;
				})
				.join("");
		frm.add_custom_button(__("Preview"), () => {
			if (!saved()) {
				return;
			}
			frappe.call({ method: "erp_germany.baseline.preview", type: "GET" }).then(({ message }) => {
				frm.baseline_as_of = message.as_of;
				frappe.msgprint({
					title: __("What Applying Would Change"),
					message: render(message, __("Nothing to change.")),
					wide: true,
				});
			});
		});
		// Accounts Manager reads the page and its preview; applying is for System Manager.
		if (frappe.user.has_role("System Manager")) {
			frm.add_custom_button(__("Apply"), () => {
				if (!saved()) {
					return;
				}
				if (!frm.baseline_as_of) {
					frappe.msgprint(__("Show the preview first; applying takes the day the preview counted the fiscal years from."));
					return;
				}
				frappe.confirm(__("Apply the settings switched on now?"), () =>
					frappe
						.call({ method: "erp_germany.baseline.apply", args: { as_of: frm.baseline_as_of }, freeze: true })
						.then(({ message }) =>
							frappe.msgprint({
								title: __("Applied"),
								message: render(message, __("Nothing changed.")),
								wide: true,
								indicator: "green",
							}),
						),
				);
			});
		}
	},
});
