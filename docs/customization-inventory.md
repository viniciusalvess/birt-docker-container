# Customization inventory

Inventory reviewed from the actual 4.17.0 tree. Legacy 4.14.0 and 4.17.0 trees have been moved intact under `custom/`; no extracted runtime files have been rewritten.

| Customization | Purpose and files | Still needed / dependencies | 4.25.0 compatibility and automated path | Tests |
|---|---|---|---|---|
| JNDI datasource | `dependencies/tomcat/conf/context.xml`, `dependencies/birt/WEB-INF/web.xml`; `jdbc/birtdbcontext`, JVM `db.*` properties | Needed for existing reports. MySQL Connector/J and Jaybird drivers are bundled in 4.17.0; verify each against chosen runtime before reuse. | Generate Tomcat datasource context and web resource-ref from templates; never copy old XML. MySQL/Firebird supported by old code. | JNDI lookup, synthetic query, invalid credentials/unavailable DB. |
| Report working folder | `dependencies/birt/WEB-INF/web.xml`; `/usr/local/tomcat/webapps/ROOT/report` | Needed. Viewer has `WORKING_FOLDER_ACCESS_ONLY=true`. | Custom images default to the legacy absolute path for all contexts. `BIRT_REPORT_DIR` and legacy `BIRT_VIEWER_WORKING_FOLDER` optionally override it. Standard image default remains `/opt/birt/reports`. | Targeted named-context request rendered a mounted report by filename and verified the generated web.xml setting. |
| Session gate | `FramesetFragment.jsp` | Required application contract `__sid`, `-DuseSessionId=true`; legacy JSP interpolated SID into SQL and did not protect every endpoint. | Replaced by Jakarta `SessionAuthorizationFilter`, parameterized Laravel session/user/tenant queries, and server-side viewer session for subsequent calls. No legacy JSP copied. | ROOT/named tests for valid, missing, invalid, expired, injection, duplicate/mismatched claims, DB outage and direct `/run` PDF. Report-level permissions remain caller/report responsibility. |
| Diagnostic page | `dependencies/birt/test.jsp` | Old page exposed DB details/data and was not safe as public diagnostics. | Not copied. The container exposes only minimal context-aware `/healthz.jsp`, returning `ok`; no rows, credentials or datasource diagnostic. | Full suite checks health path; old test.jsp absent. |
| HTTPS flag | `server.xml` vs `server-dev.xml` in 4.17.0 | Production connector `scheme=https secure=true` controls request scheme; it does not enable Tomcat TLS. Development uses HTTP. Legacy viewer included CSP upgrade meta tag. | Shared Dockerfile/profile config emits production connector scheme/secure/proxyPort settings or dev HTTP. No old JSP/CSP copied; native context path handles asset URLs and TLS proxy supplies forwarded proto. Restrict direct access and trust proxy headers only at the network boundary. | Production TLS Nginx named context, dev HTTP, viewer assets/AJAX/exports and cookie path validated. |
| Locale/fonts | `JAVA_OPTS` locale properties; font assets and `fontsConfig.xml` | Needed for en_US/pt_BR; font and localization JARs require compatibility review. | Preserve JVM locale options and explicitly select verified fonts/dependencies. | accented text, date/number/currency, PDF glyphs. |
| Container startup | `vin-run-container.sh`, Dockerfile | Copying `report_default` on each boot can overwrite mounted paths; root execution and shell CMD are legacy concerns. | Idempotent entrypoint, no copying into caller mount; exec Tomcat for signals. Parameterize context deploy at startup. | restart with mounted reports, SIGTERM, health check. |

Infrastructure-only items: base image, Tomcat config, ports, startup, volumes and health checks. Upstream BIRT features: viewer, report engine, exporters and report resource access controls. Application-specific items: database schema/session/tenant authorization and report designs.

## HTTPS tag behavior evidence

`deploy-dockerhub.sh` builds/pushes the unsuffixed tag; `deploy-dockerhub-dev.sh` builds/pushes `-dev`. In 4.17.0, production Dockerfile copies `server.xml`; development Dockerfile/build convention relies on `server-dev.xml` in the Dockerfile selection (verify legacy README/build context). The production connector marks inbound requests secure HTTPS even when Tomcat itself is plain HTTP. This affects URL/scheme generation; it is not TLS termination. The JSP CSP directive upgrades insecure requests. Existing configuration needs modernization because unconditional secure scheme can misrepresent direct HTTP and arbitrary forwarded headers must not be trusted.

## Validation status

## 4.25.0 migration evidence (2026-12-02)

- Runtime JNDI, web resource-ref and working folder are generated at container startup. MySQL Connector/J 8.4.0 and Jaybird 5.0.3.java11 are pinned and checksummed.
- The custom legacy report mount is the default regardless of context. Tomcat's custom Host appBase is isolated from `webapps/ROOT`, allowing engine access without deploying the mounted directory as a separate public app. `/opt/birt/reports` is an opt-in override.
- `custom.https.scheme` is generated from shared connector config: production sets `scheme=https secure=true proxyPort=443`; development reports HTTP and omits proxyPort. Both work with ROOT/named native contexts.
- `custom.session.auth` is implemented as a Jakarta filter, not by copying the old JSP. Actual Laravel session, user, tenant, and membership columns were found read-only in the broader workspace. Prepared SQL and server-side viewer sessions pass synthetic MySQL tests. Tenant row authorization remains report/caller responsibility.
- Portuguese sample initially showed question marks because Windows PowerShell converted the test fixture source to the active code page. The fixture is now generated from UTF-8 Python source; browser, XLSX and visually rendered PDF all preserve accented Portuguese text. No PDF config override is retained.
- `test.jsp` was not copied. A minimal `healthz.jsp` is used for context-aware container health only; no DB content is exposed.
- Fresh full validation passed 14/14 categories for both PowerShell and Git Bash. Report content/export, database JNDI, browser, proxy, locale, auth, mounts and image separation results are in `docs/implementation-progress.md` and `docs/release-validation-4.25.0.json`.
