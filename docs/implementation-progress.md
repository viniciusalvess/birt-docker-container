# BIRT 4.25.0 implementation and final validation

Updated 2026-12-02 after fresh PowerShell and Git Bash full-suite runs. All integration tests used disposable Docker services, synthetic reports, and synthetic records. No image was pushed, no production database was accessed, and no surrounding Laravel application or live Nginx Proxy Manager was changed.

## Provenance and selected platform

- Official regular runtime: `https://download.eclipse.org/birt/updates/release/4.25.0/downloads/birt-runtime-4.25.0-202609090532.zip`.
- SHA-512: `f064d898edb2a8a2bcaabb11524d34feeaaa24ad3e8f2d83dde5a8af0d3ea9d92a777df48f19e08b213cece0beb63a5d820d9219e8f7a6463484e318cc128ff7`; matches the Eclipse `.sha512` sidecar. The local ZIP is unchanged and ignored by Git.
- Runtime class-file version 65; Java 21 selected. The viewer uses Jakarta Servlet 6.1 / JSP 3.1.
- Tomcat is pinned to official `tomcat:11.0.29-jdk21-temurin-noble@sha256:06185715374f3f61789566da172a9d38a002da5a6fc946c6b05493df10dfbe13` (Temurin `21.0.13.1+2`, Ubuntu 24.04). Tomcat 11.0.13 was the first working baseline but Docker Scout found 3 critical and 7 high findings, so the image was moved to the patched line and functional tests rerun.
- Custom drivers: MySQL Connector/J 8.4.0, SHA-256 `d77962877d010777cff997015da90ee689f0f4bb76848340e1488f2b83332af5`; Jaybird 5.0.3.java11, SHA-256 `865391278f57b91506101a3743257c4d44bf65008a0151c637bd1b31898f54cc`. License/source details are in `custom/4.25.0/dependencies.json`.

## Final full validation

This section records the completed full validation of the prior 4.25.0 image set. The report-directory correction and current custom image IDs are recorded under “Backward-compatible report-directory correction” below; the prior full-suite result does not apply to those IDs.

Fresh end-to-end release commands executed on Windows PowerShell and Git Bash on 2026-12-02:

```powershell
./scripts/prepare-release.ps1 4.25.0 -Build -Test
```

```bash
./scripts/prepare-release.sh 4.25.0 --build --test
```

The Bash run used `C:\Program Files\Git\bin\bash.exe` and the same explicitly configured isolated service environment. The structured current result is `testdata/release-validation-latest.json`: **14 categories executed, 14 passed, 0 failed, 0 skipped**. This is a category count, not a count of every assertion inside the report/browser/auth scripts. Both `prepare-release` commands completed after archive verification, preparation, four image builds, four startup smoke checks, and the full suite. The final PowerShell and Git Bash full runs ended with `suite PASS`. The component runner commands are `./scripts/full-validation.ps1 4.25.0` and `./scripts/full-validation.sh 4.25.0`.

The first end-to-end PowerShell attempt correctly stopped because the smoke runner used fixed port 18090, already allocated to the Firebird ROOT test container. Both PowerShell and Bash smoke runners were fixed to request Docker-assigned ephemeral host ports by default. The full PowerShell and Git Bash release workflows were rerun after that change and passed. An earlier Bash aggregate run also correctly failed when its shell lacked test service environment variables; after explicitly passing the isolated-service configuration, the Bash suite passed. These incomplete attempts are not counted as final passes.

| Category | Result |
|---|---|
| Synthetic MySQL fixture initialization | PASS |
| Standard ROOT HTML, PDF, XLS, XLSX simple and chart report execution | PASS |
| Custom development named-context HTML, PDF, XLS, XLSX report execution | PASS |
| Custom production HTTPS-proxy HTML, PDF, XLS, XLSX report execution | PASS |
| Browser viewer, assets, charts, pagination, parameters, printing UI, HTTP and HTTPS proxy | PASS |
| Portuguese locale, UTF-8, date, XLSX and rendered PDF glyph checks | PASS |
| MySQL Connector/J, JNDI, SQL query and report content | PASS |
| Session authentication, ROOT | PASS |
| Session authentication, named context | PASS |
| Authentication database unavailable, fail closed | PASS |
| Jaybird, Firebird JNDI, query and BIRT report, ROOT | PASS |
| Jaybird, Firebird JNDI, query and BIRT report, named context | PASS |
| Legacy ROOT and stable named report mounts, restart and PDF report execution | PASS |
| Image metadata, standard/custom separation, secrets check and private report paths | PASS |

