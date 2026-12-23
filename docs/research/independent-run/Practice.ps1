$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath 'scripts/research/rehearse_recovery.py')) {
    Set-Location -LiteralPath (Resolve-Path -LiteralPath '..\..\..').Path
}
$python = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$practice = "practice-" + [guid]::NewGuid().ToString('N').Substring(0, 10)
& $python scripts/research/rehearse_recovery.py $practice
if ($LASTEXITCODE -ne 0) { throw 'Practice did not complete. Confirm that Python 3.11 or later is installed.' }
Write-Output "Practice folder is $practice. The two test packets are under session."
Invoke-Item -LiteralPath (Join-Path $practice 'session\reviewer_a.html')
