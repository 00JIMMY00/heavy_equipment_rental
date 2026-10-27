"""HER-owned visual branding using supported Frappe singleton settings."""

import frappe

LOGO = "/assets/heavy_equipment_rental/branding/logo.png"
LOADER = "/assets/heavy_equipment_rental/branding/crane-loader.gif"
FAVICON = "/assets/heavy_equipment_rental/branding/favicon.ico"


def apply_branding():
    """Replace framework/shared defaults on HER sites; retain custom uploads."""
    changed = False
    for doctype, fields in {
        "Navbar Settings": {"app_logo": LOGO},
        "Website Settings": {"app_logo": LOGO, "favicon": FAVICON, "splash_image": LOADER},
    }.items():
        for fieldname, value in fields.items():
            current = frappe.db.get_single_value(doctype, fieldname)
            if current == value:
                continue
            if current and not (fieldname == "splash_image" and current == LOGO) and not current.startswith(
                ("/assets/frappe/", "/assets/erpnext/", "/assets/arab_erp_theme/")
            ):
                continue
            frappe.db.set_single_value(doctype, fieldname, value)
            changed = True
    if changed:
        frappe.clear_cache()
