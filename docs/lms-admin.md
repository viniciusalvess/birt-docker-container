# LMS Admin staging migration to BIRT 4.25.0

This is a staging-only runbook. The surrounding Laravel repositories, deployment files, databases and Nginx Proxy Manager were inspected read-only and were not changed or deployed by this task.

## Existing integration contract

`library/laravel/packages/data-persistence/app/Models/App/Report.php` generates `/frameset` and `/run` URLs. It uses Laravel `Session::getId()` as `__sid` and passes `__userid`, `__tenantid`, `__user_uuid`, and `__tenant_uuid` claims. Keep these existing values and URL generation. `/run` is used for downloads as well as viewer endpoint work, so authentication is enforced across the web application rather than only the frameset JSP.

The current `deployment/apps/lms-admin/alpine/franken/compose.yaml` uses `-DuseSessionId=true`, `jdbc/birtdbcontext` and the legacy `-Ddb.*` connection properties. The custom 4.25.0 image accepts that property contract and also accepts `BIRT_USE_SESSION_ID=true` plus `DB_*` settings. Do not change the Laravel apps in this migration.

## Compose change

Back up the current named report volume and record a file checksum inventory first. Change only the report service image/context/mount; preserve network, restart and the existing database connection values. Example:

```yaml
services:
  franken-reports:
    image: viniciusalvess/birt-docker:4.25.0
    container_name: lms-admin-franken-reports
    environment:
      BIRT_CONTEXT_PATH: birt-reports
      BIRT_USE_SESSION_ID: "true"
      BIRT_VIEWER_LOCALE: pt_BR
      TZ: America/Sao_Paulo
      # Set lifetime to the Laravel session lifetime in seconds; default here is 120 minutes.
      JAVA_OPTS: "-Dbirt.session.lifetime.seconds=7200"
      # Or retain the already deployed -Ddb.* Java properties in JAVA_OPTS.
      # Do not place production credentials in the Compose file or build args.
    env_file:
      - .env.birt
    volumes:
      - franken_birt_reports:/usr/local/tomcat/webapps/ROOT/report
    expose:
      - "8080"
    restart: unless-stopped
    networks:
      - vinsystems-network

volumes:
  franken_birt_reports:
    external: true

networks:
  vinsystems-network:
    external: true
```

Configure `.env.birt` using the values from the existing secret store, not this repository. Supported datasource environment variables are `DB_SERVER`, `DB_PORT`, `DB_USERNAME`, `DB_PASSWORD`, `DB_DATABASE`, `DB_JNDI_NAME=jdbc/birtdbcontext`, `DB_DRIVERCLASS`, and `DB_TYPE=mysql`. Alternatively retain existing `-Ddb.server`, `-Ddb.port`, `-Ddb.username`, `-Ddb.password`, `-Ddb.database`, `-Ddb.jndiname`, `-Ddb.driverclass`, and `-Ddb.type` settings. Never echo credentials into logs or commit `.env.birt`.

### Report deployment script and volume

The custom image's default working folder remains `/usr/local/tomcat/webapps/ROOT/report` for ROOT and named contexts. Keep the current Jenkins/report seeding source and existing volume; if its contents are already presented to the report container at that path, no deployment-script change is needed. The legacy path is deliberately independent from `BIRT_CONTEXT_PATH`. For a future migration to `/opt/birt/reports`, set `BIRT_REPORT_DIR=/opt/birt/reports` and change only the container-side mount destination after validating the existing volume; no report copy or move is needed. The `deployment/apps/lms-admin/alpine/franken/scripts/seed-reports.sh` behavior should remain copy-if-needed and must not force-overwrite an existing volume. Back up and compare checksums before any mount-path migration.

### Health check

The image's built-in health check follows `BIRT_CONTEXT_PATH` and probes `/healthz.jsp`. With this Compose health check, do not replace it with a root-only route:

```yaml
healthcheck:
  test: ["CMD", "python3", "-c", "import os,urllib.request; p=os.environ.get('BIRT_CONTEXT_PATH','ROOT'); p='' if p in ('ROOT','/') else '/'+p.strip('/'); urllib.request.urlopen('http://127.0.0.1:8080'+p+'/healthz.jsp',timeout=4)"]
  interval: 30s
  timeout: 5s
  retries: 5
  start_period: 60s
```

## Authentication and tenant policy

Keep authentication enabled (`BIRT_USE_SESSION_ID=true` or the existing `-DuseSessionId=true`). The filter validates Laravel session id, last-activity age, authenticated user, tenant identity/UUID and active membership using parameterized SQL against `jdbc/birtdbcontext`. The default session lifetime is 7200 seconds; configure `-Dbirt.session.lifetime.seconds` to match `config/session.php` and enforce `60..604800` seconds.

