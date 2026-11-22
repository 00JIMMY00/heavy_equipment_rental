(() => {
    const {icon, esc, label} = her.operations;
    const dtContract = "Rental Contract", dtSheet = "Crane Timesheet";
    const method = "heavy_equipment_rental.operations_overview.";
    const pageSize = 5;
    const locale = () => frappe.boot.lang === "en" ? "en-GB" : (frappe.boot.lang || "en-GB").replaceAll("_", "-");
    const dateText = (iso, options) => new Date(iso + "T12:00:00").toLocaleDateString(locale(), options);
    const link = (dt, name) => "/app/" + frappe.router.slug(dt) + (name ? "/" + encodeURIComponent(name) : "");
    const draftCount = n => n === 1 ? __("1 draft for review") : __("{0} drafts for review", [n]);
    const arrow = () => icon("arrow-right");
    const button = (action, text, style = "", glyph = "") =>
        `<button type="button" data-action="${action}" class="${style}">${glyph && icon(glyph)}${label(text)}</button>`;
    const route = (parts, filters) => {
        frappe.route_options = filters || null;
        return frappe.set_route(parts);
    };
    const state = (text, retry = "") => `<div class="ho-state" role="status">${label(text)}
        ${retry ? button(retry, "Retry", "ho-link", "refresh-cw") : ""}</div>`;

    class Overview {
        constructor(wrapper) {
            this.root = document.createElement("main");
            this.root.className = "her-overview";
            wrapper.append(this.root);
            this.tab = "All assignments";
            this.filters = {};
            this.page = 1;
            this.sequence = {operations: 0, finance: 0};
            this.root.addEventListener("click", e => {
                const el = e.target.closest("[data-action]");
                if (el) this.act(el.dataset.action, el);
            });
            this.root.addEventListener("change", e => this.change(e.target));
        }

        show() {
            if (!frappe.boot.allowed_workspaces.some(w => w.name === "Crane Operations")) {
                this.root.innerHTML = state("You do not have access to the Crane Operations workspace.");
                return;
            }
            this.reportsView = frappe.get_route()[1] === "reports";
            this.root.innerHTML = this.reportsView ? `<header class="ho-header"><h1>${label("Reports")}</h1></header><section class="ho-card ho-reports"></section>` :
                `<header class="ho-header"><div><h1>${label("Crane Operations")}</h1><div class="ho-date"></div></div>
                    <div class="ho-commands">${frappe.model.can_create(dtContract) ? button("new-contract", "New assignment", "ho-secondary", "calendar") : ""}
                    ${frappe.model.can_create(dtSheet) ? button("new-sheet", "New timesheet", "ho-primary", "plus") : ""}</div></header>
                <section class="ho-card ho-fleet" aria-label="${label("Fleet")}"></section>
                <div class="ho-middle"><section class="ho-card ho-assign"></section><section class="ho-card ho-alerts"></section></div>
                <section class="ho-card ho-finance"></section>
                <div class="ho-refresh">${button("refresh", "Refresh data", "", "refresh-cw")}</div>`;
            this.load("operations");
            if (!this.reportsView) this.load("finance");
        }

        async load(key) {
            const seq = ++this.sequence[key];
            this[key] = null;
            this[key + "Error"] = false;
            this.render();
            try {
                const args = key === "finance" ? {month: this.month, company: this.company} : {};
                const result = await frappe.xcall(method + "get_" + key, args);
                if (seq !== this.sequence[key]) return;
                this[key] = result;
                if (key === "finance") this.month = result.start;
            } catch {
                if (seq !== this.sequence[key]) return;
                this[key + "Error"] = true;
            }
            this.render();
        }

        render() {
            const ops = this.operations, fin = this.finance;
            const set = (sel, html) => {
                const el = this.root.querySelector(sel);
                if (el && el._lastHTML !== html) { el.innerHTML = html; el._lastHTML = html; }
            };
            const pending = key => this[key + "Error"] ? state("Could not load this section.", "retry-" + key) : state("Loading…");
            if (this.reportsView) {
                set(".ho-reports", ops ? this.reportLinks(ops.reports) : pending("operations"));
                return;
            }
            const day = ops?.day || frappe.datetime.get_today();
            set(".ho-date", esc(dateText(day, {weekday: "long", day: "numeric", month: "long", year: "numeric"})));
            set(".ho-fleet", ops ? this.fleet(ops) : pending("operations"));
            set(".ho-assign", ops ? this.assignments(ops) : pending("operations"));
            set(".ho-alerts", this.alerts(ops, fin, pending));
            set(".ho-finance", fin ? this.financial(fin, day) : pending("finance"));
        }

        reportLinks(reports) {
            const reportUrl = name => {
                const info = frappe.boot.user.all_reports[name];
                return esc(frappe.utils.generate_route({name, type:"Report",
                    is_query_report:info?.report_type !== "Report Builder", report_ref_doctype:info?.ref_doctype}));
            };
            return `<div class="ho-card-head"><h2>${label("Rental reports")}</h2><a href="/app/crane-operations">${label("Workspace")} ${arrow()}</a></div>
                ${reports.length ? `<div class="ho-report-list">${reports.map(r =>
                    `<a href="${reportUrl(r)}">${icon("chart-no-axes-column-increasing")}${label(r)}${arrow()}</a>`).join("")}</div>` : state("No reports available.")}`;
        }

        fleet(ops) {
            if (!ops.fleet) return state("Fleet data is unavailable for your account.");
            const keys = ["Total cranes"];
            if (ops.can_book) keys.push(...(ops.can_log ? ["On hire", "Available", "Reserved"] : ["Booked", "Available"]));
            else keys.push("Operational");
            if (ops.can_log && ops.fleet.Booked) keys.push("Booked");
            keys.push("In service");
            if (ops.fleet.Inactive) keys.push("Inactive");
            return keys.map(k => {
                const value = k === "Total cranes" ? Object.values(ops.fleet).flat().length : this.fleetNames(k).length;
                return `<button class="ho-metric" data-action="fleet" data-key="${k}" ${value ? "" : "disabled"}><span><i class="ho-dot ${this.tone(k)}"></i>${label(k)}</span><strong>${value}</strong></button>`;
            }).join("");
        }

        fleetNames(k) { return this.operations.fleet[k === "On hire" ? "In progress" : k] || []; }
        tone(k) { return ({"On hire": "green", Available: "green", Reserved: "gold", "In service": "red"})[k] || "slate"; }

        assignments(ops) {
            if (!ops.can_book) return state("Assignment data is unavailable for your account.");
            const all = ops.bookings;
            const rows = all.filter(row => (this.tab === "All assignments" || row.status === this.tab) &&
                (!this.filters.crane || row.crane === this.filters.crane) &&
                (!this.filters.customer || row.customer === this.filters.customer) && (!this.filters.missing || row.missing));
            const pages = Math.max(1, Math.ceil(rows.length / pageSize));
            this.page = Math.min(this.page, pages);
            const start = (this.page - 1) * pageSize, visible = rows.slice(start, start + pageSize);
            const filtered = Object.values(this.filters).some(Boolean);
            const tabs = ops.can_log ? ["All assignments", "In progress", "Reserved"] : ["All assignments"];
            const pageButton = (n, content, attrs = "") => `<button data-action="page" data-page="${n}" ${attrs}>${content}</button>`;
            return `<div class="ho-card-head"><h2>${label("Today’s assignments")} <small>${all.length}</small></h2><a href="${link(dtContract)}">${label("View all")} ${arrow()}</a></div>
                <div class="ho-tools"><div class="ho-tabs" role="group" aria-label="${label("Assignment status")}">${tabs.map(t =>
                    `<button data-action="tab" data-key="${t}" aria-pressed="${t === this.tab}">${label(t)}</button>`).join("")}</div>
                    <button class="ho-filter" data-action="filter" aria-expanded="${!!this.filterOpen}">${icon("funnel")}${label("Filter")}${filtered ? '<i class="ho-dot gold"></i>' : icon("chevron-down")}</button></div>
                ${this.filterOpen ? this.filterPanel(all) : ""}
                <div class="ho-table-wrap"><table><thead><tr>${["Crane","Customer / site","Operator","Status","Next action"].map(k => `<th scope="col">${label(k)}</th>`).join("")}</tr></thead>
                <tbody>${visible.map(row => this.row(row)).join("")}</tbody></table>
                ${visible.length ? "" : state(all.length ? "No assignments match these filters." : "No cranes are booked for today.")}</div>
                <footer><span>${esc(__("Showing {0} of {1} assignments", [visible.length, rows.length]))}</span><div class="ho-pager">
                ${pageButton(this.page-1, icon("chevron-left"), `aria-label="${label("Previous page")}" ${this.page === 1 ? "disabled" : ""}`)}
                ${[...new Set([1, this.page, Math.min(this.page + 1, pages), pages])].sort((a,b) => a-b).map(n => pageButton(n, n, n === this.page ? 'aria-current="page"' : "")).join("")}
                ${pageButton(this.page+1, icon("chevron-right"), `aria-label="${label("Next page")}" ${this.page === pages ? "disabled" : ""}`)}
                </div></footer>`;
        }

        row(row) {
            const detail = [row.model === row.crane ? "" : row.model, row.capacity ? __("{0} t", [row.capacity]).trim() : ""].filter(Boolean).join(" · ");
            const canOpen = row.draft || frappe.model.can_create(dtSheet);
            let action = row.status === "Reserved" && !row.draft ? "Start rental" : "Add hours";
            if (row.draft && !frappe.model.can_write(dtSheet)) action = "View timesheet";
            if (!canOpen) action = "View contract";
            return `<tr><td><a href="${link("Crane", row.crane)}">${esc(row.crane)}</a><small>${esc(detail)}</small></td>
                <td><a href="${link(dtContract, row.assignment)}">${esc(row.customer)}</a><small>${esc(row.location)}</small></td>
                <td data-label="${label("Operator")}">${esc(row.drivers.join(", ") || "—")}</td><td><span class="ho-pill ${row.status === "In progress" ? "green" : "gold"}"><i></i>${label(row.status)}</span></td>
                <td><button class="ho-link" data-action="work" data-key="${esc(row.name)}">${label(action)} ${arrow()}</button></td></tr>`;
        }

        filterPanel(rows) {
            const select = (key, text) => `<label>${label(text)}<select data-filter="${key}"><option value="">${label("All")}</option>${[...new Set(rows.map(r => r[key]))].sort().map(v =>
                `<option value="${esc(v)}" ${this.filters[key] === v ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>`;
            return `<div class="ho-filter-panel">${select("crane","Crane")}${select("customer","Customer")}
                ${this.operations.can_log ? `<label><input type="checkbox" data-filter="missing" ${this.filters.missing ? "checked" : ""}> ${label("Missing timesheets")}</label>` : ""}
                ${button("clear","Clear filters","ho-link")}</div>`;
        }

        alerts(ops, fin, pending) {
            const alert = (glyph, title, detail, action, text, tone) =>
                `<div class="ho-alert"><span class="ho-alert-icon ${tone}">${icon(glyph)}</span><div><strong>${label(title)}</strong><small>${esc(detail)}</small></div>
                <button class="ho-link" data-action="${action}">${label(text)} ${arrow()}</button></div>`;
            const rows = [];
            const missing = ops?.bookings.filter(r => r.missing).length;
            if (!ops) rows.push(pending("operations"));
            if (ops?.can_book && ops.can_log) rows.push(alert("clock","Missing timesheets", missing === 1 ? __("1 needs your review") : __("{0} need your review", [missing]), "missing","Review","red"));
            if (ops?.service != null) rows.push(alert("wrench","Service due", ops.service === 1 ? __("1 crane due") : __("{0} cranes due", [ops.service]),"service","Open service","gold"));
            if (!fin) rows.push(pending("finance"));
            if (fin?.overdue_today != null) rows.push(alert("file-text","Overdue invoices", __("{0} awaiting payment", [fin.overdue_today]),"overdue","View invoices","red"));
            if (fin?.review != null) rows.push(alert("handshake","Partner settlements", draftCount(fin.review),"review","Review","gold"));
            return `<div class="ho-card-head"><h2><i class="ho-dot gold"></i>${label("Action required")}</h2></div>${rows.join("") || state("No review queues available.")}`;
        }

        financial(f, day) {
            const amount = n => esc(f.currency) + " " + esc(new Intl.NumberFormat(locale(), {maximumFractionDigits: frappe.boot.sysdefaults.currency_precision || 2}).format(n));
            const metric = (key, n, hint, action) => n == null ? "" :
                `<button data-action="${action}"><span>${label(key)}</span><strong>${amount(n)}</strong><small>${esc(hint)}</small></button>`;
            const cards = metric("Rental revenue", f.revenue, f.start.slice(0,7) === day.slice(0,7) ? __("This month") : __("Selected month"), "revenue") +
                metric("Awaiting collection", f.outstanding, f.overdue === 1 ? __("1 overdue invoice") : __("{0} overdue invoices", [f.overdue]), "receivables") +
                metric("Partner settlements", f.distribution, draftCount(f.period_review), "period-review");
            return `<div class="ho-card-head"><h2>${label("Financial overview")}</h2><div class="ho-period">
                ${f.companies.length > 1 ? `<select data-company aria-label="${label("Company")}">${f.companies.map(c => `<option ${c === f.company ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>` : ""}
                <label title="${esc(f.company)}"><span>${esc(dateText(f.start, {month:"long",year:"numeric"}))}</span>${icon("chevron-down")}
                <input type="month" data-month aria-label="${label("Financial month")}" max="${day.slice(0,7)}" value="${f.start.slice(0,7)}"></label></div></div>
                <div class="ho-amounts">${cards || state("Financial data is unavailable for your account.")}</div>`;
        }

        change(el) {
            if (el.hasAttribute("data-month") && el.value && el.validity.valid) this.month = el.value + "-01";
            else if (el.hasAttribute("data-company")) this.company = el.value;
            else if (el.dataset.filter) {
                this.filters[el.dataset.filter] = el.type === "checkbox" ? el.checked : el.value;
                this.page = 1;
                this.render();
                this.root.querySelector(`[data-filter="${el.dataset.filter}"]`)?.focus();
                return;
            } else return;
            this.load("finance");
        }

        act(action, el) {
            const ops = this.operations, fin = this.finance, k = el.dataset.key;
            switch (action) {
                case "refresh": this.load("operations"); return this.load("finance");
                case "retry-operations": return this.load("operations");
                case "retry-finance": return this.load("finance");
                case "new-contract": return frappe.new_doc(dtContract);
                case "new-sheet": return frappe.new_doc(dtSheet);
                case "fleet": return route(["List","Crane"], k === "Total cranes" ? {name:["is","set"]} : {name: ["in", this.fleetNames(k)]});
                case "service": return route(["List","Crane Maintenance"], {docstatus: "0", status:"Planned",actual_start_date:["<=",ops.day]});
                case "overdue": case "receivables": return route(["query-report","Simple Receivable Summary"],
                    {company:fin.company, report_date:action === "overdue" ? fin.today : fin.end,
                     group_by:"Invoice", due_status:action === "overdue" ? "Overdue" : "All"});
                case "revenue": return route(["query-report","Crane Rental Profitability"], {company:fin.company, from_date:fin.start,to_date:fin.end,view:"By Month"});
                case "review": case "period-review": return route(["List","Crane Profit Settlement"],
                    {company:fin.company,docstatus:"0",...(action === "period-review" ? {posting_date:["between",[fin.start,fin.end]]} : {})});
                case "work": {
                    const row = ops.bookings.find(r => r.name === k);
                    if (row.draft) return route(["Form", dtSheet, row.draft]);
                    if (!frappe.model.can_create(dtSheet)) return route(["Form",dtContract,row.assignment]);
                    return frappe.new_doc(dtSheet, {assignment:row.assignment, crane:row.crane, customer:row.customer,
                        location:row.location, period_start:ops.day, period_end:ops.day,
                        rental_rate:row.rental_rate, rental_rate_unit:row.rental_rate_unit});
                }
                case "page": this.page = Number(el.dataset.page); break;
                case "filter": this.filterOpen = !this.filterOpen; break;
                case "clear": this.filters = {}; this.tab = "All assignments"; this.page = 1; break;
                case "tab": this.tab = k; this.page = 1; break;
                case "missing": this.filters = {missing:true}; this.tab = "All assignments"; this.filterOpen = true; this.page = 1; break;
            }
            this.render();
            if (action === "missing") this.root.querySelector("[data-filter=missing]")?.focus();
            else this.root.querySelector(`[data-action="${action}"]${k ? `[data-key="${CSS.escape(k)}"]` : ""}${el.dataset.page ? `[data-page="${el.dataset.page}"]` : ""}`)?.focus();
        }
    }
    const page = frappe.pages["crane-overview"];
    page.on_page_load = wrapper => { wrapper.overview = new Overview(wrapper); };
    page.on_page_show = wrapper => wrapper.overview.show();
})();