Report checks asserted actual output: PDFs had `%PDF-`, at least one page and expected text (the chart sample generated 14 pages); XLSX was an OOXML workbook with expected values; XLS was SpreadsheetML; HTML contained sample report content. Browser runs loaded 81 context-prefixed assets per target, rendered sample content/chart, exercised pagination and parameter/print dialogs, and recorded no JS console or network errors. Production proxy tests preserved `/birt-reports/`, used secure cookies, and recovered from backend recreation using Docker DNS. The viewer and engine version are 4.25.0.

After the full workflow, `python tests/custom_root_mount_validation.py` also passed on the custom development image. It mounted the synthetic reports at the legacy ROOT path, content-validated simple and chart HTML/PDF/XLS/XLSX before and after restart, re-resolved the Docker-assigned port after restart, and verified the report file hash was unchanged. This supplemental check is recorded separately from the 14 categories in the aggregate runner.

`python tests/context_validation.py 4.25.0` passed on all four image tags. Each rejected traversal, nested context and unsafe-character values during startup with the documented validation error. The aggregate runner separately exercises valid ROOT and named contexts.

The initial Portuguese fixture was discovered to contain Unicode replacement characters, so its earlier “accent” assertion was a false positive. The fixture now constructs actual Unicode text from code points and includes localized numeric/currency values. The strengthened `tests/locale_validation.py` was rerun against an isolated custom development container and passed actual accented browser/PDF/XLSX text, `pt_BR` date output, `12.345,67` and `R$ 1.234,56` in browser and PDF, and a rendered PDF artifact. This post-aggregate regression check is listed separately in the structured report; the 14-category aggregate timestamp remains the final complete orchestrator run before this test-only strengthening.

## Images and publishing

Four current local images exist with validated labels (`version=4.25.0`, variant and profile):

| Tag | Variant / profile | Local image ID |
|---|---|---|
| `viniciusalvess/birt-docker:4.25.0` | custom / production | `sha256:0f831dd39faea294da49ba664faf892411ce6a53ef6e3bae13c0025a3e58a046` |
| `viniciusalvess/birt-docker:4.25.0-dev` | custom / development | `sha256:ef8b77c8c7e8335c5bea88bf3afd0481a43e3cb658a3d37593d6c76affd67406` |
| `viniciusalvess/birt-docker:4.25.0-standard` | standard / production | `sha256:65b3bcf55d18b2322b97f1fed81b3684e05d7fcbb97321e12c2e295b68dd7976` |
| `viniciusalvess/birt-docker:4.25.0-standard-dev` | standard / development | `sha256:f645b735d0d5a0587cf45308121a3897ab262333e4e3400f07bcc6dc4d2fac8e` |

PowerShell and Git Bash `publish-image` dry runs both verified the four local images and metadata and printed the intended `docker push` commands. Neither pushed an image; `latest` was not modified. Docker Scout 1.16.1 quickview of the four current IDs found **0 critical, 0 high, 49 medium, 5 low** package findings in each image. This is a point-in-time result; review specific findings before production and rescan at release time.

## Authentication and authorization boundaries

`SessionAuthorizationFilter.java` replaces JSP SQL authentication. It uses a `PreparedStatement`, validates Laravel `sessions.id`, `last_activity`, user and tenant identity/UUID hashes, active/deleted state, and active user-tenant membership. Duplicate security parameters and mismatched claims are rejected. A validated identity is held in a server-side Tomcat session and revalidated every ten seconds, allowing later AJAX, `/run`, exports, images, and viewer calls to omit `__sid`. Failure to resolve/connect to the configured JNDI database denies access. Query strings are excluded from Tomcat access logs. Synthetic tests cover missing, invalid, expired, injected, duplicate, mismatched, subsequent-request and outage cases in ROOT/named contexts.

Authentication establishes identity and tenant membership; it does **not** establish permission to execute every report or access every row. Report-specific permissions, tenant predicates and least-privilege database grants remain LMS/report responsibilities. Confirm in staging whether Laravel `SESSION_CONNECTION` is the same database as `jdbc/birtdbcontext`. Firebird caller sessions were not found to use the Laravel schema. Ownership of cached BIRT document identifiers against cross-user reuse is not fully proven. These constraints prevent a production-ready claim.

