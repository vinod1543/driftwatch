# Disposable Sock Shop integration check. The main DriftWatch stacks stay running.
param([switch]$Fresh)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$project = 'dw-recovery-' + [guid]::NewGuid().ToString('N')
$folder = Join-Path $root "artifacts\$project"
$compose = @('compose', '-p', $project, '-f', (Join-Path $PSScriptRoot 'compose.yaml'))
if (-not (Test-Path -LiteralPath $python)) { throw "Project environment missing at $python" }
try {
    & docker @compose up -d --pull never
    if ($LASTEXITCODE -ne 0) { throw 'Could not start the isolated stack. Check local Docker images.' }
    $address = & docker @compose port catalogue 80
    if ($LASTEXITCODE -ne 0 -or $address -notmatch '^127\.0\.0\.1:\d+$') {
        throw 'Expected a loopback catalogue port'
    }
    $ready = $false
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri "http://$address/catalogue" -TimeoutSec 3
            if ($response.StatusCode -eq 200) { $ready = $true; break }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ready) { throw 'Catalogue did not become ready' }
    $extra = @()
    if ($Fresh) { $extra = @('--fresh') }
    & $python (Join-Path $root 'scripts\research\capture_recovery_check.py') $folder --project $project @extra
    if ($LASTEXITCODE -ne 0) { throw "Capture stopped. See $folder" }
    Start-Sleep -Seconds 5
    & $python (Join-Path $root 'scripts\research\verify_recovery_check.py') $folder --project $project
    if ($LASTEXITCODE -ne 0) { throw "Verification stopped. See $folder" }
    $check = Join-Path $root 'scripts\research\check_recovery_boundary.py'
    & $python $check $folder --project $project
    if ($LASTEXITCODE -ne 0) { throw "Span check stopped. See $folder" }
    & $python $check $folder --project $project --batch
    if ($LASTEXITCODE -ne 0) { throw "Batch check stopped. See $folder" }
    if (-not $Fresh) {
        & $python $check $folder
        if ($LASTEXITCODE -ne 0) { Write-Warning 'This run did not meet the optional boundary adjustment conditions.' }
    }
    Write-Output "Local integration check saved to $folder"
} finally {
    # This generated Compose project has only its own disposable anonymous volumes.
    & docker @compose down --volumes
    if ($LASTEXITCODE -ne 0) { Write-Warning "Inspect Docker project $project for leftover resources" }
}
