# Isolated engineering check, including an archive with no matching samples.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$project = 'dwedge-' + [guid]::NewGuid().ToString('N')
$folder = Join-Path $root "artifacts\$project"
$compose = @('compose', '-p', $project, '-f', (Join-Path $PSScriptRoot 'cache.yaml'))
if (-not (Test-Path -LiteralPath $python)) { throw "Missing project environment at $python" }
try {
    & docker @compose up -d --pull never
    if ($LASTEXITCODE -ne 0) { throw 'Check the local images required by cache.yaml' }
    Start-Sleep -Seconds 20
    & $python (Join-Path $root 'scripts\research\capture_edge_recovery.py') $folder --project $project
    if ($LASTEXITCODE -ne 0) { throw "Capture stopped. See $folder" }
    Start-Sleep -Seconds 5
    & $python (Join-Path $root 'scripts\research\verify_edge_recovery.py') $folder --project $project
    if ($LASTEXITCODE -ne 0) { throw "Verification stopped. See $folder" }
    & $python (Join-Path $root 'scripts\research\check_edge_budgets.py') $folder --project $project
    if ($LASTEXITCODE -ne 0) { throw "Cost verification stopped. See $folder" }
    & $python (Join-Path $root 'scripts\research\edge_explorer.py') $folder
    if ($LASTEXITCODE -ne 0) { throw "Report generation stopped. See $folder" }
    Write-Output "Local engineering records saved to $folder"
} finally {
    & docker @compose down --volumes
    if ($LASTEXITCODE -ne 0) { Write-Warning "Inspect temporary project $project" }
}