## Backward compatibility and application review

Preserved and exercised: `jdbc/birtdbcontext`, `BIRT_CONTEXT_PATH=ROOT` default, legacy ROOT report mount `/usr/local/tomcat/webapps/ROOT/report`, preferred `/opt/birt/reports`, `-Ddb.*` properties, `-DuseSessionId=true`, existing URL identity parameters, locale JVM/viewer options, custom unsuffixed production tag, `-dev` HTTP tag, and production `scheme=https secure=true` behavior. The HTTPS connector scheme does not enable TLS in Tomcat.

Read-only inspection found LMS report URLs use `Session::getId()` as `__sid` and include user/tenant ids plus `uuid_hash` values. The Laravel `sessions` schema has string id, nullable `user_id`, and Unix `last_activity`; LMS defaults to a 120-minute lifetime. A representative existing users report is BIRT design version 3.2.26 (Designer 4.17.0), references `java:comp/env/jdbc/birtdbcontext`, has hidden user/tenant UUID parameters and a tenant-bound query, but contains an encoded design-time password, development JDBC URL and external logo URL. It was not executed or modified. Certificates, other report libraries/templates and external resources still require scrubbed staging validation.

## Working tree, automation, and remaining release gates

The Git working tree is intentionally uncommitted and contains the repository migration plus implementation/documentation edits; legacy version paths appear as removals alongside their new `custom/` paths. There are no runtime ZIPs or extracted runtime trees committed. This task made no changes to the surrounding Laravel repositories or production infrastructure.

The PowerShell and Bash download/verify/prepare/customize/build/test/publish tools are implemented. `prepare-release` verifies/downloads and prepares the same upstream source for standard/custom overlays, builds all four profiles when requested, smoke-tests them and invokes the fail-fast full runner. A required test/customization failure returns nonzero. Publishing requires a separate dry run and explicit authorization; no publish has occurred.

Outstanding before production: validate actual LMS Admin session datasource/lifetime and staged reports/certificates with synthetic data; review report permission and tenant row policies; test BIRT cached-document ownership; review the 54 medium/low Scout findings. No actual LMS Admin staging migration was performed in this task.

## Readiness

**Prior readiness: READY FOR STAGING WITH LIMITATIONS.** The 14-category full suite passed for the image set recorded in the historical validation section. The report-directory correction has only targeted validation; manual LMS Admin staging remains required. **Not production-ready and not published.**

## Backward-compatible report-directory correction

For the 2026-12-02 LMS integration correction, custom images now resolve the report directory independently of `BIRT_CONTEXT_PATH`. The default is `/usr/local/tomcat/webapps/ROOT/report`; `BIRT_REPORT_DIR` optionally overrides it, and existing `BIRT_VIEWER_WORKING_FOLDER` remains a supported alias. Standard images retain `/opt/birt/reports` as their container default. Tomcat's custom localhost Host now uses `/opt/birt/isolated-appbase`, with the active BIRT context still deployed from the native context descriptor and `/opt/birt/deploy/current`. This prevents the legacy bind mount from being discovered as a second public webapp while keeping it readable by BIRT.

Builds were limited to the two requested custom profiles. The targeted test starts custom development with `BIRT_CONTEXT_PATH=birt-reports`, mounts synthetic reports only at the legacy path, verifies health and the generated `BIRT_VIEWER_WORKING_FOLDER`, executes a report by filename, and confirms report files are not deployed as a separate Tomcat application. Full release validation was not rerun after this small correction, per the repository validation policy and task scope. Existing LMS manual integration remains the next application-level check.

## Brazilian Portuguese viewer navigation labels

The named-context custom development image reproduced the reported issue using a synthetic report: `__locale=pt_BR` was recognized by the viewer (`lang="pt"`) but navigation labels fell back to English because the BIRT 4.25.0 viewer message resources contain no `Messages_pt_BR` bundle. Added a custom-only ResourceBundle overlay for navigation, toolbar, and common Run Report, Export Data, Export Report, and Print dialog text. `tests/viewer_pt_br_labels.py` passed against the named-context development image, checking rendered report content, toolbar titles, and opening all four translated dialogs. The broader `tests/locale_validation.py` was not a release gate and, in this local run, stopped on its existing synthetic number/currency assertion (`12,345.67` returned where the fixture expects `12.345,67`); the full release suite was not run, consistent with the small-change validation policy.
