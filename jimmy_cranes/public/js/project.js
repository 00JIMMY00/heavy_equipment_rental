frappe.ui.form.on("Project", {
	refresh(frm) {
		if (frm.is_new()) return;

		if (frappe.model.can_create("Crane Assignment")) {
			frm.add_custom_button(
				__("Crane Assignment"),
				() => frappe.new_doc("Crane Assignment", { project: frm.doc.name }),
				__("Create")
			);
		}

		if (frappe.model.can_read("Crane Assignment")) {
			frm.add_custom_button(
				__("Crane Assignments"),
				() => frappe.set_route("List", "Crane Assignment", { project: frm.doc.name }),
				__("View")
			);
		}

		if (frappe.model.can_create("Crane Timesheet")) {
			frm.add_custom_button(
				__("Crane Timesheet"),
				() => frappe.new_doc("Crane Timesheet", { project: frm.doc.name }),
				__("Create")
			);
		}

		if (frappe.model.can_read("Crane Timesheet")) {
			frm.add_custom_button(
				__("Crane Timesheets"),
				() => frappe.set_route("List", "Crane Timesheet", { project: frm.doc.name }),
				__("View")
			);
		}
	},
});
