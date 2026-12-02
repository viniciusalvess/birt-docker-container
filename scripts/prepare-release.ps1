param([Parameter(Mandatory=$true)][string]$Version,[switch]$Build,[switch]$Test)
$ErrorActionPreference='Stop'
& "$PSScriptRoot/prepare-version.ps1" $Version all
if($LASTEXITCODE){throw 'Preparation failed'}
if($Build){& "$PSScriptRoot/build-image.ps1" $Version -All;if($LASTEXITCODE){throw 'Image build failed'}}
if($Test){foreach($tag in @($Version,"$Version-dev","$Version-standard","$Version-standard-dev")){& "$PSScriptRoot/test-image.ps1" "viniciusalvess/birt-docker:$tag";if($LASTEXITCODE){throw "Image smoke failed: $tag"}};& "$PSScriptRoot/full-validation.ps1" $Version;if($LASTEXITCODE){throw 'Full functional validation failed'}}
Write-Output "Prepared $Version; review docs/implementation-progress.md."
