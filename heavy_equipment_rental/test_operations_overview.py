from datetime import timedelta

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate, today

from heavy_equipment_rental.operations_overview import get_finance, get_operations


class TestOperationsOverview(FrappeTestCase):
    def make_booking(self):
        key = frappe.generate_hash(length=8)
        crane = frappe.get_doc(dict(doctype="Crane", crane_id=key, crane_name=key)).insert()
        day = getdate(today())
        site = frappe.get_doc(dict(doctype="Location", location_name=key)).insert()
        return frappe.get_doc(dict(doctype="Rental Contract", location=site.name,
            customer=frappe.db.get_value("Customer", {}, "name"), assigned_cranes=[
                dict(crane=crane.name, start_date=day - timedelta(days=1), expected_end_date=day,
                     rental_rate_unit="Hour", rental_rate=100)])).insert()

    def test_bookings_work_overnight_downtime_and_cancellation(self):
        contract = self.make_booking()
        crane = contract.assigned_cranes[0].crane
        day = getdate(today())

        def booking():
            return next(row for row in get_operations()["bookings"] if row.assignment == contract.name)

        self.assertEqual((booking().status, booking().missing), ("Reserved", True))
        yesterday = day - timedelta(days=1)
        sheet = frappe.get_doc(dict(doctype="Crane Timesheet", assignment=contract.name, crane=crane,
            period_start=yesterday, period_end=day, driver=frappe.db.get_value("Employee", {}, "name"),
            timesheet_entries=[dict(work_date=yesterday, start_time="22:00", end_time="00:00",
                                    ends_next_day=1, worked_hours=2)])).insert()
        row = booking()
        self.assertEqual((row.status, row.missing, row.draft), ("In progress", True, sheet.name))
        sheet.timesheet_entries[0].end_time = "01:00"
        sheet.save()
        row = booking()
        self.assertFalse(row.missing)
        self.assertTrue(row.drivers)
        sheet.submit()
        self.assertIsNone(booking().draft)
        sheet.cancel()
        self.assertEqual((booking().status, booking().missing), ("Reserved", True))
        frappe.get_doc(dict(doctype="Crane Timesheet", assignment=contract.name, crane=crane,
            period_start=day, period_end=day, timesheet_entries=[dict(work_date=day, worked_hours=0)])).insert()
        self.assertEqual((booking().missing, booking().drivers), (False, []))

    def test_restricted_fleet_and_finance(self):
        contract = self.make_booking()
        self.make_booking()
        crane = contract.assigned_cranes[0].crane
        user = frappe.get_doc(dict(doctype="User", email=frappe.generate_hash(length=8) + "@example.com",
            first_name="Dispatcher", send_welcome_email=0, roles=[dict(role="Projects User")])).insert()
        frappe.get_doc(dict(doctype="User Permission", user=user.name, allow="Crane", for_value=crane)).insert()
        try:
            frappe.set_user(user.name)
            ops = get_operations()
            self.assertEqual(ops["fleet"], {"Reserved": [crane]})
            self.assertEqual([r.assignment for r in ops["bookings"]], [contract.name])
            finance = get_finance()
            self.assertFalse({"revenue", "outstanding", "review", "distribution"} & finance.keys())
            frappe.set_user("Guest")
            for method in (get_operations, get_finance):
                with self.assertRaises(frappe.PermissionError):
                    method()
        finally:
            frappe.set_user("Administrator")

    def test_hidden_contract_still_blocks_availability(self):
        visible = self.make_booking()
        hidden = self.make_booking()
        crane = hidden.assigned_cranes[0].crane
        user = frappe.get_doc(dict(doctype="User", email=frappe.generate_hash(length=8) + "@example.com",
            first_name="Planner", send_welcome_email=0, roles=[dict(role="Projects User")])).insert()
        frappe.get_doc(dict(doctype="User Permission", user=user.name, allow="Rental Contract",
                            for_value=visible.name)).insert()
        try:
            frappe.set_user(user.name)
            ops = get_operations()
            self.assertIn(crane, ops["fleet"]["Booked"])
            self.assertEqual([r.assignment for r in ops["bookings"]], [visible.name])
        finally:
            frappe.set_user("Administrator")

    def test_finance_uses_report_period_and_visible_company(self):
        from heavy_equipment_rental.heavy_equipment_rental.report.simple_receivable_summary.simple_receivable_summary import execute
        result = get_finance(month="2025-02-12")
        self.assertEqual((str(result.start), str(result.end)), ("2025-02-01", "2025-02-28"))
        rows = execute(dict(company=result.company, report_date=result.end, group_by="Invoice"))[1]
        self.assertEqual(result.outstanding, sum(row.outstanding for row in rows))
        with self.assertRaises(frappe.PermissionError):
            get_finance(company="Invalid Dashboard Company")
        with self.assertRaises(frappe.ValidationError):
            get_finance(month="2099-12-01")
