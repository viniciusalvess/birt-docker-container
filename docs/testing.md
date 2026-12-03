# Functional validation

## Prerequisites

- Docker Desktop in Linux container mode.
- Python 3.11+ and `python -m pip install -r tests/requirements.txt`.
- Chromium for Playwright: `python -m playwright install chromium`.
- The verified archive and prepared runtime (`./scripts/prepare-version.ps1 4.25.0 all`).

Synthetic report files are generated from the official viewer samples and live under ignored `testdata/`:

```powershell
python tests/prepare-synthetic-reports.py
```

## Content-validated exports

Run against an isolated container already mounting `testdata/reports` into `/opt/birt/reports`:

```powershell
$env:BIRT_TEST_URL='http://127.0.0.1:18085'
$env:BIRT_CONTEXT_PATH='ROOT'
python tests/report_validation.py
```

For the TLS proxy test, use `$env:BIRT_TEST_URL='https://localhost'` and `$env:BIRT_CONTEXT_PATH='birt-reports'`. The validator fetches the official sample report via `/run` with the sample's required parameters and checks HTML output, PDF signature/page count/content, XLSX OOXML structure/cells, and XLS SpreadsheetML structure. It checks simple and chart reports.

## Browser viewer tests

```powershell
$env:BIRT_TEST_TARGETS='[{"name":"root","base":"http://127.0.0.1:18085","context":"ROOT"},{"name":"named","base":"http://127.0.0.1:18091","context":"birt-reports"}]'
python tests/playwright_viewer.py
```

The script checks rendered report text and parameter values, context-prefixed BIRT assets, chart image rendering, 14-page pagination, parameter dialog, print dialog, console errors and failed network requests. It saves screenshots under ignored `testdata/browser/`. It can test the isolated self-signed HTTPS reverse proxy by using `base=https://localhost`; certificate errors are ignored only in this local test browser context.

For locale validation, start a custom development image with `BIRT_VIEWER_LOCALE=pt_BR`, `JAVA_OPTS=-Duser.country=BR -Duser.language=pt -Duser.timezone=America/Sao_Paulo`, and the same fixture mount, then run:

```powershell
$env:BIRT_TEST_URL='http://127.0.0.1:18093'
$env:BIRT_CONTEXT_PATH='reports'
python tests/locale_validation.py
```

It checks UTF-8 browser text, a localized date, XLSX Unicode values, and PDF accented text with a saved rendered page. Python generates the report fixture in UTF-8, avoiding PowerShell console-codepage corruption.

## Authentication tests

Requires an isolated synthetic MySQL schema with Laravel-shaped `sessions`, `users`, and `users_tenants` tables. The test must not use real session ids. With the custom image configured with `BIRT_USE_SESSION_ID=true`:

```powershell
$env:BIRT_TEST_URL='http://127.0.0.1:18088'
$env:BIRT_CONTEXT_PATH='birt-reports'
python tests/auth_integration.py
```

The script checks anonymous endpoint coverage, invalid/expired/injected tokens and claim mismatches, then validates server-side viewer session continuation and PDF export. The suite has been executed for ROOT and named contexts. Tenant row authorization in individual report SQL is outside this filter and requires staging review.

The synthetic schema and user/session records are in `tests/mysql-auth-fixture.sql`. Firebird comparison uses:

```powershell
$env:BIRT_TEST_CONTAINER='birt-firebird-test'
$env:BIRT_FIREBIRD_DB_CONTAINER='birt-firebird-db'
$env:BIRT_FIREBIRD_SYSDBA_PASSWORD='synthetic-test-password'
$env:BIRT_TEST_URL='http://127.0.0.1:18090'
$env:BIRT_CONTEXT_PATH='ROOT'
python tests/firebird_jndi_validation.py
```

The test loads `tests/firebird-fixture.sql` into the isolated database as SYSDBA, grants the synthetic report user `SELECT`, verifies a direct JNDI/Jaybird query, then asserts the report output contains the row. The inherited chart report filters for `CUSTOMERNUMBER < paramCust`; the fixture row is 130 and the test uses 131. The password is for a disposable test database only and is not printed.

To exercise the legacy ROOT mount specifically on the custom image (independent of the standard ROOT mount in the aggregate stack), run:

```powershell
python tests/custom_root_mount_validation.py
```

This starts a uniquely named custom development container on an ephemeral localhost port, mounts only `testdata/reports` at `/usr/local/tomcat/webapps/ROOT/report`, validates simple and chart HTML/PDF/XLS/XLSX content, restarts the container, re-resolves Docker's published port, checks the mounted report checksum and repeats the content validation. The container is removed in `finally`; no external service is used.

The custom default remains `/usr/local/tomcat/webapps/ROOT/report` for every context. The custom image isolates Tomcat's Host `appBase` so the engine can read mounted files without auto-deploying the legacy `webapps/ROOT` directory. For a small report-directory change, use the targeted health/configuration/report request instead of running the entire release suite unless full regression validation is requested.

