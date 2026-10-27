# Industrial theme

Implemented on 2026-10-27 exclusively in the `heavy_equipment_rental` (HER) app. This is presentation only: no workspace records, order, navigation, DocTypes, schema, permissions, rental logic or Frappe/ERPNext core files are changed. Existing logo links are retained. The `arab_erp_theme` app is unchanged by this work; its pre-existing expense changes are preserved. Only sites with HER installed receive HER assets.

## Changed files

Paths below are relative to `apps/heavy_equipment_rental/`:

- `heavy_equipment_rental/hooks.py`: load HER palette before Desk/login CSS using supported asset hooks.
- `heavy_equipment_rental/public/css/palette.css`: industrial light/dark variables and accessible status foregrounds.
- `heavy_equipment_rental/public/css/industrial.css`: inset sidebar rows, contained icons, soft amber active state, flat shortcut cards, forms, buttons, tables, tabs and dialogs.
- `heavy_equipment_rental/public/css/loaders.css`: shared GIF loading visuals for Desk and login, including startup splash, freeze overlay, workspace skeletons, widget/list/search loaders and Query Report loading artwork.
- `heavy_equipment_rental/public/css/login.css`: login styling with proportionate logo, inputs and buttons.
- `heavy_equipment_rental/public/branding/logo.png`: supplied equipment emblem, copied without alteration.
- `heavy_equipment_rental/public/branding/favicon.ico`: 16/32/48/64px icons derived from the full emblem, with aspect ratio and transparency preserved.
- `heavy_equipment_rental/public/branding/favicon.png`: 180px PNG alternative.
- `heavy_equipment_rental/public/branding/crane-loader.gif`: supplied GIF, copied without alteration.
- `heavy_equipment_rental/public/branding/crane-loader-still.png`: first frame for reduced motion.
- `heavy_equipment_rental/branding.py`: idempotent HER branding settings; preserves custom uploaded branding.
- `frontend/src/BrandedLoader.vue`: reusable GIF/still-frame component for existing calendar/timeline loading regions.
- `frontend/src/App.vue`, `frontend/src/ResourceTimeline.vue`, `frontend/src/style.css`: connect the loader to the existing loading refs without altering fetching or filters.
- `frontend/index.html`: GIF fallback before Vue mounts; matching favicon.
- `heavy_equipment_rental/public/frontend/` and `heavy_equipment_rental/www/rental_calendar.html`: rebuilt frontend assets and template.
- `README.md`: theme ownership and documentation link.

Rental app documentation: `docs/PROJECT_CONTEXT.md`, `docs/DECISIONS.md`, `docs/PROGRESS.md`, and this file.

Public URLs start with `/assets/heavy_equipment_rental/branding/`. Logo and favicon use the existing supported Navbar/Website Settings and theme hooks. The development site’s Navbar/Website branding settings now point to HER assets. HER’s branding function also runs after installation/migration; it replaces framework/shared defaults and preserves custom uploads. Sites with custom branding retain their existing setting values.

## Loading and accessibility

The supplied GIF is now the main loading artwork, including the initial Desk startup and post-login splash. `Website Settings.splash_image` and the HER hook point to the GIF; the navbar and login logo remain the PNG. Existing HER splash settings still pointing to the logo upgrade to the GIF. Custom uploaded branding remains preserved.

`loaders.css` styles existing Frappe loading containers without wrapping functions, intercepting requests or changing timers. It covers freeze overlays, workspace/sidebar skeletons, list and quick-list loading, chart loading, search loading containers and Query Report loading artwork. Chart “No Data” and report empty/error artwork remain separate. Frappe retains control of every native indicator’s visibility and removal.

The calendar and timeline use a reusable Vue loader controlled by their existing `loading` refs. A temporary GIF fallback also displays before Vue mounts. Busy-region artwork does not capture pointer events. CalendarAgenda’s redundant spinner is hidden visually while the branded loader is visible. No data-fetching, route or filter behavior changes.

Reduced motion selects the extracted still frame through CSS for native loaders and a `<picture>` source for Vue/startup fallback loaders. There are no artificial delays or new global overlays.
Light remains Frappe’s default for users without a theme preference. Existing Dark and Automatic preferences remain supported. Yellow primary buttons use graphite labels; small status text and destructive buttons use darker variants for contrast. RTL relies on native Frappe RTL styles and avoids directional layout overrides.

## Build and refresh

Run from `/home/xxx/bench1/my-bench`:

```sh
npm --prefix apps/heavy_equipment_rental/frontend run build
bench build --app heavy_equipment_rental
bench --site cranes-dev2.arab-erp.com clear-cache
bench --site cranes-dev2.arab-erp.com clear-website-cache
```

These commands were completed successfully. No migration is needed because there are no schema changes. On another installed site, substitute its name and apply HER branding with `bench --site YOUR_SITE execute heavy_equipment_rental.branding.apply_branding`. Hard-refresh the browser; an existing cached favicon may need a new tab or a fresh browser session.

## Verification

Headless Chromium checks on `cranes-dev2.arab-erp.com` covered the login screen, Crane Operations workspace, Crane Assignment list, unsaved Assignment form and a native dialog. Light/dark colors, logo loading, favicon HTTP response, native freeze counts/dismissal, reduced-motion still frame and 320px/390px mobile layout were checked. RTL was also emulated with Arabic document direction/language and the native Frappe/ERPNext RTL CSS bundles, without changing user language settings. No test documents were saved. Workspace data was compared before and after verification.

For manual review:

1. Open `/login` and confirm the supplied logo, clear input focus and yellow Login button.
2. Sign in, open the existing Crane Operations workspace, then lists and forms. Confirm the navbar logo still links to `/app` and that navigation/order are unchanged.
3. Use Frappe’s theme switcher to select Light, Dark and Automatic; inspect cards, controls, tabs and a dialog.
4. Reload Desk and sign in from login: the startup splash must show the crane GIF, never the PNG logo. Open an existing Query Report or reload the calendar/timeline and confirm their loading artwork. Trigger an existing operation that uses Frappe’s freeze overlay. Confirm the crane GIF is centered and disappears when the operation completes. Requests without an existing loading container do not introduce a global overlay.
5. Enable the browser’s reduced-motion setting: the same overlay must use the still image.
6. Use Arabic/RTL and narrow mobile widths; check menus, forms and list scrolling.
7. Check the browser tab favicon and Developer Tools console.

The local environment reports `Error connecting to socket.io: Unauthorized: AggregateError`. The same error was reproduced with all theme CSS disabled; it is an existing realtime connection issue. No theme JavaScript or browser page exceptions were introduced.

2026-10-27 refinement: corrected clipped sidebar icons/native negative margins, inset rows, soft amber selection and flat shortcut cards. Extended the GIF to startup/post-login splash and other existing loading regions; verified real calendar/timeline requests and native report show/hide behavior.
