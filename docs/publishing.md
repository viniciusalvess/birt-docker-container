# Publishing BIRT image tags

Publishing is a separate, explicitly authorized action. The publishing scripts never build images, store registry credentials, or update `latest`.

## Required tags

For version `X.Y.Z`, the scripts handle exactly these local tags:

- `viniciusalvess/birt-docker:X.Y.Z` — custom production
- `viniciusalvess/birt-docker:X.Y.Z-dev` — custom development
- `viniciusalvess/birt-docker:X.Y.Z-standard` — standard production
- `viniciusalvess/birt-docker:X.Y.Z-standard-dev` — standard development

## Dry run

PowerShell 5.1 or PowerShell 7:

```powershell
./scripts/publish-image.ps1 4.25.0 -All -DryRun
```

Git Bash or Linux Bash:

```bash
./scripts/publish-image.sh 4.25.0 --all --dry-run
```

Dry run verifies that all four local images exist and that their version, variant and profile labels match. It prints the planned tags and does not contact Docker Hub or push. `-Authorize`/`--authorize` is not required for a dry run.

## Protected publish flow

After the user explicitly authorizes publishing, run:

```powershell
./scripts/publish-image.ps1 4.25.0 -All -Authorize
```

or:

```bash
./scripts/publish-image.sh 4.25.0 --all --authorize
```

The scripts verify every local image and metadata before registry checks. They check all four remote tags before the first push. A tag that already exists blocks the entire publish to avoid overwriting a release. Only explicit missing-manifest responses (`no such manifest` or OCI `manifest unknown`) are accepted as evidence that a tag is absent. Authentication failures, rate limits, connection/DNS/TLS failures, server errors, and unrecognized responses all fail closed; they are never interpreted as absence. A failed push stops the sequence and identifies the image and Docker exit code. A partial release can therefore occur only if a later push itself fails after earlier pushes succeeded; correct the cause and rerun only after reviewing which tags are already present.

The scripts do not push `latest`. Do not pass Docker credentials through repository files or command-line arguments; authenticate using the local Docker credential helper before an authorized publishing run.

## Mocked publishing tests

Run the offline test suite with:

```powershell
python -m unittest discover -s tests -p test_publish_scripts.py -v
```

It invokes the available PowerShell and Bash implementations with mocked `docker` commands. Scenarios cover absent/existing tags, authentication, network and rate-limit errors, missing local images, push failure, dry run, and missing authorization. The tests never invoke the real Docker CLI or contact/publish to Docker Hub.
