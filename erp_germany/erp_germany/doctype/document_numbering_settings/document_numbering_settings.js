// Add All Document Types fills the table with every submittable document type that has a company, with the series of
// its own naming, for the user to review before saving (erp_germany.numbering.proposed_document_types). Align Party
// Counters puts the counters of the enabled ranges behind the highest number in use, such as after an import.
frappe.ui.form.on("Document Numbering Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Add All Document Types"), () => {
			frappe
				.call({ method: "erp_germany.numbering.proposed_document_types", type: "GET" })
				.then(({ message }) => {
					const listed = new Set((frm.doc.documents || []).map((row) => row.document_type));
					const added = (message || []).filter((row) => !listed.has(row.document_type));
					for (const row of added) {
						frm.add_child("documents", { ...row, enabled: 0 });
					}
					frm.refresh_field("documents");
					frappe.show_alert({
						message: __("{0} document types added, each disabled until you enable it.", [added.length]),
						indicator: "green",
					});
				});
		});
		if (frm.doc.number_customers || frm.doc.number_suppliers) {
			frm.add_custom_button(__("Align Party Counters"), () => {
				if (frm.is_dirty()) {
					frappe.msgprint(__("Save the settings first."));
					return;
				}
				frappe
					.call({ method: "erp_germany.numbering.align_party_counters", freeze: true })
					.then(({ message }) => {
						const lines = Object.entries(message || {}).map(
							([doctype, counter]) =>
								`<p>${frappe.utils.escape_html(__(doctype))}: ${__("next number {0}", [counter + 1])}</p>`,
						);
						frappe.msgprint({ title: __("Party Counters"), message: lines.join(""), indicator: "green" });
					});
			});
		}
	},
});
