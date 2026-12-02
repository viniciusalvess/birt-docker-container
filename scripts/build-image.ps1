param([Parameter(Mandatory=$true)][string]$Version,[ValidateSet('standard','custom')][string]$Variant,[ValidateSet('production','development')][string]$Profile,[switch]$All)
$ErrorActionPreference='Stop'
if (!(Test-Path "$Version/build/extracted/WebViewerExample/WEB-INF/web.xml")) { throw "Runtime isn't prepared. Run scripts/prepare-version.ps1 $Version first." }
$customHash=(python scripts/hash-custom-inputs.py $Version).Trim(); if($LASTEXITCODE){throw 'Failed to hash version-specific custom inputs'}
$pairs=if($All){@(@{v='custom';p='production';t=$Version},@{v='custom';p='development';t="$Version-dev"},@{v='standard';p='production';t="$Version-standard"},@{v='standard';p='development';t="$Version-standard-dev"})}else{@(@{v=$Variant;p=$Profile;t=$(if($Variant -eq 'custom'){$Version}else{"$Version-standard"})})}
foreach($x in $pairs){$tag=$x.t;if(!$All -and $x.p -eq 'development'){$tag+="-dev"};docker build -f "$Version/Dockerfile" --build-arg "BIRT_VERSION=$Version" --build-arg "BIRT_VARIANT=$($x.v)" --build-arg "BIRT_PROFILE=$($x.p)" --build-arg "CUSTOM_INPUT_HASH=$customHash" -t "viniciusalvess/birt-docker:$tag" .;if($LASTEXITCODE){throw "docker build failed for $tag"}}
