from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from jimmy_cranes.jimmy_cranes.validation import validate_crane_timesheet


class TestCraneTimesheetValidation(FrappeTestCase):
	def make_doc(self, entries, **kwargs):
		return frappe._dict(
			project="PROJECT-1", period_start="2026-10-01", period_end="2026-10-07",
			status="Draft", timesheet_entries=entries, **kwargs
		)
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value", return_value=frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None))
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all")
	def test_multiple_operators_on_same_crane_and_day_are_allowed(self, get_all, _project_dates):
		get_all.side_effect = [
			["ASSIGNMENT-1"],
			[frappe._dict(crane="CRANE-1", start_date="2026-10-01", end_date="2026-10-31", status="Working", parent="ASSIGNMENT-1")],
		]
		doc = self.make_doc([
			frappe._dict(work_date="2026-10-05", crane="CRANE-1", crane_operator="Ahmed", working_hours=6, overtime_hours=0),
			frappe._dict(work_date="2026-10-05", crane="CRANE-1", crane_operator="Mohamed", working_hours=4, overtime_hours=0),
		])
		validate_crane_timesheet(doc)
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value", return_value=frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None))
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all")
	def test_unassigned_crane_is_rejected(self, get_all, _project_dates):
		get_all.side_effect = [["ASSIGNMENT-1"], []]
		doc = self.make_doc([frappe._dict(work_date="2026-10-05", crane="CRANE-X", crane_operator="OP-1", working_hours=8, overtime_hours=0)])
		with self.assertRaises(frappe.ValidationError):
			validate_crane_timesheet(doc)

	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value", return_value=frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None))
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all")
	def test_work_date_outside_crane_assignment_is_rejected(self, get_all, _project_dates):
		get_all.side_effect = [
			["ASSIGNMENT-1"],
			[frappe._dict(crane="CRANE-1", start_date="2026-10-05", end_date="2026-10-31", status="Working", parent="ASSIGNMENT-1")],
		]
		doc = self.make_doc([frappe._dict(work_date="2026-10-02", crane="CRANE-1", crane_operator="OP-1", working_hours=8, overtime_hours=0)])
		with self.assertRaises(frappe.ValidationError):
			validate_crane_timesheet(doc)
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.db.get_value", return_value=frappe._dict(customer="CUSTOMER-1", expected_start_date=None, expected_end_date=None))
	@patch("jimmy_cranes.jimmy_cranes.validation.frappe.get_all")
	def test_out_of_range_date_and_negative_hours_are_rejected(self, get_all, _project_dates):
		get_all.side_effect = [["ASSIGNMENT-1"], [frappe._dict(crane="CRANE-1", start_date="2026-10-01", end_date="2026-10-31", status="Working", parent="ASSIGNMENT-1")]]
		outside = self.make_doc([frappe._dict(work_date="2026-10-08", crane="CRANE-1", crane_operator="OP-1", working_hours=8, overtime_hours=0)])
		with self.assertRaises(frappe.ValidationError):
			validate_crane_timesheet(outside)
		get_all.side_effect = [["ASSIGNMENT-1"], [frappe._dict(crane="CRANE-1", start_date="2026-10-01", end_date="2026-10-31", status="Working", parent="ASSIGNMENT-1")]]
		negative = self.make_doc([frappe._dict(work_date="2026-10-05", crane="CRANE-1", crane_operator="OP-1", working_hours=-1, overtime_hours=0)])
		with self.assertRaises(frappe.ValidationError):
			validate_crane_timesheet(negative)
