"""Exercise the HER Desk page using a signed-in English development-site session."""
import argparse
import re
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright


def check_overview(page, url):
    page.goto(url)
    expect(page.locator(".ho-metric").first).to_be_visible()
    expect(page.locator(".ho-finance input[type=month]")).to_be_visible()
    expect(page.locator("[data-her-nav=Overview]")).to_have_attribute("aria-current", "page")
    page.locator("[data-action=filter]").click()
    expect(page.locator("[data-filter=crane]")).to_be_visible()
    page.locator("[data-her-nav=Reports]").click()
    expect(page.locator(".ho-reports")).to_be_visible()
    page.locator("[data-her-nav=Overview]").click()
    expect(page.locator(".ho-metric").first).to_be_visible()

    # Exercise boundaries independently of the site's number of bookings today.
    endpoint = "**/api/method/heavy_equipment_rental.operations_overview.get_operations"
    live = page.request.get(urljoin(url, endpoint.removeprefix("**"))).json()["message"]
    row = dict(name="test-row", crane="Test crane", customer="Test customer", location="Test site",
               assignment="Test contract", model="", capacity=0, drivers=[], draft=None,
               status="Reserved", missing=True)
    payload = dict(live, bookings=[dict(row, name=str(i), crane=f"Crane {i}") for i in range(7)])
    held = []
    page.route(endpoint, lambda request: held.append(request))
    with page.expect_request(lambda req: req.url.endswith("operations_overview.get_operations")):
        page.reload(wait_until="domcontentloaded")
    expect(page.locator(".ho-assign")).to_contain_text("Loading")
    assert held
    held.pop().fulfill(json={"message": payload})
    expect(page.locator(".ho-assign tbody tr")).to_have_count(5)
    page.get_by_role("button", name="Next page", exact=True).click()
    expect(page.locator(".ho-assign tbody tr")).to_have_count(2)
    expect(page.get_by_role("button", name="Next page", exact=True)).to_be_disabled()
    page.get_by_role("button", name="In progress", exact=True).click()
    expect(page.locator(".ho-assign")).to_contain_text("No assignments match")
    page.unroute(endpoint)
    page.route(endpoint, lambda request: request.abort("failed"), times=1)
    page.reload(wait_until="domcontentloaded")
    expect(page.locator(".ho-assign")).to_contain_text("Could not load")
    page.locator(".ho-assign [data-action=retry-operations]").click()
    expect(page.locator(".ho-assign h2")).to_contain_text("assignments")
    page.route(endpoint, lambda request: request.fulfill(json={"message": dict(live, bookings=[])}), times=1)
    page.reload(wait_until="domcontentloaded")
    expect(page.locator(".ho-assign")).to_contain_text("No cranes are booked for today.")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".her-menu").click()
    expect(page.locator(".her-brand")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator(".her-menu")).to_be_focused()
    expect(page.locator(".her-rail")).to_be_hidden()