**Required staging topology check:** LMS may set Laravel `SESSION_CONNECTION` to a database different from the report datasource. The filter currently queries sessions and user/tenant tables from `jdbc/birtdbcontext`, so confirm that datasource can read the authoritative session/user/tenant tables before enabling auth. If the session store is separate, this image is not yet configured for that topology; do not work around it by disabling authentication. Firebird session auth has not been established for the Laravel contract.

The filter authenticates identity and checks tenant membership. It does not decide whether a user may execute each report or enforce that every report query is tenant-scoped. Review controller permissions, report parameter handling, report SQL and least-privilege DB grants. Confirm BIRT cached document IDs cannot be reused across users; this ownership property remains a staging security test. The inspected `users-list.rptdesign` has a tenant UUID predicate but also an encoded design-time password, a development JDBC URL and external logo URL. Do not execute that original file. Scrub a staging copy and use synthetic/approved data; review certificates, charts, libraries, templates and scripts likewise.

## Nginx Proxy Manager and dynamic Docker DNS

Set the BIRT service and public location to the same context. In Nginx Proxy Manager create a Custom Location:

```text
Location: /birt-reports
Scheme: http
Forward Hostname / IP: lms-admin-franken-reports
Forward Port: 8080
```

Attach NPM and BIRT to the same private Docker network. Forward `/birt-reports/` unchanged. Remove the old `/birt-reports` prefix-stripping rewrite and any separate root `/webcontent/` location. Tomcat now natively serves that path context, so BIRT derives asset, AJAX, run and export URLs from the correct context path. Keep HTTPS termination at NPM; the production image tells Tomcat the external scheme is HTTPS without enabling TLS in the container.

Native BIRT context support and Docker dynamic DNS are separate concerns. To tolerate recreated container IPs in custom Nginx configuration, use Docker's embedded resolver and a variable-based upstream:

```nginx
location = /birt-reports { return 302 /birt-reports/; }
location ^~ /birt-reports/ {
    resolver 127.0.0.11 valid=10s ipv6=off;
    set $birt_backend lms-admin-franken-reports:8080;
    proxy_pass http://$birt_backend;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_connect_timeout 60s;
    proxy_send_timeout 300s;
    proxy_read_timeout 300s;
}
```

Only trust forwarded headers from the private NPM network. Dynamic DNS recovers when the backend IP changes; named context support does not itself refresh DNS.

## Cloudflare cache

Create a bypass rule for authenticated/dynamic BIRT paths: `/birt-reports/frameset*`, `/run*`, `/preview*`, `/parameter*`, `/__*`, `/document*`, `/download*`, export and AJAX endpoints. Set private/no-store semantics for personalized report output. Cache only public viewer static assets if desired; never cache reports, generated documents, images tied to a report session, connection profiles or report designs. Verify actual response headers at the edge during staging.

## Staging checklist

1. Back up report volume, capture file hashes, note current image tag and proxy configuration. Keep old 4.17.0 image available for rollback.
2. Confirm Laravel session DB topology and configured expiry match the datasource and `birt.session.lifetime.seconds`. Use only authorized staging credentials.
3. Start the new image with the existing `/usr/local/tomcat/webapps/ROOT/report` volume destination, named `birt-reports` context, auth enabled and existing `jdbc/birtdbcontext` JNDI settings. Do not set `BIRT_REPORT_DIR` unless intentionally choosing another directory. Check context-aware health.
4. Update staging NPM to forward `/birt-reports/` without prefix stripping or a separate webcontent route. Confirm certificate/forwarded-scheme behavior and no mixed content.
5. Confirm existing LMS URLs still include `__sid`, `__userid`, `__tenantid`, `__user_uuid`, `__tenant_uuid`; test expired/invalid sessions and confirm no token appears in logs.
6. Seed reports without force-overwrite. Verify the report volume hashes remain intact and assets, templates, libraries and relative resources resolve.
7. Exercise representative LMS reports, certificates, parameter dialogs, pagination, charts, print, PDF and XLS/XLSX downloads using staging users across at least two tenants. Confirm denied reports and data rows remain denied across tenants.
8. Verify Cloudflare bypass/cache headers for user-specific paths and inspect browser console/network requests for root-level asset escapes.
9. Check NPM recovery after recreating the BIRT container if variable-based DNS config is used.
10. Record tested application/report versions and remaining issues. Do not call production-ready from synthetic tests alone.

## Rollback

Stop only the staging BIRT service, restore the prior 4.17.0 image/tag, ROOT context and its original proxy routing. Keep the report volume untouched; do not re-seed or overwrite it during rollback. Restore the previous NPM rewrite configuration only as needed for the old ROOT deployment. Recheck the prior health URL and a representative report. Never retag or overwrite an existing image.
