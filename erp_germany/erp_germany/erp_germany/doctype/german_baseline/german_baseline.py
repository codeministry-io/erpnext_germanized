"""The German Baseline: which items of the baseline are switched on (erp_germany.baseline)."""

from frappe.model.document import Document

from erp_germany import baseline_items


class GermanBaseline(Document):
	def onload(self):
		if not self.items:
			self.set("items", baseline_items.rows_for([]))

	def validate(self):
		self.set("items", baseline_items.rows_for([row.as_dict() for row in self.items]))