def check_native_desk(page, url):
    """Requires an English rental user with invoice create/read and profitability report access."""
    page.set_viewport_size({"width": 1586, "height": 992})
    page.goto(url)
    expect(page.locator(".ho-primary").first).to_be_visible()
    primary = page.locator(".ho-primary").first.evaluate("el => getComputedStyle(el).backgroundColor")
    navbar = page.locator("header.navbar")
    canvas = navbar.evaluate("el => getComputedStyle(el).backgroundColor")
    current = page.locator(".page-container:visible")
    page.locator("[data-her-nav=Invoices]").click()
    rows = current.locator(".list-row-container")
    first_link = rows.locator(".list-subject a").first
    expect(first_link).to_be_visible()
    expect(navbar).to_have_css("background-color", canvas)
    expect(current.locator(".primary-action")).to_have_css("background-color", primary)
    expect(page.locator(".her-crumb strong")).to_have_text("Invoices")

    # Navigate, filter and select using the native controls, including the context panel.
    panel = current.locator(".layout-side-section")
    toggle = current.locator(".sidebar-toggle-btn")
    if panel.is_visible():
        toggle.click()
        expect(panel).to_be_hidden()
        toggle.click()
        expect(panel).to_be_visible()
        assert panel.bounding_box()["x"] > current.locator(".frappe-list").bounding_box()["x"]
    name = first_link.get_attribute("data-name")
    id_field = current.locator('.standard-filter-section input[data-fieldname="name"]')
    id_field.fill(name)
    id_field.press("Tab")
    expect(rows).to_have_count(1)
    expect(first_link).to_have_attribute("data-name", name)
    rows.locator(".list-row-checkbox").check()
    expect(current.locator(".checkbox-actions")).to_be_visible()
    rows.locator(".list-row-checkbox").uncheck()
    id_field.fill("")
    id_field.press("Tab")
    current.locator(".sort-selector-button").click()
    expect(current.locator(".sort-selector .dropdown-menu")).to_be_visible()
    current.locator(".sort-selector-button").click()
    current.locator(f'.list-subject a[data-name="{name}"]').click()
    expect(page.locator(".her-crumb strong")).to_have_text(name)
    expect(current.locator(".form-tabs-list")).to_be_visible()
    tabs = current.locator(".form-tabs-list .nav-link:visible")
    if tabs.count() > 1:
        tabs.nth(1).click()
        expect(tabs.nth(1)).to_have_class(re.compile(r"\bactive\b"))
    page.locator(".her-crumb").get_by_role("link", name="Invoices").click()
    expect(first_link).to_be_visible()
    current.locator(".primary-action").click()
    page.wait_for_function("window.cur_frm?.doctype === 'Sales Invoice' && cur_frm.is_new()")
    expect(page.locator(".her-crumb strong")).to_have_text("New")
    expect(current.locator(".primary-action")).to_have_css("background-color", primary)

    page.locator("[data-her-nav=Reports]").click()
    page.locator(".ho-report-list a").filter(has_text="Crane Rental Profitability").click()
    expect(current.locator(".report-wrapper")).to_be_visible()
    expect(page.locator(".her-crumb strong")).to_have_text("Crane Rental Profitability")
    view = current.locator('select[data-fieldname="view"]')
    original = view.input_value()
    view.select_option("By Month")
    expect(view).to_have_value("By Month")
    summary = current.locator(".report-summary [data-profit-metric=income]")
    expect(summary).to_be_visible()
    summary.click()
    expect(page.locator(".modal:visible .modal-title")).to_contain_text("Income")
    page.keyboard.press("Escape")
    view.select_option(original)

    # A direct Desk entry should mount the same shell, including after a viewport change.
    page.goto(urljoin(url, "/app/sales-invoice/view/list"))
    expect(first_link).to_be_visible()
    for width in (1586, 1280, 1024, 820, 390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        expect(navbar).to_have_css("background-color", canvas)
        assert current.locator(".frappe-list").bounding_box()["width"] >= min(width * .85, 500)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        button = current.locator(".primary-action").bounding_box()
        assert button["y"] + button["height"] <= current.locator(".page-form").bounding_box()["y"]
    page.locator(".her-menu").click()
    expect(page.locator("[data-her-nav=Invoices]")).to_be_visible()
    page.keyboard.press("Escape")
    toggle.click()
    expect(current.locator(".list-sidebar.opened")).to_be_in_viewport()
    current.locator(".close-sidebar").click(position={"x": 300, "y": 110})
    expect(current.locator(".list-sidebar.opened")).to_have_count(0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Desk overview URL")
    parser.add_argument("--storage-state", required=True, help="Playwright state for an authorized Desk user")
    parser.add_argument("--site", help="Optional Frappe site header for localhost")
    parser.add_argument("--chromium", help="Optional browser executable")
    parser.add_argument("--native-desk", action="store_true", help="Also check invoice list, form, report and mobile panel on a populated development site")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(storage_state=args.storage_state,
            extra_http_headers={"X-Frappe-Site-Name": args.site} if args.site else {})
        try:
            check_overview(context.new_page(), args.url)
            if args.native_desk:
                check_native_desk(context.new_page(), args.url)
        finally:
            browser.close()
