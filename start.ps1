[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root
. (Join-Path $root 'scripts\Import-ForensicsEnv.ps1')
if (!(Test-Path '.env')) { throw 'Missing .env. Run .\setup.ps1 first.' }
Import-ForensicsEnv (Join-Path $root '.env')
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Missing Python environment. Run .\setup.ps1 first.' }
if (!(Test-Path (Join-Path $root 'frontend\node_modules\next\dist\bin\next'))) { throw 'Missing frontend dependencies. Run .\setup.ps1 first.' }
$env:PATH = "$(Join-Path $root '.venv\Scripts');$env:PATH"

docker compose -f (Join-Path $root 'docker-compose.yml') up -d db
if ($LASTEXITCODE -ne 0) { throw 'Could not start this project PostgreSQL service.' }
& $python -m alembic -c alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }

$runDir = Join-Path $root '.run'
New-Item -ItemType Directory -Path $runDir -Force | Out-Null
$backendLog = Join-Path $runDir 'backend.log'
$frontendLog = Join-Path $runDir 'frontend.log'
$backend = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000') -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput $backendLog -RedirectStandardError (Join-Path $runDir 'backend-error.log')
$frontendDir = Join-Path $root 'frontend'
$node = (Get-Command node).Source
$frontend = Start-Process -FilePath $node -ArgumentList @('node_modules/next/dist/bin/next','dev','-H','127.0.0.1') -WorkingDirectory $frontendDir -WindowStyle Hidden -PassThru -RedirectStandardOutput $frontendLog -RedirectStandardError (Join-Path $runDir 'frontend-error.log')
Set-Content -LiteralPath (Join-Path $runDir 'backend.pid') -Value $backend.Id
Set-Content -LiteralPath (Join-Path $runDir 'frontend.pid') -Value $frontend.Id

$apiReady = $false
$uiReady = $false
for ($i = 0; $i -lt 40; $i++) {
    if (!$apiReady) { try { $apiReady = (Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2).database -eq 'ok' } catch {} }
    if (!$uiReady) { try { $uiReady = (Invoke-WebRequest 'http://127.0.0.1:3000' -TimeoutSec 2).StatusCode -eq 200 } catch {} }
    if ($apiReady -and $uiReady) { break }
    Start-Sleep -Seconds 2
}
if (!$apiReady -or !$uiReady) {
    Write-Host "Backend log: $backendLog"
    Write-Host "Frontend log: $frontendLog"
    throw "Startup check failed (API ready=$apiReady, dashboard ready=$uiReady). Inspect .run logs."
}
Write-Host 'Backend:   http://127.0.0.1:8000'
Write-Host 'Dashboard: http://127.0.0.1:3000'
Write-Host "Logs:      $runDir"
Write-Host 'Run .\stop.ps1 to stop the API and dashboard. PostgreSQL remains running.'
