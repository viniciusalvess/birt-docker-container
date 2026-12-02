# Preparing a BIRT upgrade

This workflow creates standard and custom images from one official runtime archive. For the 4.25.0 implementation, commands ran on Windows Docker Desktop using PowerShell and Git Bash. Run the full content/browser/database suite; startup smoke tests alone do not validate a release.

## Release checklist

1. **Identify the official release.** Open the version-specific Eclipse BIRT release page. Discover the regular runtime archive, build identifier, redirect/final URL and official checksum sidecar. Do not guess the build id or use a designer/OSGi artifact in place of the runtime.
2. **Review upstream changes.** Read release notes/migration notes and inspect archive layout, manifests, class-file versions, Servlet/JSP APIs, `javax`/`jakarta` namespace, sample reports, viewer servlets and endpoint behavior. In particular, verify compatibility with the Java/Tomcat/JSP line from actual files and upstream documentation.
3. **Choose the platform.** Select a supported Java LTS and Servlet container version. Pin an immutable official base digest. Review current security advisories and scan the resulting image; don't reuse an obsolete Tomcat patch just because an older BIRT image used it.
4. **Download and verify.** `download-runtime` uses safe temporary/atomic downloads, obtains the published checksum, verifies SHA-512 and records `release.json`. If an archive exists, reuse it only after re-verification. A checksum mismatch or unavailable requested version is fatal; never substitute another release silently.
5. **Prepare clean standard inputs.** Extract to the controlled ignored build directory. Verify expected runtime files and version metadata. Preserve the original ZIP unchanged. Keep root `X.Y.Z/` standard and `custom/X.Y.Z/` as overlays only.
6. **Prepare custom inputs.** Run the customization manifest against the new tree. Resolve every required precondition, version-specific transform and dependency. Required missing files, XML nodes, API compatibility or postconditions must stop the build. Review JNDI, driver, working-folder, context, locale, reverse-proxy and auth modifications; never paste legacy JSP/XML wholesale.
7. **Build all four image profiles.** Tags are `X.Y.Z` (custom production), `X.Y.Z-dev` (custom development), `X.Y.Z-standard` and `X.Y.Z-standard-dev`. One shared Dockerfile/runtime is used; production reports HTTPS/secure URL scheme behind TLS termination and development reports ordinary HTTP. The profile does not enable TLS inside Tomcat.
8. **Run test levels.** Run image smoke, content-validated simple/chart HTML/PDF/XLS/XLSX tests, MySQL and Firebird JNDI synthetic report tests, ROOT/named report-mount restart tests, `python tests/custom_root_mount_validation.py` for custom ROOT legacy mount behavior, `python tests/context_validation.py X.Y.Z` for unsafe paths across all tags, Playwright viewer tests, Portuguese text/PDF tests, auth cases, HTTPS Nginx proxy and Docker DNS recreation, image separation/metadata/security checks. Use `docs/testing.md` for service prerequisites and environment variables. Do not accept HTTP 200 without validating the returned report content and format.
9. **Review security and compatibility.** Scan dependencies and images; inspect current application report designs using sanitized copies. Check authentication, duplicate parameters, SQL injection, tenant/user binding, session expiry, DB outage, endpoint coverage, caching and static report paths. Authentication is not report-level authorization. Test cached BIRT document ownership and app-specific row predicates in staging.
10. **Generate the release record.** Save current machine output and update `docs/release-validation-X.Y.Z.json`, version READMEs, customization inventory, implementation progress and known limitations. Record total top-level categories passed/failed/skipped, date/command, image IDs/metadata, runtime digest and actual security scan. Separate verified results from assumptions.
11. **Validate application integration.** Use a controlled staging environment, synthetic or approved data, a backed-up report volume and review of proxy/CDN cache rules. The named Tomcat context must be preserved end-to-end; no prefix strip, `/webcontent/` special route or HTML rewriting should be required.
12. **Prepare rollback.** Keep the prior immutable image tag and report volume unchanged. Roll back by restoring the old image/configuration and its original ROOT/proxy behavior. Never overwrite production report files during preparation.
13. **Prepare tags and publishing.** Inspect all four local image labels and IDs. Run the mocked tests and publishing dry run. Publishing remains a separate step requiring explicit authorization; only explicit missing-manifest responses count as absent tags. Authentication, network, rate-limit, and other registry errors stop publishing. See [publishing](publishing.md). The script rejects pre-existing remote tags and never updates `latest`.

## Commands

Windows PowerShell:

```powershell
./scripts/prepare-release.ps1 X.Y.Z -Build -Test
./scripts/full-validation.ps1 X.Y.Z
./scripts/publish-image.ps1 X.Y.Z -All -DryRun
```

Git Bash/Linux/macOS:

```bash
./scripts/prepare-release.sh X.Y.Z --build --test
./scripts/full-validation.sh X.Y.Z
./scripts/publish-image.sh X.Y.Z --all --dry-run
```

The full-validation runner expects disposable test containers for the exact named MySQL/Firebird databases, BIRT contexts and test network described in `docs/testing.md`. It writes `testdata/release-validation-latest.json` and exits nonzero if any required category fails or a required service is missing. The prepare-release command also runs four startup smoke checks; these are not a substitute for the full suite.

## Troubleshooting

- **Checksum/download error:** remove only the incomplete `.part` file, retry the exact release URL/mirror, and re-verify against the official sidecar. Do not bypass verification.
- **Archive structure changed:** stop; compare upstream WAR/ZIP contents and add a version-specific extractor mapping with explicit tests. Do not search/replace blindly.
- **Class version / servlet namespace mismatch:** inspect bytecode major version and the runtime's API descriptors; select supported Java/Tomcat or stop for review. Java class-file 65 requires Java 21; Jakarta Servlet 6.1 requires a Jakarta-capable container such as Tomcat 11.
- **Customization precondition failed:** report the missing path/XML element/API and affected customization ID. Review upstream source and create a version-specific transform; never mark it optional just to finish a build.
- **Viewer loads without assets:** inspect the actual browser request URLs and `request.getContextPath()`. Confirm native Tomcat context descriptor and prefix-preserving proxy. Do not mask it with response rewriting.
- **Export test returns HTML:** inspect the viewer endpoint, `__format`, parameters and response content. BIRT 4.25.0 report execution uses `/run` plus `__format`; validate PDF signature/pages or XLS/XLSX structure and expected values.
- **MySQL/Firebird test fails:** inspect only synthetic fixture grants, database health and JNDI config. Use actual typed tables/columns and a fixture row satisfying the sample report filter. Never connect the test suite to a production database.
- **Authentication fails closed:** check JNDI schema topology, `SESSION_CONNECTION`, timestamp units/expiry, user/tenant mapping, and the sanitized synthetic schema. Never disable auth merely to make a test pass.
- **Browser/proxy errors:** save console/network output and screenshots. Confirm `/birt-reports/` is forwarded unchanged, only trusted proxy headers are used, and Docker DNS resolver caching is configured independently of BIRT context path.

## BIRT 4.25.0 reference

The verified runtime contains Java class-file 65 and Jakarta Servlet 6.1/JSP 3.1. Selected image uses Java 21 and digest-pinned Tomcat 11.0.29. Portuguese PDF needs UTF-8 report text and installed glyph fonts; the test suite checks a rendered page. Current 4.25.0 Scout result was 0 critical/high and 49 medium/5 low findings per image on 2026-12-02; rescan and triage before production.
