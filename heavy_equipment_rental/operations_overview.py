"""Read models for the Crane Operations Desk page. All amounts use the selected company currency."""
from collections import defaultdict

import frappe
from frappe import _
from frappe.boot import get_allowed_reports
from frappe.utils import get_first_day, get_last_day, getdate, today

from heavy_equipment_rental.heavy_equipment_rental.report.crane_rental_profitability import crane_rental_profitability
from heavy_equipment_rental.heavy_equipment_rental.report.simple_receivable_summary import simple_receivable_summary
from heavy_equipment_rental.rental_queries import visible_allocations
from heavy_equipment_rental.rental_validation import entry_days
from heavy_equipment_rental.workspace import operations_workspace


def can_read(*doctypes):
    return all(frappe.has_permission(doctype, "read") for doctype in doctypes)


def booking_activity(bookings, day):
    """Only load shifts from visible sheets overlapping one of this day's booking windows."""
    if not bookings:
        return
    by_pair = defaultdict(list)
    for row in bookings:
        by_pair[row.assignment, row.crane].append(row)
    first = min(row.start_date for row in bookings)
    sheets = frappe.get_list("Crane Timesheet", filters={
        "docstatus": ["<", 2], "assignment": ["in", list({r.assignment for r in bookings})],
        "crane": ["in", list({r.crane for r in bookings})], "period_start": ["<=", day],
        "period_end": [">=", first],
    }, fields=["name", "assignment", "crane", "docstatus", "period_start", "period_end"],
        order_by="modified desc", limit_page_length=0)
    by_name = {s.name: s for s in sheets}
    for sheet in sheets:
        if sheet.docstatus == 0 and sheet.period_end >= day:
            for row in by_pair[sheet.assignment, sheet.crane]:
                row.draft = row.draft or sheet.name
    if not sheets:
        return
    for entry in frappe.get_all("Timesheet Entry", filters={
        "parenttype": "Crane Timesheet", "parentfield": "timesheet_entries", "parent": ["in", list(by_name)],
        "work_date": ["between", [first, day]],
    }, fields=["parent", "work_date", "start_time", "end_time", "ends_next_day", "worked_hours",
               "overtime_hours", "employee", "driver_name", "idx"], order_by="work_date, idx"):
        sheet = by_name[entry.parent]
        for row in by_pair[sheet.assignment, sheet.crane]:
            if entry.work_date < row.start_date:
                continue
            if entry.worked_hours or entry.overtime_hours:
                row.status = "In progress"
            if day in entry_days(entry):
                row.missing = False
                driver = entry.driver_name or entry.employee
                if driver and driver not in row.drivers:
                    row.drivers.append(driver)


@frappe.whitelist()
def get_operations():
    workspace = operations_workspace()
    day = getdate(today())
    fleet = frappe.get_list("Crane", fields=["name", "crane_name", "model", "capacity_tons", "operational_condition"],
                            order_by="name", limit_page_length=0) if can_read("Crane") else None
    cranes = {row.name: row for row in fleet or []}
    can_book = fleet is not None and can_read("Rental Contract")
    can_log = can_read("Crane Timesheet")
    bookings = visible_allocations(on_date=day) if can_book else []
    for row in bookings:
        crane = cranes[row.crane]
        row.update(dict(model=crane.model or crane.crane_name, capacity=crane.capacity_tons,
                        status="Reserved" if can_log else "Booked", missing=True if can_log else None,
                        drivers=[], draft=None))
    if can_log:
        booking_activity(bookings, day)
    status = {row.crane: row.status for row in bookings}
    # Availability on a readable Crane already includes conflicts on contracts the user
    # cannot open (crane_availability). Only expose occupancy for such a crane.
    if can_book and cranes:
        occupied = frappe.get_all("Assigned Crane", filters={
            "parenttype": "Rental Contract", "parentfield": "assigned_cranes", "cancelled": 0,
            "crane": ["in", list(cranes)], "start_date": ["<=", day], "expected_end_date": [">=", day],
        }, pluck="crane", distinct=True, order_by="crane")
        for crane in occupied:
            status.setdefault(crane, "Booked")
    groups = defaultdict(list)
    for crane in cranes.values():
        if crane.operational_condition == "Maintenance":
            group = "In service"
        elif crane.operational_condition == "Inactive":
            group = "Inactive"
        else:
            group = status.get(crane.name, "Available" if can_book else "Operational")
        groups[group].append(crane.name)
    reports = get_allowed_reports(cache=True)
    report_links = [row.link_to for row in workspace.links if row.link_type == "Report" and
                    row.link_to in reports and frappe.has_permission(reports[row.link_to]["ref_doctype"], "report")]
    service = None
    if can_read("Crane Maintenance"):
        service = frappe.get_list("Crane Maintenance", filters=service_filters(day), pluck="crane",
                                  limit_page_length=0)
    return dict(day=day, fleet=dict(groups) if fleet is not None else None, can_book=can_book, can_log=can_log,
                bookings=bookings, service=len(set(service)) if service is not None else None, reports=report_links)


def service_filters(day):
    return dict(docstatus=0, status="Planned", actual_start_date=["<=", day])


def accessible_report(name, sources):
    report = get_allowed_reports(cache=True).get(name)
    return report and frappe.has_permission(report["ref_doctype"], "report") and can_read(*sources)


@frappe.whitelist()
def get_finance(month=None, company=None):
    operations_workspace()
    day = getdate(today())
    start = get_first_day(getdate(month or day))
    if start > day:
        frappe.throw(_("Choose the current month or an earlier month."))
    end = min(day, get_last_day(start))
    companies = frappe.get_list("Company", fields=["name", "default_currency"], order_by="name",
                                limit_page_length=0) if can_read("Company") else []
    result = frappe._dict(companies=[c.name for c in companies], start=start, end=end, today=day)
    if not companies:
        return result
    default = frappe.defaults.get_user_default("Company")
    selected = company or (default if default in result.companies else companies[0].name)
    if selected not in result.companies:
        frappe.throw(_("Not permitted for this company"), frappe.PermissionError)
    company = next(c for c in companies if c.name == selected)
    result.update(company=company.name, currency=company.default_currency)
    if accessible_report("Crane Rental Profitability", ("Crane", "Rental Contract", "Crane Timesheet",
                          "Sales Invoice", "Purchase Invoice", "Grouped Expense", "Journal Entry")):
        summary = crane_rental_profitability.execute(dict(company=company.name, from_date=start, to_date=end,
                                                         view="By Month"))[4]
        result.revenue = summary[0]["value"]
    if accessible_report("Simple Receivable Summary", ("Customer", "Sales Invoice", "GL Entry")):
        rows = simple_receivable_summary.get_invoice_rows(company, end)
        result.outstanding = sum(r.outstanding for r in rows)
        result.overdue = sum(bool(r.overdue) for r in rows)
        current = rows if end == day else simple_receivable_summary.get_invoice_rows(company, day)
        result.overdue_today = sum(bool(r.overdue) for r in current)
    if can_read("Crane Profit Settlement"):
        drafts = frappe.get_list("Crane Profit Settlement", filters={"company": company.name, "docstatus": 0},
                                 fields=["posting_date", "external_distribution"], limit_page_length=0)
        period = [d for d in drafts if d.posting_date and start <= d.posting_date <= end]
        result.review = len(drafts)
        result.period_review = len(period)
        result.distribution = sum(d.external_distribution or 0 for d in period)
    return result
