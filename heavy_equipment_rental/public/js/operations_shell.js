/* Shared navigation for the HER overview and its native Desk destinations. */
frappe.provide("her.operations");
(() => {
    const base = "/app/crane-overview";
    const settings = "Heavy Equipment Rental Settings";
    const entries = [
        ["Overview", "house", null, base],
        ["Fleet", "fleet", "Crane"],
        ["Assignments", "clipboard-list", "Rental Contract"],
        ["Timesheets", "clock", "Crane Timesheet"],
        ["Service", "wrench", "Crane Maintenance"],
        ["Invoices", "file-text", "Sales Invoice"],
        ["Expenses", "coins", "Grouped Expense"],
        ["Partner settlements", "handshake", "Crane Profit Settlement"],
        ["Reports", "chart-no-axes-column-increasing", null, base + "/reports"],
        ["Settings", "settings", settings],
    ];
    const icon = name => `<svg class="her-icon" aria-hidden="true" focusable="false"><use href="/assets/heavy_equipment_rental/icons/operations.svg#${name}"></use></svg>`;
    const esc = value => frappe.utils.escape_html(String(value ?? ""));
    const label = key => esc(__(key));
    Object.assign(her.operations, {icon, esc, label});
    let rail, scrim, toggle, crumb, searchPlaceholder;
    const small = matchMedia("(max-width: 1199px)");

    function drawer(open, focus = false) {
        document.body.classList.toggle("her-drawer-open", open);
        toggle.setAttribute("aria-expanded", String(open));
        rail.inert = small.matches && !open;
        if (open) rail.querySelector("a").focus();
        else if (focus) toggle.focus();
    }

    function setup() {
        const toolbar = document.querySelector("header.navbar .container");
        if (!toolbar) return;
        const fullName = frappe.boot.user.full_name || frappe.session.user;
        const initials = fullName.trim().split(/\s+/).slice(0, 2).map(n => n[0]).join("").toUpperCase();
        const nav = ([name, glyph, dt, url]) => dt && !frappe.model.can_read(dt) ? "" :
            `<a href="${url || "/app/" + frappe.router.slug(dt)}" data-her-nav="${name}">${icon(glyph)}<span>${label(name)}</span></a>`;
        rail = document.createElement("aside");
        rail.id = "her-rail";
        rail.className = "her-rail";
        rail.setAttribute("aria-label", __("Crane management"));
        rail.innerHTML = `<a class="her-brand" href="${base}">${icon("hook")}<span><strong>HER</strong><small>${label("Crane management")}</small></span></a>
            <nav aria-label="${label("Workspace")}"><p>${label("Workspace")}</p>${entries.slice(0,5).map(nav).join("")}
            <hr><p>${label("Finance")}</p>${entries.slice(5,9).map(nav).join("")}</nav>
            <div class="her-rail-foot">${nav(entries[9])}<hr><button type="button" class="her-user"><span class="her-initials">${esc(initials)}</span><span>${esc(fullName)}</span>${icon("chevron-down")}</button></div>`;
        document.body.append(rail);
        scrim = document.createElement("button");
        scrim.className = "her-scrim";
        scrim.setAttribute("aria-label", __("Close navigation"));
        document.body.append(scrim);
        toggle = document.createElement("button");
        toggle.className = "her-menu";
        toggle.setAttribute("aria-label", __("Open navigation"));
        toggle.setAttribute("aria-controls", rail.id);
        toggle.innerHTML = icon("menu");
        crumb = document.createElement("nav");
        crumb.className = "her-crumb";
        crumb.setAttribute("aria-label", __("Breadcrumbs"));
        toolbar.prepend(toggle, crumb);
        searchPlaceholder = document.querySelector("#navbar-search")?.placeholder;
        toggle.onclick = () => drawer(true);
        scrim.onclick = () => drawer(false, true);
        rail.addEventListener("click", e => {
            if (e.target.closest("a")) drawer(false);
            if (e.target.closest(".her-user")) {
                e.stopPropagation();
                drawer(false);
                document.querySelector(".dropdown-navbar-user > button")?.click();
            }
        });
        document.addEventListener("keydown", e => {
            if (!document.body.classList.contains("her-drawer-open")) return;
            if (e.key === "Escape") {
                e.preventDefault();
                e.stopImmediatePropagation();
                drawer(false, true);
                return;
            }
            if (e.key === "Tab") {
                const items = [...rail.querySelectorAll("a,button")];
                if (e.shiftKey && document.activeElement === items[0]) {
                    e.preventDefault(); items.at(-1).focus();
                } else if (!e.shiftKey && document.activeElement === items.at(-1)) {
                    e.preventDefault(); items[0].focus();
                }
            }
        }, true);
        small.addEventListener("change", () => drawer(false));
    }

    function sync() {
        if (!frappe.boot?.allowed_workspaces?.some(w => w.name === "Crane Operations")) return;
        if (!rail) setup();
        if (!rail) return;
        const [kind, dt, name] = frappe.get_route() || [];
        const overview = kind === "crane-overview";
        const record = ["List", "Form", "Tree"].includes(kind);
        const section = record && entries.find(e => e[2] === dt);
        const report = kind === "query-report";
        const directory = kind === "Workspaces";
        const distribution = kind === "crane-distribution-dashboard";
        const active = overview || record || report || directory || distribution;
        document.body.classList.toggle("her-shell", active);
        document.body.classList.toggle("her-record-page", record || report || distribution);
        if (record) {
            const sidebarButton = frappe.container?.page?.querySelector(".sidebar-toggle-btn");
            sidebarButton?.setAttribute("aria-label", __("Toggle Sidebar"));
        }
        const selected = overview ? (dt === "reports" ? "Reports" : "Overview") : section?.[0] || (report || distribution ? "Reports" : "");
        rail.querySelectorAll("[data-her-nav]").forEach(a => {
            if (active && a.dataset.herNav === selected) a.setAttribute("aria-current", "page");
            else a.removeAttribute("aria-current");
        });
        const trail = [[__("Workspace"), "/app/crane-operations"]];
        if (overview) trail.push([__(selected)]);
        if (directory && dt) trail.push([__(dt)]);
        if (report || distribution) trail.push([__("Reports"), base + "/reports"], [__(distribution ? "Crane Distribution Dashboard" : dt)]);
        if (record) {
            const hasParent = kind === "Form" && name && name !== dt;
            trail.push([__(section?.[0] || dt), hasParent ? "/app/" + frappe.router.slug(dt) : null]);
            if (hasParent) trail.push([name.startsWith("new-") ? __("New") : name]);
        }
        crumb.innerHTML = trail.map(([title, url]) => url
            ? `<a href="${esc(url)}">${esc(title)}</a>`
            : `<strong aria-current="page" title="${esc(title)}">${esc(title)}</strong>`
        ).join('<span aria-hidden="true">/</span>');
        const search = document.querySelector("#navbar-search");
        if (search && searchPlaceholder) search.placeholder = active ? __("Search anything...") : searchPlaceholder;
        drawer(false);
    }
    $(document).on("page-change", sync);
})();
