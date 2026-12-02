param([Parameter(Mandatory=$true)][string]$Version)
$ErrorActionPreference='Stop'
$env:BIRT_VERSION=$Version
python tests/full_validation.py
if($LASTEXITCODE){throw "Full functional validation failed; inspect testdata/release-validation-latest.json for per-category results."}