Validate context-path rejection across all four image variants with:

```powershell
python tests/context_validation.py 4.25.0
```

It verifies traversal, nested paths and unsafe characters fail during startup with the actionable `Invalid BIRT_CONTEXT_PATH` message. Valid ROOT and named paths are exercised by the full runtime/browser suite.

## Release test levels

- `scripts/test-image.ps1` / `.sh`: startup and home route smoke only.
- `tests/report_validation.py`: report execution and export content.
- `tests/playwright_viewer.py`: interactive browser, assets, charts, pagination, dialogs.
- `tests/auth_integration.py`: synthetic session database and route enforcement.
- `tests/locale_validation.py`: Portuguese browser, date, PDF, and XLSX rendering.
- `tests/firebird_jndi_validation.py`: Firebird direct JNDI plus BIRT report data assertion.
- Manual isolated Compose integrations: MySQL and Firebird JNDI, report volumes, Nginx TLS proxy, locale, restart/recreation.

`prepare-release.ps1 -Test` / `prepare-release.sh --test` run all four image smoke checks and then the full runner below. It fails if a category fails; direct image smoke alone is never release acceptance.

The full runner is `scripts/full-validation.ps1 4.25.0` on Windows or `scripts/full-validation.sh 4.25.0` in Git Bash/Linux. It writes `testdata/release-validation-latest.json` and exits nonzero if a required service or category fails. It records **14 top-level required categories** (the report/browser/auth scripts contain many additional assertions): MySQL fixture; three content-validated export targets; browser tests; Portuguese locale; MySQL JNDI; ROOT and named auth; unavailable-auth-DB fail-closed; Firebird ROOT and named; both report mounts/restart; image metadata/separation. Run the additional custom ROOT legacy mount check above as part of final release review; the final 4.25.0 report records this supplemental check separately from the 14 orchestrated categories.

Run full PowerShell validation on Windows after starting the isolated test stack:

```powershell
./scripts/full-validation.ps1 4.25.0
```

Run the Bash implementation from Git Bash (on this workstation: `& 'C:\Program Files\Git\bin\bash.exe' scripts/full-validation.sh 4.25.0` in PowerShell) or Linux:

```bash
./scripts/full-validation.sh 4.25.0
```

The test stack requires standard ROOT at port `18085`, custom named development at `18091`, production custom HTTPS Nginx proxy at `https://localhost:443`, locale image at `18093`, authenticated custom ROOT/named at `18087`/`18088`, MySQL report container at `18094`, and Firebird custom ROOT/named at `18090`/`18092`. MySQL and Firebird DB services must be separate isolated containers. Configure the runner environment with:

| Variable | Required value |
|---|---|
| `BIRT_TEST_DOCKER_NETWORK` | Name of disposable shared Docker network used by auth outage test |
| `BIRT_MYSQL_DB_CONTAINER` | Synthetic MySQL database container name |
| `BIRT_MYSQL_ROOT_PASSWORD` | Synthetic DB's root password (environment only; not echoed) |
| `BIRT_MYSQL_CONTAINER` | BIRT container running the MySQL JNDI report at port 18094 |
| `BIRT_FIREBIRD_DB_CONTAINER` | Synthetic Firebird database container |
| `BIRT_FIREBIRD_SYSDBA_PASSWORD` | Synthetic Firebird SYSDBA password (environment only) |
| `BIRT_FIREBIRD_ROOT_CONTAINER`, `BIRT_FIREBIRD_NAMED_CONTAINER` | BIRT containers at ports 18090 and 18092 |
| `BIRT_REPORT_ROOT_CONTAINER`, `BIRT_REPORT_NAMED_CONTAINER` | Isolated containers with legacy ROOT and stable named report mounts |

The suite uses the database container environment to load synthetic schema/rows; passwords must not be committed, printed, or sourced from production secrets. In Windows Git Bash, environment variables set in the calling PowerShell process are inherited. If a first run fails because required names are absent, configure them and rerun the full runner; do not use the partial report as a pass.

Endpoint/container overrides include `BIRT_STANDARD_URL`, `BIRT_NAMED_DEV_URL`, `BIRT_PRODUCTION_URL`, `BIRT_LOCALE_URL`, `BIRT_AUTH_ROOT_URL`, `BIRT_AUTH_URL`, `BIRT_MYSQL_URL`, `BIRT_FIREBIRD_ROOT_URL`, and `BIRT_FIREBIRD_NAMED_URL`. The test fixtures and test service credentials are synthetic. Keep production services and the actual Nginx Proxy Manager outside the test network.

`prepare-release.ps1 4.25.0 -Build -Test` and `prepare-release.sh 4.25.0 --build --test` also build all four variants and run their startup smoke tests before this full runner. A smoke-only command such as `test-image` validates startup/health only and must never be described as full release validation or production readiness.
