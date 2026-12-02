# Standard BIRT 4.25.0

## Upstream artifact and platform

- Release page: <https://download.eclipse.org/birt/updates/release/4.25.0/index.html>
- Runtime archive: `birt-runtime-4.25.0-202609090532.zip` (regular runtime, not designer/OSGi)
- SHA-512: `f064d898edb2a8a2bcaabb11524d34feeaaa24ad3e8f2d83dde5a8af0d3ea9d92a777df48f19e08b213cece0beb63a5d820d9219e8f7a6463484e318cc128ff7`
- Runtime bytecode requires Java 21. The viewer includes Jakarta Servlet 6.1 and JSP 3.1 APIs; selected container is Tomcat 11.0.29 on a digest-pinned Temurin 21 / Ubuntu 24.04 image. This replaces the initially tested 11.0.13 base after Docker Scout identified critical/high CVEs; official Apache security advisories list fixes through the current 11.0.x patch line.

The ZIP remains unmodified. `prepare-version` extracts `WebViewerExample` to the ignored build tree used by the shared Dockerfile. Only container configuration is applied. The standard tag does not include application-specific JNDI drivers, the auth filter, or the custom font overlay.

## Build and run

```powershell
./scripts/build-image.ps1 4.25.0 -All
docker run --rm -p 8080:8080 -e BIRT_CONTEXT_PATH=ROOT -v "${PWD}/reports:/opt/birt/reports" viniciusalvess/birt-docker:4.25.0-standard-dev
```

For same-domain reverse proxy use `BIRT_CONTEXT_PATH=birt-reports` and preserve that prefix to Tomcat. The production tag reports HTTPS for URL generation behind a TLS-terminating proxy; it does not run Tomcat TLS. The `-dev` profile reports ordinary HTTP.

Supported standard tags: `4.25.0-standard`, `4.25.0-standard-dev`. The custom production tag is unsuffixed; see [custom 4.25.0](../custom/4.25.0/README.md).

## Executed validation

- All standard and custom profile Docker builds completed locally.
- Standard viewer versions and sample simple/chart reports were confirmed at 4.25.0.
- HTML, PDF, XLSX, and SpreadsheetML XLS outputs were content-validated. Chart PDF was 14 pages.
- Playwright validated ROOT HTTP and named context viewer operation, chart images, pagination, parameter and print dialogs, and context-prefixed assets.
- Production custom named context passed the same browser and export tests through an isolated TLS Nginx proxy without prefix stripping; the backend was recreated and dynamic Docker DNS recovered.
- Custom-image locale fixture in `pt_BR` rendered Portuguese accented text in browser, XLSX, and a visually inspected PDF page; timezone/date localization also appeared in the browser report.

All 14 full-suite validation categories pass for the local 4.25.0 image set. The release is ready for controlled staging evaluation; production use still requires LMS report authorization, cached-document ownership, and application-specific report validation. See [implementation progress](../docs/implementation-progress.md) and [security](../docs/security.md).
