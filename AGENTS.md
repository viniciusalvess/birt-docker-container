# Instructions for future BIRT release work

For a request such as “Prepare BIRT version X.Y.Z following AGENTS.md. Download and verify the official runtime, create the standard and custom versions, build all four Docker image variants, execute the complete validation suite, and document the results. Do not publish”, execute the documented workflow through validation. Do not stop at investigation/scaffolding, and do not publish.

## Repository rules

- Root `X.Y.Z/` is the standard release. `custom/X.Y.Z/` holds only versioned custom overlays, source and dependencies. Never mutate the official runtime ZIP or maintain a second customized archive.
- Preserve prior versions and tags. Keep large runtime archives/extracted trees ignored. Update `release.json`, customization inventory, version READMEs, progress and structured validation output.
- Standard images may contain runtime/container infrastructure only; keep custom JDBC, auth filter and application overlays out of them.
- Never deploy, access production data, or publish/update `latest` unless the user explicitly authorizes publishing. Publishing requires a dry run and a separate explicit authorization.

## Release preparation

1. Discover the exact regular BIRT runtime ZIP and published checksum from the official version-specific Eclipse release page. Never infer a build id from today's date or substitute another version. Run `download-runtime` and `verify-runtime`; reuse only an archive that passes checksum validation.
2. Inspect release notes, ZIP layout, manifests and bytecode versions. Check the highest class-file version, `javax.servlet` versus `jakarta.servlet`, Servlet/JSP API levels, and viewer deployment descriptors. Select a supported Java/Tomcat combination from this evidence. For 4.25.0, class-file 65 requires Java 21 and the viewer requires Jakarta Servlet 6.1/JSP 3.1, so use Tomcat 11. Check current upstream compatibility/security advisories and rescan; don't blindly carry forward a patch release.
3. Record runtime name/URL/SHA-512/source, Java/Tomcat versions and immutable base image digest in the release manifest. Verify dependency URLs, licenses, versions and cryptographic hashes.
4. Prepare the standard and custom variants from the exact same verified runtime using `prepare-version`. Keep the standard distribution isolated from custom transformations. Review all manifest entries before building.
5. Apply customizations through version-aware overlays, namespace-aware XML transforms or source patches with explicit preconditions and postconditions. Required missing files, changed structures, incompatible APIs, checksum failures, compilation failures or missing dependencies must stop with nonzero status and an actionable message. Never silently skip a customization or copy an entire legacy JSP/XML file.
6. Preserve native Tomcat context descriptor deployment and the immutable app template. Validate `BIRT_CONTEXT_PATH=ROOT` and a safe named segment. Do not rename/delete mounted report directories. Prefer `/opt/birt/reports`; keep the verified legacy ROOT mount fallback.
7. Build all four tags from the shared Dockerfile: custom production `VERSION`, custom development `VERSION-dev`, standard production `VERSION-standard`, standard development `VERSION-standard-dev`. Profiles differ in reported URL scheme (`scheme=https secure=true` versus ordinary HTTP), not TLS inside Tomcat. Record labels/image IDs.
8. Run every category in `docs/testing.md` with isolated databases, synthetic data, browser and Nginx. Also run `python tests/custom_root_mount_validation.py` to content-check the custom image's legacy ROOT mount across restart and `python tests/context_validation.py VERSION` to check path rejection on every profile. Assert actual report content/export formats; HTTP 200 alone is not a report pass. The full validation command must exit nonzero for any required failure. Smoke-only success is never production readiness.
9. Review security boundaries and existing sanitized reports; update progress and `docs/release-validation-<version>.json` with exact results, failures/skips, image IDs, provenance, scan findings, limitations and staging/production readiness. Distinguish verified behavior from assumptions.
10. Validate actual caller integration in staging before production. Provide migration and rollback steps; do not overwrite mounted report files.
11. Run the mocked publishing tests and publishing dry-run; verify all local tags/metadata. Only publish after explicit authorization. Scripts accept only a definite missing-manifest response as a vacant tag; auth/network/rate-limit/registry errors fail closed. See `docs/publishing.md`. Never update `latest` implicitly.

## Commands

Windows PowerShell:

```powershell
./scripts/prepare-release.ps1 X.Y.Z -Build -Test
./scripts/full-validation.ps1 X.Y.Z
./scripts/publish-image.ps1 X.Y.Z -All -DryRun
python -m unittest discover -s tests -p test_publish_scripts.py -v
```

Git Bash/Linux:

```bash
./scripts/prepare-release.sh X.Y.Z --build --test
./scripts/full-validation.sh X.Y.Z
./scripts/publish-image.sh X.Y.Z --all --dry-run
python -m unittest discover -s tests -p test_publish_scripts.py -v
```

On Windows, use Git Bash (`C:\Program Files\Git\bin\bash.exe`) for `.sh` commands; `C:\Windows\System32\bash.exe` may be only a WSL launcher and is not a substitute when WSL is unavailable. Install Python dependencies and Chromium as in `docs/testing.md`, and start the documented disposable MySQL, Firebird, BIRT, and Nginx test services. Supply test container names/passwords only in process environment; never commit them or print them.

## 4.25.0 lessons and compatibility constraints

- Java class-file compatibility and Jakarta/Tomcat compatibility must be inspected from each actual runtime.
- SHA-512 must match the official checksum sidecar; atomic downloads and safe extraction are required.
- Native context prefixes fix BIRT's absolute viewer URLs; do not introduce HTML rewriting or proxy prefix stripping.
- JNDI name `jdbc/birtdbcontext`, legacy `-Ddb.*`, `-DuseSessionId=true`, request identity parameters, locale, ROOT behavior and image tags are compatibility contracts.
- MySQL and Firebird drivers must be selected/pinned and tested against the chosen JDK/Tomcat. The 4.25.0 synthetic fixtures use actual typed records; keep report assertions content-based.
- The 4.25.0 viewer report-export API is `/run` with `__format=pdf|xls|xlsx`; confirm upstream endpoint behavior rather than trusting old test URLs.
- Browser tests must check rendered content, context-prefixed assets, charts, pagination, parameters, print UI, console and network failures. Proxy tests must preserve context and exercise TLS termination plus Docker DNS behavior.
- Portuguese tests need UTF-8 report sources, locale/timezone settings and glyph-capable fonts. Verify PDF rendering, not just metadata.
- Session auth authenticates and checks tenant membership against Laravel-shaped session/user tables. It does not authorize each report or enforce row-level tenant filters. Verify real session DB topology, cached document ownership and report authorization in staging.

## Security and reporting expectations

- Keep DB credentials and session tokens out of Docker build args, image labels, logs and repository files. Restrict proxy headers to trusted proxies; prevent caching of user-specific output.
- Keep report designs, profiles and source files inaccessible from static paths. Use least-privilege DB accounts and inspect existing report designs for encoded credentials, development JDBC URLs and external assets.
- Preserve known limitations in the report. A clean synthetic suite is not proof of production readiness. Never claim a test, customization or compatibility behavior passed unless it was executed for the current release.
