param([Parameter(Mandatory=$true)][string]$Version,[ValidateSet('standard','custom','all')][string]$Variant='all')
$ErrorActionPreference='Stop'
python scripts/download-runtime.py $Version
if($LASTEXITCODE){throw 'Runtime download/verification failed'}
if($Variant -in @('custom','all')){python -m json.tool "custom/$Version/customization.json" | Out-Null;if($LASTEXITCODE){throw 'Customization manifest invalid'};python scripts/verify-custom-dependencies.py "custom/$Version/jdbc" "custom/$Version/dependencies.json";if($LASTEXITCODE){throw 'Custom dependency verification failed'}}
