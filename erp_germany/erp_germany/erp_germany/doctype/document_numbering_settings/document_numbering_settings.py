"""The Document Numbering Settings: the document types numbered per company and the number ranges of customers and
suppliers (erp_germany.numbering)."""

from frappe.model.document import Document

from erp_germany import numbering


class DocumentNumberingSettings(Document):
	def validate(self):
		numbering.validate_settings(self)

	def on_update(self):
		numbering.sync_rules(self)
		numbering.sync_party_titles(self)
		numbering.sync_party_counters(self)
