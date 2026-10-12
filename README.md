### Jimmy Cranes

cranes

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch develop
bench install-app jimmy_cranes
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/jimmy_cranes
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit

### Crane rental operations

This app owns the `Crane`, `Crane Operator`, `Crane Assignment`, `Assigned Crane`, `Crane Timesheet`, and `Timesheet Entry` DocTypes. One assignment batch can contain 100+ cranes, and one timesheet can record multiple cranes and operators. The existing lowercase `crane` DocType from the separate `cranes` app and its `Operator` DocType are unrelated to these rental records.

ERPNext supplies `Customer` and `Project`. `Project.customer` is the customer relationship. Native `Project.expected_start_date` and `Project.expected_end_date` map to the rental job dates. The version-controlled `Project.crane_rental_status` custom field provides the requested rental status choices while preserving ERPNext's standard Project status. A Project needs a customer before it can be used in a rental assignment or timesheet; rental dates must fit its expected dates. Project extensions should be reflected by updating those expected dates first.

Install or update on an existing bench with ERPNext:

```bash
bench --site your-site install-app jimmy_cranes
bench --site your-site migrate
```

Open **Crane**, **Crane Operator**, **Crane Assignment**, or **Crane Timesheet** from Desk search. On a saved ERPNext **Project**, use **Create → Crane Assignment** to start a batch with the Project filled in, or **View → Crane Assignments** to see its batches. The Project dashboard also counts related assignments and timesheets. The child grids hold all crane assignments and timesheet entries in a single parent document. Server validation checks project date windows, assignment dates, crane allocation across projects, timesheet assignment coverage, and nonnegative capacity, rates, and hours. Confirmed, In Progress, and Completed assignments are eligible for historical timesheets; only Confirmed and In Progress assignments reserve a crane against other projects.

Run the focused tests after installing the app on a test site:

```bash
bench --site your-test-site run-tests --app jimmy_cranes
```
