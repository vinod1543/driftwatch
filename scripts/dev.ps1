param([switch]$Stop)
$ErrorActionPreference = 'Stop'

function Invoke-CheckedNative {
    param([string]$FilePath, [string[]]$ArgumentList)
    # Windows PowerShell 5 treats ordinary native stderr (pip notices and
    # Docker progress) as errors when the caller redirects streams. Decide
    # success from the process exit code, not from which stream it uses.
    $ErrorActionPreference = 'Continue'
    & $FilePath @ArgumentList 2>&1 | ForEach-Object { $_.ToString() }
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $FilePath (exit $LASTEXITCODE)" }
}

$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
    if ($Stop) {
        Invoke-CheckedNative -FilePath 'docker' -ArgumentList @('compose', 'stop')
        exit 0
    }
    Invoke-CheckedNative -FilePath 'docker' -ArgumentList @('info', '--format', '{{.ServerVersion}}') | Out-Null
    $projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $projectPython)) {
        Invoke-CheckedNative -FilePath 'python' -ArgumentList @('-m', 'venv', '.venv')
    }
    Invoke-CheckedNative -FilePath $projectPython -ArgumentList @('-m', 'pip', 'install', '-r', 'requirements-app.lock')
    Invoke-CheckedNative -FilePath $projectPython -ArgumentList @('-m', 'pip', 'install', '--no-deps', '-e', '.')
    Invoke-CheckedNative -FilePath $projectPython -ArgumentList @('-m', 'driftwatch.application.cli', 'init-local')
    Invoke-CheckedNative -FilePath 'docker' -ArgumentList @('compose', 'up', '--build', '-d', '--wait')
    Write-Host 'DriftWatch: http://127.0.0.1:8010'
    Write-Host 'Use DRIFTWATCH_API_KEY from the ignored .env file to connect in the browser.'
    Write-Host 'Stop without removing data: .\scripts\dev.ps1 -Stop'
} finally {
    Pop-Location
}
