import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class Crane(Document):
	def validate(self):
		if self.capacity_tons is not None and flt(self.capacity_tons) < 0:
			frappe.throw(_("Capacity (Tons) cannot be negative."))
