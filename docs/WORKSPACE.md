# Crane Operations

## Operations overview

Open `/app/crane-overview` or the site root. **New assignment** opens a Rental Contract. **New timesheet** opens a Crane Timesheet. From a booking, **Add hours** opens a visible draft covering today when one exists. Otherwise the action opens a new Timesheet with the crane, contract, customer, site, day and booking rate filled in. **Start rental** opens the same work-entry form. Saving and submitting use the native document workflows.

- **Fleet** counts readable cranes. In service and Inactive use the crane’s operational condition. A current booking is On hire once a non-cancelled Timesheet records positive work or overtime within that booking through today. Before the first recorded work it is Reserved. A crane with a booking whose contract or work details are inaccessible can show as Booked. A user without contract read access sees Operational in place of bookable availability.
- **Today’s assignments** shows one row per visible, non-cancelled booking covering the site date. The tabs and crane/customer filters apply together, with five results per page. Operators come from today’s shifts. A dated downtime entry counts as a log. An overnight shift ending exactly at midnight belongs to the previous day.
- **Action required** opens bookings missing today’s log, planned repairs with a start date through today, overdue company receivables, or draft partner settlements. The service count is distinct cranes. The review link opens their maintenance records.
- **Financial overview** uses the selected company’s currency. Rental revenue matches Total Income in Crane Rental Profitability for the month through the reporting date. Awaiting collection uses the Simple Receivable Summary payment-ledger balance at month end, or today for the current month. Partner settlements sums the external distribution on currently draft settlements with posting dates in the selected period. The separate action queues always use current data.
- Use **Refresh data** to reload the overview. **Reports** lists permitted reports from the site’s saved workspace. The native Desk search, notifications and user menu are available from the top bar. On narrow screens, the menu button opens the sidebar.

The same header and rail follow you into invoices, rental records and reports. The breadcrumb on a saved document links back to its list. In English, native filters and document tools sit on the right. In Arabic, they sit on the left. Use the panel button beside the page actions to toggle them. On phones the top menu opens app navigation and the page panel button opens record tools. Both light and dark Desk themes are supported.

On an existing v15 bench, deploy the updated app and run `bench --site YOUR_SITE migrate` to register the Desk Page, then reload Desk. The standard app public-assets path serves the sidebar and icons. No rental data migration is needed for this dashboard.

## Editable workspace directory

Open **Workspace** in the overview breadcrumb, or visit `/app/crane-operations`. The directory has a shallow crane panorama and seven section cards in four desktop columns. The cards contain compact icon/link rows, colored headings and permission-filtered record counts. Mobile layouts stack the native blocks.

The workspace navigation starts closed on a fresh page load. The menu button beside the page title opens it; your toggle choice is preserved during subsequent workspace updates. The title area and sidebar share a straight edge and a continuous charcoal background. On desktop the full-height sidebar scrolls independently. On mobile you can close the panel with the menu button, Escape, a navigation link, or a tap outside the panel.

## Edit on your site

1. Sign in as Administrator or a user with **Workspace Manager**.
2. Open Crane Operations and click the native **Edit** button at the bottom (shown as **تصحيح** in the installed Arabic translation).
3. Hover over a card and use its **pencil** button to change its **Label** or **Card Links**. Add a row, choose **Link Type** (DocType, Page or Report), choose **Link To**, and set its label. Confirm the dialog.
4. Use the drag handle to reorder blocks and the resize handle to change widths. Click heading/text blocks to edit their text. Use the block **+** control to add a Shortcut, Card, Heading or other native block. A shortcut's pencil edits its destination and label.
5. Click **Save** at the top right. **Discard** leaves the saved arrangement unchanged.

Edits affect this shared workspace and survive app migrations. Record counts refresh automatically and respect record permissions; they are totals, not open/outstanding counts. Colors, row icons and pill styling come from the app stylesheet; the native editor changes content and layout, not the theme CSS.

A System Manager can assign Workspace Manager to the people responsible for the shared layout. This role controls workspace editing; it does not grant access to the accounting or rental documents behind the cards. Normal document/report permissions still apply. No developer mode is required. Users who want a separate layout can use Frappe's workspace duplication feature to create a private copy.

## Installation and persistence

`sync_operations_workspace()` installs the new layout once per site, tracked by the internal default `her_operations_workspace_layout_v2`. Later calls leave the workspace untouched, including intentional deletions. The template lives outside the standard module Workspace directory, and the live workspace has no Module, so migration imports and developer-mode exports cannot replace the site's arrangement.

The first upgrade preserves the previous full Workspace JSON in `private/backups/her-workspace-before-v2.json`. Keep it for administrative recovery. The upgrade retains existing access roles and other widget definitions. It does not delete old Pages or Custom HTML Blocks. Future changes to the bundled template apply to new sites only; existing sites should use Edit.

For an existing site, apply this presentation-only update with:

```bash
bench --site YOUR_SITE execute heavy_equipment_rental.workspace.sync_operations_workspace
bench --site YOUR_SITE clear-cache
```

Then reload the browser. Standard installation/migration also runs the initializer. No rental DocType schema or accounting changes are involved.

The regenerated panorama displays at 10:1 with a maximum height of one quarter of the viewport. The Sections/الأقسام heading has been removed.

The Mode of Payment Statement is under Financial Reports. Its one-time upgrade patch adds only the report link and preserves the site's other links and layout.

**Simple Receivable Summary** is also under Financial Reports. Installation and migration add its link once to the saved workspace.

## Crane Insights

Open **Crane Insights** at `/app/crane-insights` for the stakeholder dashboard. Fleet size and condition reflect the current visible Crane records. The 7-, 30- and 90-day controls apply to submitted Crane Timesheets ending in the selected period, through today. Each timesheet contributes its full billable hours on its end date. Working cranes have positive hours in the period. The ranking links the five highest-hour cranes to their records.

The workspace uses the existing System Manager, Projects Manager, Projects User and Accounts Manager roles. Figures respect record permissions. Viewers without Timesheet read access see the fleet snapshot and an access message for work metrics. Installation and migration create the workspace and update its app-managed dashboard block. To install just the dashboard, run `bench --site YOUR_SITE execute heavy_equipment_rental.crane_insights.install_workspace` and clear the site's cache.

The compact yellow and navy dashboard lists every visible crane, including those with zero expenses. Expand a crane to inspect dated charges and open their Grouped Expense documents. Expense cards count submitted crane-linked batches and lines by **row posting date** in the selected period. Totals are shown separately per currency. Expenses without a crane are excluded. Grouped Expense read access is required for amounts and details.
