"""Server-side rules for crane rental assignments and timesheets."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

# A parent assignment is eligible for timesheets once confirmed and remains
# eligible after completion so historical hours can still be recorded.
ELIGIBLE_ASSIGNMENT_STATUSES = {"Confirmed", "In Progress", "Completed"}
ELIGIBLE_ASSIGNED_CRANE_STATUSES = {"Reserved", "Working", "Completed"}
ACTIVE_ASSIGNMENT_STATUSES = {"Confirmed", "In Progress"}


def validate_project_dates(doc: Document, method: str | None = None) -> None:
	start = doc.get("expected_start_date")
	end = doc.get("expected_end_date")
	if start and end and getdate(start) > getdate(end):
		frappe.throw(_("Expected Start Date must be on or before Expected End Date."))
	if doc.get("crane_rental_status") not in (None, "", "Draft") and not doc.get("customer"):
		frappe.throw(_("Customer is required before progressing a crane rental Project."))


def _rental_project(project: str):
	info = frappe.db.get_value(
		"Project", project, ["customer", "expected_start_date", "expected_end_date"], as_dict=True
	)
	if not info or not info.customer:
		frappe.throw(_("Project {0} must have a Customer before it can be used for crane rental.").format(project))
	return info


def _check_project_window(project_info, start, end, label: str) -> None:
	project_start = project_info.expected_start_date
	project_end = project_info.expected_end_date
	if project_start and getdate(start) < getdate(project_start):
		frappe.throw(_("{0} starts before the project's expected start date {1}.").format(label, project_start))
	if project_end and getdate(end) > getdate(project_end):
		frappe.throw(_("{0} ends after the project's expected end date {1}. Extend the Project dates first if the rental job has been extended.").format(label, project_end))


def validate_crane_assignment(doc: Document, method: str | None = None) -> None:
	if not doc.project:
		return
	project_info = _rental_project(doc.project)
	if doc.status not in {"Draft", "Cancelled"} and not doc.assigned_cranes:
		frappe.throw(_("Add at least one crane before confirming or progressing this assignment."))

	for idx, row in enumerate(doc.assigned_cranes or [], 1):
		if not row.crane or not row.start_date or not row.end_date:
			continue  # Required fields are also enforced by Frappe's model validation.
		start, end = getdate(row.start_date), getdate(row.end_date)
		if start > end:
			frappe.throw(_("Assigned Cranes row {0} ({1}): end date {2} is before start date {3}.").format(idx, row.crane, row.end_date, row.start_date))
		if row.rental_rate is not None and flt(row.rental_rate) < 0:
			frappe.throw(_("Assigned Cranes row {0} ({1}): rental rate cannot be negative.").format(idx, row.crane))
		_check_project_window(project_info, start, end, _("Assigned Cranes row {0} ({1})").format(idx, row.crane))

		if doc.status not in ACTIVE_ASSIGNMENT_STATUSES or row.status == "Cancelled":
			continue
		matches = frappe.get_all(
			"Assigned Crane",
			filters={"crane": row.crane, "start_date": ["<=", end], "end_date": [">=", start]},
			fields=["parent", "start_date", "end_date", "status"],
		)
		for match in matches:
			if match.parent == doc.name or match.status == "Cancelled":
				continue
			other = frappe.db.get_value("Crane Assignment", match.parent, ["project", "status"], as_dict=True)
			if not other or other.project == doc.project or other.status not in ACTIVE_ASSIGNMENT_STATUSES:
				continue
			frappe.throw(
				_("Assigned Cranes row {0} ({1}) overlaps {2} on project {3} ({4} to {5}).")
				.format(idx, row.crane, match.parent, other.project, match.start_date, match.end_date)
			)


def validate_crane_timesheet(doc: Document, method: str | None = None) -> None:
	if not doc.project or not doc.period_start or not doc.period_end:
		return
	project_info = _rental_project(doc.project)
	period_start, period_end = getdate(doc.period_start), getdate(doc.period_end)
	if period_start > period_end:
		frappe.throw(_("Period End must be on or after Period Start."))
	if doc.status in {"Reviewed", "Approved"} and not doc.timesheet_entries:
		frappe.throw(_("Add at least one timesheet entry before reviewing or approving this timesheet."))
	_check_project_window(project_info, period_start, period_end, _("Timesheet period"))

	assignments = frappe.get_all(
		"Crane Assignment",
		filters={"project": doc.project, "status": ["in", list(ELIGIBLE_ASSIGNMENT_STATUSES)]},
		pluck="name",
	)
	eligible = []
	if assignments:
		eligible = frappe.get_all(
			"Assigned Crane",
			filters={"parent": ["in", assignments], "status": ["in", list(ELIGIBLE_ASSIGNED_CRANE_STATUSES)]},
			fields=["crane", "start_date", "end_date", "status", "parent"],
		)

	for idx, row in enumerate(doc.timesheet_entries or [], 1):
		if not row.work_date or not row.crane:
			continue
		work_date = getdate(row.work_date)
		if work_date < period_start or work_date > period_end:
			frappe.throw(_("Timesheet Entries row {0} ({1}, {2}): work date must be within {3} to {4}.").format(idx, row.crane, row.work_date, doc.period_start, doc.period_end))
		if flt(row.working_hours) < 0 or flt(row.overtime_hours) < 0:
			frappe.throw(_("Timesheet Entries row {0} ({1}, {2}): hours cannot be negative.").format(idx, row.crane, row.work_date))
		if not any(
			item.crane == row.crane
			and getdate(item.start_date) <= work_date <= getdate(item.end_date)
			for item in eligible
		):
			frappe.throw(_("Timesheet Entries row {0} ({1}, {2}): this crane has no eligible assignment to project {3} covering that date.").format(idx, row.crane, row.work_date, doc.project))
