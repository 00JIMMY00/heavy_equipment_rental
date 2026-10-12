from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from jimmy_cranes.jimmy_cranes.validation import validate_crane_assignment


class TestCraneAssignmentValidation(FrappeTestCase):
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all", return_value=[])
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value", return_value=frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None))
	def test_one_batch_can_contain_100_cranes(self, _project_dates, _assignments):
		doc = frappe._dict(
			project="PROJECT-1",
			status="Confirmed",
			name="ASSIGNMENT-1",
			assigned_cranes=[
				frappe._dict(crane=f"CRANE-{idx:03}", start_date="2026-10-01", end_date="2026-10-31", rental_rate=5000, status="Reserved")
				for idx in range(100)
			],
		)
		validate_crane_assignment(doc)

	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all", return_value=[frappe._dict(parent="OTHER")])
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value")
	def test_overlapping_active_assignment_is_rejected(self, _other, _matches):
		_other.side_effect = [
			frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None),
			frappe._dict(project="PROJECT-2", status="Confirmed"),
		]
		doc = frappe._dict(project="PROJECT-1", status="In Progress", name="CURRENT", assigned_cranes=[
			frappe._dict(crane="CRANE-1", start_date="2026-10-01", end_date="2026-10-31", rental_rate=0, status="Working")
		])
		with self.assertRaises(frappe.ValidationError):
			validate_crane_assignment(doc)
