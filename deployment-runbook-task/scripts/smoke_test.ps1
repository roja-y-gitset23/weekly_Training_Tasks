# Usage:  .\smoke_test.ps1
#         .\smoke_test.ps1 -ProtectedPath /chat -Method POST
param([string]$Base = "http://localhost:8000", [string]$ProtectedPath = "", [string]$Method = "GET")
$fail = 0
function Code($url, $m) {
    try {
        if ($m -eq "POST") { return (Invoke-WebRequest -Uri $url -Method POST -Body "{}" -ContentType "application/json" -UseBasicParsing -TimeoutSec 10).StatusCode }
        return (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10).StatusCode
    } catch { if ($_.Exception.Response) { return [int]$_.Exception.Response.StatusCode } else { return 0 } }
}
try {
    $h = Invoke-RestMethod -Uri "$Base/health" -TimeoutSec 10
    $j = $h | ConvertTo-Json -Compress
    if ($h.status -eq "ok" -and $h.db -eq "ok" -and $h.llm -eq "ok") { Write-Host "PASS  /health -> $j" -ForegroundColor Green }
    else { Write-Host "FAIL  /health -> $j" -ForegroundColor Red; $fail = 1 }
} catch { Write-Host "FAIL  /health unreachable" -ForegroundColor Red; $fail = 1 }

$c = Code "$Base/docs" "GET"
if ($c -eq 200) { Write-Host "PASS  /docs (200)" -ForegroundColor Green } else { Write-Host "FAIL  /docs returned $c" -ForegroundColor Red; $fail = 1 }

if ($ProtectedPath -ne "") {
    $c = Code "$Base$ProtectedPath" $Method
    if ($c -eq 401 -or $c -eq 403) { Write-Host "PASS  $ProtectedPath without token -> $c" -ForegroundColor Green }
    else { Write-Host "FAIL  $ProtectedPath returned $c (expected 401/403)" -ForegroundColor Red; $fail = 1 }
}
if ($fail -eq 0) { Write-Host "ALL SMOKE TESTS PASSED" -ForegroundColor Green } else { Write-Host "SMOKE TESTS FAILED" -ForegroundColor Red; exit 1 }