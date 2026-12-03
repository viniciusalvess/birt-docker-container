param(
    [Parameter(Mandatory=$true)][string]$Version,
    [switch]$All,
    [switch]$DryRun,
    [switch]$Authorize,
    [switch]$ReplaceExisting
)

$ErrorActionPreference = 'Stop'

if (-not $All) { throw 'Pass -All to select the four explicit release tags.' }

$specs = @(
    @{ tag=$Version;                  variant='custom';  profile='production' },
    @{ tag="$Version-dev";           variant='custom';  profile='development' },
    @{ tag="$Version-standard";      variant='standard'; profile='production' },
    @{ tag="$Version-standard-dev";  variant='standard'; profile='development' }
)

function Invoke-DockerCaptured {
    param([Parameter(Mandatory=$true)][string[]]$DockerArguments)

    # Windows PowerShell 5.1 can promote native stderr records to terminating
    # errors under ErrorActionPreference=Stop. Temporarily use Continue while
    # capturing both streams, then always inspect LASTEXITCODE explicitly.
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $records = @(& docker @DockerArguments 2>&1)
        $exitCode = $LASTEXITCODE
        if ($null -eq $exitCode) { $exitCode = 0 }
    }
    catch {
        $records = @($_)
        $exitCode = 127
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }

    $output = (($records | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine).Trim()
    return [pscustomobject]@{ ExitCode=[int]$exitCode; Output=$output }
}

function Test-RegistryOrAuthenticationFailure {
    param([string]$Output)
    return $Output -match '(?i)unauthorized|authentication required|no basic auth credentials|denied|forbidden|toomanyrequests|too many requests|rate.?limit|(^|[^0-9])429([^0-9]|$)|connection refused|connection reset|failed to resolve|no such host|name or service not known|network is unreachable|no route to host|i/o timeout|context deadline exceeded|tls handshake|proxyconnect|unexpected eof|(^|[^0-9])(500|502|503|504)([^0-9]|$)|error during connect'
}

function Test-DefinitiveMissingManifest {
    param([string]$Output)
    if (Test-RegistryOrAuthenticationFailure $Output) { return $false }
    return $Output -match '(?im)(?:^|:\s*)(?:no such manifest|manifest unknown)(?:\s|:|$)'
}

$planned = @()
# Ask Docker for JSON so Windows PowerShell 5.1 does not have to pass nested
# double quotes through its legacy native-command argument parser.
$labelFormat = '{{json .Config.Labels}}'
$requiredLabels = @(
    'org.opencontainers.image.version',
    'io.viniciusalvess.birt.variant',
    'io.viniciusalvess.birt.profile'
)

# Inspect every requested local image and its metadata before any registry
# checks or pushes. A missing/mismatched image cannot leave a partial release.
foreach ($spec in $specs) {
    $image = "viniciusalvess/birt-docker:$($spec.tag)"
    $inspection = Invoke-DockerCaptured @('image','inspect','--format',$labelFormat,$image)
    if ($inspection.ExitCode -ne 0) {
        throw "Required local image is missing or could not be inspected: $image (docker exit $($inspection.ExitCode)): $($inspection.Output)"
    }

    try {
        $labels = $inspection.Output | ConvertFrom-Json -ErrorAction Stop
        $metadata = @(
            foreach ($label in $requiredLabels) {
                $property = $labels.PSObject.Properties[$label]
                if ($null -eq $property) { '' } else { [string]$property.Value }
            }
        )
    }
    catch {
        throw "Could not parse Docker labels for $image as JSON: $($inspection.Output)"
    }
    if ($metadata.Count -ne 3 -or $metadata[0] -ne $Version -or $metadata[1] -ne $spec.variant -or $metadata[2] -ne $spec.profile) {
        throw "Image metadata mismatch for $image. Expected version=$Version variant=$($spec.variant) profile=$($spec.profile); received '$($inspection.Output)'."
    }

    $planned += [pscustomobject]@{ Image=$image; Tag=$spec.tag }
    Write-Output "Validated local image $image ($($spec.variant)/$($spec.profile))"
}

foreach ($item in $planned) { Write-Output "docker push $($item.Image)" }

if ($DryRun) {
    Write-Output 'DRY RUN: no registry checks or images pushed'
    exit 0
}

if (-not $Authorize) { throw 'Publishing requires -Authorize.' }

# Check all remote tags before pushing any. Only Docker's explicit missing
# manifest response is considered safe evidence that a release tag is absent.
foreach ($item in $planned) {
    $inspection = Invoke-DockerCaptured @('manifest','inspect',$item.Image)
    if ($inspection.ExitCode -eq 0) {
        if (-not $ReplaceExisting) {
            throw "Remote tag already exists; refusing overwrite: $($item.Image). Use -ReplaceExisting together with -Authorize to explicitly replace existing tags."
        }
        Write-Warning "Remote tag exists and replacement was explicitly authorized: $($item.Image)"
        continue
    }
    if (-not (Test-DefinitiveMissingManifest $inspection.Output)) {
        throw "Could not confirm that remote tag is absent; refusing to publish $($item.Image) (docker exit $($inspection.ExitCode)): $($inspection.Output)"
    }
    Write-Output "Remote tag is absent and may be published: $($item.Image)"
}

foreach ($item in $planned) {
    $push = Invoke-DockerCaptured @('push',$item.Image)
    if ($push.Output) { Write-Host $push.Output }
    if ($push.ExitCode -ne 0) {
        throw "Docker push failed for $($item.Image) (exit $($push.ExitCode)): $($push.Output)"
    }
    Write-Output "Published $($item.Image)"
}

Write-Output 'Publishing completed. The latest tag was not changed.'
