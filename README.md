# BIRT Docker Container

Docker image definitions and release automation for official Eclipse BIRT runtimes and the maintained Silvws custom distribution.

## Repository layout

- Root `X.Y.Z/` directories contain standard release definitions and local upstream runtime inputs.
- `custom/X.Y.Z/` contains custom overlays and dependencies. `custom/4.14.0/` and `custom/4.17.0/` preserve legacy implementations.
- `scripts/` contains runtime acquisition, preparation, build, test, and publishing tools.
- `tests/` contains synthetic report/database fixtures and content, browser, auth, database, and image checks.
- `docs/` contains architecture, customization, upgrade, security, staging, and validation documentation.

Runtime ZIPs and extracted build trees are local/ignored. The official 4.25.0 ZIP is SHA-512 verified and unmodified.

## 4.25.0 image tags

| Tag | Runtime | URL scheme profile |
|---|---|---|
| `viniciusalvess/birt-docker:4.25.0` | custom | production HTTPS scheme behind TLS proxy |
| `viniciusalvess/birt-docker:4.25.0-dev` | custom | development HTTP |
| `viniciusalvess/birt-docker:4.25.0-standard` | standard | production HTTPS scheme behind TLS proxy |
| `viniciusalvess/birt-docker:4.25.0-standard-dev` | standard | development HTTP |

**Readiness: READY FOR STAGING WITH LIMITATIONS.** The fresh full suite passed 14/14 categories on 2026-12-02. Production use still requires LMS Admin staging review of the actual session datasource, report permissions/tenant predicates, cached report-document ownership and existing application report designs. No image has been published. Results are in [release validation](docs/release-validation-4.25.0.json) and [implementation progress](docs/implementation-progress.md).

## Quick start

ROOT-compatible development image:

```yaml
services:
  birt:
    image: viniciusalvess/birt-docker:4.25.0-dev
    environment:
      BIRT_CONTEXT_PATH: ROOT
    volumes:
      - ./reports:/usr/local/tomcat/webapps/ROOT/report
    ports: ["8080:8080"]
```

Named context using the backward-compatible report mount:

```yaml
services:
  birt:
    image: viniciusalvess/birt-docker:4.25.0
    environment:
      BIRT_CONTEXT_PATH: birt-reports
      BIRT_USE_SESSION_ID: "true"
    env_file: [.env.birt]
    volumes:
      - ./reports:/usr/local/tomcat/webapps/ROOT/report
    expose: ["8080"]
```

For custom images, `/usr/local/tomcat/webapps/ROOT/report` is the default report directory regardless of context, including when `BIRT_CONTEXT_PATH` is omitted. The named context is served at `/birt-reports/`; proxy the complete prefix to port 8080. No prefix stripping or root-level `/webcontent/` route is needed. `/opt/birt/reports` remains available as an optional mount by setting `BIRT_REPORT_DIR=/opt/birt/reports` and mounting the same path. See [LMS Admin staging](docs/lms-admin.md) and [reverse proxy configuration](docs/reverse-proxy.md).

## Prepare and validate releases

Image build and validation are separate commands. A small change should use its targeted check; the full release suite is for major runtime upgrades, substantial changes, or an explicit request.

PowerShell on Windows:

```powershell
./scripts/prepare-release.ps1 4.25.0 -Build -Test
```

Git Bash/Linux/macOS:

```bash
./scripts/prepare-release.sh 4.25.0 --build --test
```

The complete test runner requires the isolated Docker services and environment documented in [testing](docs/testing.md). Smoke tests only prove startup; the full suite checks report contents, exports, database integration, authentication, browsers, proxying, and mounts. Missing services or a failing required category returns nonzero.

Publishing is separate. Dry run:

```powershell
./scripts/publish-image.ps1 4.25.0 -All -DryRun
```

```bash
./scripts/publish-image.sh 4.25.0 --all --dry-run
```

Publishing rules, remote-tag error handling, explicit replacement mode, and mock tests are documented in [docs/publishing.md](docs/publishing.md). Publishing requires authorization. Existing tags are refused by default; intentional replacement requires both `-Authorize -ReplaceExisting` (PowerShell) or `--authorize --replace-existing` (Bash). Scripts never update `latest`.

## Maintenance documentation

- [AGENTS.md](AGENTS.md): future version preparation rules.
- [Customization inventory](docs/customization-inventory.md)
- [Architecture](docs/architecture.md)
- [Upgrade guide](docs/upgrading-birt.md)
- [Environment variables](docs/environment-variables.md)
- [Security and authentication](docs/security.md)
- [Functional testing](docs/testing.md)
- [LMS Admin staging migration](docs/lms-admin.md)
