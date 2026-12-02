# Architecture

## Acquisition and images

`scripts/download-runtime.py` discovers the exact regular Eclipse BIRT release, downloads atomically, verifies the published SHA-512 and writes metadata. ZIPs/extracted trees are local and ignored. `prepare-version` extracts the `WebViewerExample` into a clean, controlled build tree. The shared `4.25.0/Dockerfile` builds standard/custom and production/development profiles from that same tree. Standard receives only the runtime and container infrastructure. BuildKit mounts custom drivers, source and overlay read-only; custom copies these additions and compiles its Jakarta filter.

The BIRT 4.25.0 runtime is Java class version 65 and uses Jakarta Servlet 6.1/JSP APIs. The four images use the digest-pinned official `tomcat:11.0.29-jdk21-temurin-noble` base. Tomcat 11.0.13 was used for the first functional baseline; Docker Scout found critical/high CVEs in it, so the patched Tomcat 11.0.29 patch level was adopted and all functional release tests were rerun.

## Startup and contexts

The image stores an immutable `/opt/birt/template`. Startup validates `BIRT_CONTEXT_PATH`, safely copies the template into `/opt/birt/deploy/current`, applies namespace-aware web.xml settings, and writes a Tomcat `conf/Catalina/localhost/<context>.xml` descriptor. ROOT uses `ROOT.xml`; a named context uses `<segment>.xml`. Thus Tomcat and BIRT observe the real context path and viewer static/AJAX links are prefixed natively. No HTML rewriting or Nginx prefix removal is used.

The preferred report directory is `/opt/birt/reports`, independent of context. If a legacy ROOT bind mount exists at `/usr/local/tomcat/webapps/ROOT/report` and no explicit working folder is set, startup selects it. The runtime template is prepared separately so startup/restarts never move or overwrite mounted report files. Health check requests the context-aware, data-free `healthz.jsp`.

## JNDI and authentication

The custom startup generates the `jdbc/birtdbcontext` Tomcat DataSource from runtime `DB_*` values or compatible legacy `-Ddb.*` Java properties. The custom image includes Connector/J 8.4.0 and Jaybird 5.0.3.java11. The runtime descriptor is generated inside the container and contains credentials; use runtime secrets and restrict Docker access.

When `BIRT_USE_SESSION_ID=true` or legacy `-DuseSessionId=true`, a Jakarta Servlet filter validates the Laravel session and user/tenant claims with prepared SQL against the JNDI DB, then stores the validated principal in the server-side viewer session so later AJAX, pagination and exports work with the cookie. This covers BIRT routes centrally. The implementation authenticates and checks tenant membership. It does not enforce every report permission or add tenant predicates to SQL; caller controllers and reports must do that. If Laravel sessions live on a distinct `SESSION_CONNECTION`, current filter needs a matching datasource topology.

## Reverse proxy scheme

The production tag configures Tomcat to report `https`, secure and proxy port 443 for TLS termination. The development tag reports HTTP and does not force an HTTPS port. Neither config enables TLS in Tomcat. A local Nginx TLS proxy has been tested with the named context and preserved URI. Variable-based Docker DNS proxying recovered after backend recreation.
