param([Parameter(Mandatory=$true)][string]$Image,[string]$Context='birt-reports')
$ErrorActionPreference='Stop';$name="birt-smoke-$([guid]::NewGuid().ToString('N').Substring(0,8))";$path=if($Context -eq 'ROOT'){'/'}else{"/$Context/"}
try {
  if($env:BIRT_TEST_PORT){$port=[int]$env:BIRT_TEST_PORT;$publish="127.0.0.1:${port}:8080"}else{$publish='127.0.0.1::8080'}
  docker run -d --name $name -p $publish -e "BIRT_CONTEXT_PATH=$Context" $Image | Out-Null
  if($LASTEXITCODE){throw 'docker run failed'}
  if(!$env:BIRT_TEST_PORT){$binding=docker port $name '8080/tcp';if($LASTEXITCODE -or !$binding){throw 'could not resolve Docker-assigned smoke-test port'};$port=[int](($binding -split ':')[-1])}
  for($i=0;$i -lt 60;$i++){try{$req=[Net.HttpWebRequest]::Create("http://127.0.0.1:$port$path");$req.Timeout=2000;$resp=$req.GetResponse();$code=[int]$resp.StatusCode;$resp.Close();if($code -eq 200){Write-Output "PASS $Image context=$Context port=$port";return}}catch{};Start-Sleep 2}
  docker logs $name;throw "Container failed home smoke: $Image"
} finally {docker rm -f $name 2>$null|Out-Null}
