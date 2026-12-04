# BIRT 4.25.0 custom image

The custom image is built from the same clean extracted runtime as the standard image. Its build-only overlays add the MySQL and Firebird JDBC drivers and the Jakarta session authorization filter. Runtime startup generates the Tomcat JNDI resource and native context descriptor; the upstream archive remains unchanged.

## Tags and build

```powershell
./scripts/build-image.ps1 4.25.0 -All
```

- `viniciusalvess/birt-docker:4.25.0`: custom production scheme profile.
- `viniciusalvess/birt-docker:4.25.0-dev`: custom development HTTP profile.

The tags are local build results only. Publishing is separate. Standard tags are documented in [4.25.0](../../4.25.0/README.md).

## Runtime configuration

Set database settings with `DB_SERVER`, `DB_PORT`, `DB_USERNAME`, `DB_PASSWORD`, `DB_DATABASE`, `DB_JNDI_NAME`, `DB_DRIVERCLASS`, and `DB_TYPE` (`mysql` or `firebirdsql`). Legacy Java properties (`-Ddb.server`, `-Ddb.port`, `-Ddb.username`, `-Ddb.password`, `-Ddb.database`, `-Ddb.jndiname`, `-Ddb.driverclass`, `-Ddb.type`) are also parsed. The default JNDI name remains `jdbc/birtdbcontext`.

The default report directory for every context (including omitted `BIRT_CONTEXT_PATH`) is `/usr/local/tomcat/webapps/ROOT/report`, preserving existing volume mappings and report deployment jobs. `BIRT_REPORT_DIR=/opt/birt/reports` is an optional override; the existing `BIRT_VIEWER_WORKING_FOLDER` environment variable remains a compatible alias, with `BIRT_REPORT_DIR` taking precedence. The resolved absolute directory is written to the deployed application's `BIRT_VIEWER_WORKING_FOLDER` web.xml parameter. The runtime template and Tomcat Host appBase are separate from mounted report content, so startup/restarts do not replace files and Tomcat does not auto-deploy the legacy mount as a public application.

The production tag sets the Tomcat connector's reported scheme to HTTPS and `secure=true` for TLS-terminating reverse proxies; it does not enable TLS inside Tomcat. The `-dev` tag reports HTTP. Both profiles support `BIRT_CONTEXT_PATH=ROOT` or a safe single named segment such as `birt-reports`.

For `__locale=pt_BR`, the custom image supplies Brazilian Portuguese viewer toolbar labels and the text used by the Run Report, Export Data, Export Report, and Print dialogs, including page navigation. BIRT 4.25.0 does not include a `pt_BR` viewer message bundle, so these strings otherwise fall back to English even though the report locale is set. Any viewer message outside this translated set continues to use BIRT's normal fallback.

## Authentication

Set `BIRT_USE_SESSION_ID=true` or pass legacy `-DuseSessionId=true` to enable the Jakarta filter. It validates the existing Laravel `__sid`, user/tenant id and UUID contract against the configured `jdbc/birtdbcontext`, and carries the validated identity in a server-side Tomcat session for subsequent viewer calls. It fails closed on missing/expired sessions, mismatched identity claims or DB errors. See [security](../../docs/security.md) and [auth integration](../../docs/testing.md).

Authentication alone does not authorize every report or scope rows by tenant. Report-controller permissions and tenant-safe report SQL remain required. Do not enable the filter against a Firebird DB until the deployed session schema is verified. Synthetic MySQL auth and outage tests pass; actual LMS staging verification remains required.

## Validation status

Validated in the final 2026-12-02 run: the full suite passed 14/14 categories, including HTML, PDF, XLSX and XLS content; ROOT/named browser rendering and context assets; HTTPS proxying; synthetic MySQL and Firebird JNDI reports; authentication and DB outage; Portuguese accents in browser/XLSX/rendered PDF; report mounts and restart. The image is **ready for staging with limitations**, not production-ready: report-level authorization, actual LMS staging compatibility and cached-document ownership need verification.
