# Security and authentication

## Existing Laravel contract

Read-only inspection found `library/laravel/packages/data-persistence/app/Models/App/Report.php` creates BIRT `/run` and `/frameset` URLs with Laravel `Session::getId()` as `__sid` and user/tenant claims `__userid`, `__tenantid`, `__user_uuid`, `__tenant_uuid`. The Laravel session migration has string primary key `sessions.id`, nullable `user_id`, and `last_activity` as Unix epoch seconds. Active user/tenant relationships use the users/`users_tenants` tables. LMS Admin's session lifetime defaults to 120 minutes. Its `SESSION_CONNECTION` can select a separate database; confirm actual topology before enabling the BIRT filter.

The caller's report model/service generates download requests through `/run`, so guarding only `FramesetFragment.jsp` would not protect report output. A valid session authenticates identity; it does not establish permission for every report or row. The related application documentation also warns that URL parameters are untrusted and report SQL may omit tenant predicates.

## 4.25.0 filter behavior

`custom/4.25.0/src/com/viniciusalvess/birt/SessionAuthorizationFilter.java` is a Jakarta Servlet filter enabled with `BIRT_USE_SESSION_ID=true` or legacy `-DuseSessionId=true`. It validates session ID, expiry cutoff, user/tenant IDs and UUID hashes, deleted/inactive state and active membership using a `PreparedStatement` and JNDI `jdbc/birtdbcontext`. Duplicate security parameters are rejected. URL-decoded values are validated, preserving ordinary encoded `__sid` compatibility.

After initial validation, the filter keeps the principal in a server-side Tomcat `HttpSession`; subsequent AJAX, pagination, `/run`, exports and viewer document/image requests can use the session cookie without repeating `__sid`. Present identity claims must match the principal. The authoritative database session is revalidated at most every ten seconds. Missing, invalid, expired, mismatched or duplicate claims and datasource failures fail closed with 401. `/healthz.jsp` is the only unauthenticated route and returns minimal `ok`. Access logs omit query strings, preventing `__sid` URL logging. Synthetic ROOT and named-context tests cover invalid/expired/injected/duplicated/mismatched claims, continuation, direct PDF execution, unauthenticated second client, and unreachable auth DB.

## Boundaries and remaining requirements

- **Authentication:** verified for the synthetic Laravel-shaped schema against the configured JNDI datasource.
- **Identity/membership:** filter validates database user/tenant identity and mapping, rather than trusting URL claims alone.
- **Report-level authorization:** not implemented by this filter. Laravel controller permissions, report SQL predicates and database grants must decide which reports/data are available. Use least-privilege DB accounts.
- **Session datasource:** filter currently queries `jdbc/birtdbcontext`. If Laravel `SESSION_CONNECTION` uses a different database, stage requires datasource integration that can query the authoritative session schema. Do not disable auth as a workaround.
- **Firebird session store:** no evidence established that a Firebird deployment uses the same Laravel table contract. Do not enable the filter for that caller until schema/identity behavior is verified.
- **Cached document ownership:** requests are session-gated, but tests do not prove each BIRT cached document identifier is bound to its owner/report authorization scope. Cross-user cached output reuse is a required staging security check.
- **Report mount exposure:** custom images mount the backward-compatible default at `/usr/local/tomcat/webapps/ROOT/report`, which is physically under Tomcat's standard webapps tree. Runtime Tomcat configuration sets Host `appBase` to `/opt/birt/isolated-appbase`, disables autoDeploy, and deploys only the context descriptor whose docBase is `/opt/birt/deploy/current`. Therefore the mounted `webapps/ROOT` directory is not discovered as an application; the BIRT engine still reads its report files using `BIRT_VIEWER_WORKING_FOLDER`. Test direct design, connection-profile and resource URLs after every Tomcat upgrade. `BIRT_REPORT_DIR=/opt/birt/reports` is an optional location outside webapps.
- **Existing report files:** a read-only inspected design has an encoded design-time password and development JDBC URL, plus an external logo. Scrub report designs/connection profiles and verify relative assets before staging. Static direct access to the synthetic `.rptdesign` paths returned 404 in standard, custom and proxy checks.

## Runtime and proxy security

Keep credentials in a secret store/runtime env, never build args, labels, Git, or diagnostic output. Docker daemon access remains privileged because Tomcat context descriptors hold datasource settings. Keep BIRT on a private Docker network. Trust forwarded headers only from the configured reverse proxy. Set Cloudflare/Nginx cache bypass and `private, no-store` behavior for viewer, report, document, image and export responses. Cache only intentionally public static viewer resources. Do not mount secrets, connection profiles or private source files under unrestricted web roots. Health output must remain minimal.

## Image vulnerability scan

Docker Scout 1.16.1 quickview scanned the four current local image IDs on 2026-12-02. Each image had 0 critical, 0 high, 49 medium and 5 low package findings. The first Tomcat 11.0.13 baseline had 3 critical and 7 high; the images now use the immutable official Tomcat 11.0.29 Temurin 21 / Ubuntu 24.04 digest recorded in `4.25.0/release.json`. No unrelated dependency upgrades were made. Review the medium/low findings and rescan before production; scanner data is time-sensitive and does not itself prove safety.

## Readiness

The isolated synthetic authentication, injection and endpoint tests pass. Production readiness still requires actual LMS staging validation of session database topology, session expiration, tenant membership, report permissions and cached document ownership. See [LMS Admin staging](lms-admin.md) and the current [release report](release-validation-4.25.0.json).
