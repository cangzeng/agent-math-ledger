param(
  [string]$CleanroomRepo = "",
  [string]$VerifyPy = ""
)
$ErrorActionPreference = "Stop"
$upstreamRepo = (& git rev-parse --show-toplevel).Trim()
$leg = Join-Path $upstreamRepo "kernel\v0\legacy-migration\ROW-2026-0006"
if ($CleanroomRepo -eq "") {
  throw "Usage: reproduce.ps1 -CleanroomRepo <path-to-cangzeng-kernel-v0-cleanroom> [-VerifyPy <path-to-kernel/v0/verify.py>]"
}
$CleanroomRepo = (Resolve-Path $CleanroomRepo).Path
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("row0006-reproduce-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
  Push-Location $CleanroomRepo
  go test ./...
  if ($LASTEXITCODE -ne 0) { throw "go test failed" }

  $vec = Join-Path $tmp "go-vectors.json"
  go run ./cmd/kernelverify --vectors inputs/vectors.json > $vec
  if ($LASTEXITCODE -ne 0) { throw "go vectors failed" }
  $v = Get-Content $vec -Raw | ConvertFrom-Json
  if ($v.passed -ne 28 -or $v.total -ne 28) { throw "expected 28/28 vectors" }

  $sum = Join-Path $tmp "go.summary.json"
  $out = Join-Path $tmp "go-verify.json"
  go run ./cmd/kernelverify --log $leg\events.jsonl --summary $sum > $out
  if ($LASTEXITCODE -ne 0) { throw "go verify failed" }
  $expected = (Get-FileHash (Join-Path $leg "reports\go.summary.json") -Algorithm SHA256).Hash.ToLower()
  $actual = (Get-FileHash $sum -Algorithm SHA256).Hash.ToLower()
  if ($expected -ne $actual) { throw "summary hash mismatch: $actual != $expected" }

  python $leg\artifacts\beacon_lucas_lehmer.py | Set-Content -LiteralPath (Join-Path $tmp "legacy.stdout.txt") -Encoding UTF8
  if ($LASTEXITCODE -ne 0) { throw "legacy checker failed" }
  $text = Get-Content (Join-Path $tmp "legacy.stdout.txt") -Raw
  if ($text -notmatch "residue: 0") { throw "legacy checker residue != 0" }
  if ($text -notmatch "3cf8f9ccf322b125fb8d1de4482db28b09d6e11455ba6de3e3661dffc0c6192e") { throw "legacy trace mismatch" }

  if ($VerifyPy -eq "") { $VerifyPy = Join-Path $upstreamRepo "kernel\v0\verify.py" }
  python $leg\tools\reference_verify_log.py --verify $VerifyPy --log $leg\events.jsonl > (Join-Path $tmp "reference-verify.json")
  if ($LASTEXITCODE -ne 0) { throw "reference verifier failed" }
  $r = Get-Content (Join-Path $tmp "reference-verify.json") -Raw | ConvertFrom-Json
  if (-not $r.valid) { throw "reference verifier returned invalid" }
  if ($r.summary.active_verdicts.'legacy:ROW-2026-0006:zambodotdev'.result -ne "PASS") { throw "reference verdict != PASS" }

  Write-Output "REFERENCE VERIFIER: PASS ($VerifyPy)"
  Write-Output "GO VERIFIER: PASS (summary sha256 $actual)"
  Write-Output "LEGACY CHECKER: PASS (residue=0, 59 iterations, trace matched)"
  Write-Output "REPRODUCE OK"
} finally {
  Pop-Location
  Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
