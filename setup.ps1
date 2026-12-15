[CmdletBinding()]
param([switch]$SkipFrontend)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root
. (Join-Path $root 'scripts\Import-ForensicsEnv.ps1')

foreach ($tool in @('docker', 'py', 'node', 'npm')) {
    if (!(Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Required command '$tool' was not found. Install it using its official installer, then rerun setup.ps1."
    }
}
if (!(Test-Path '.env')) { Copy-Item '.env.example' '.env' }
Import-ForensicsEnv (Join-Path $root '.env')

docker info *> $null
if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is not available. Start Docker Desktop and rerun setup.ps1.' }

if (!(Test-Path '.venv\Scripts\python.exe')) { py -3 -m venv .venv }
$python = Join-Path $root '.venv\Scripts\python.exe'
& $python -m pip install -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
$env:PATH = "$(Join-Path $root '.venv\Scripts');$env:PATH"

docker compose -f (Join-Path $root 'docker-compose.yml') up -d db
if ($LASTEXITCODE -ne 0) { throw 'Could not start this project PostgreSQL service.' }
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    docker compose -f (Join-Path $root 'docker-compose.yml') exec -T db pg_isready -U forensics -d forensics *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}
if (!$ready) { throw 'PostgreSQL did not become ready within 60 seconds.' }
& $python -m alembic -c alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }

if (!$SkipFrontend) {
    Push-Location (Join-Path $root 'frontend')
    try {
        npm install
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    } finally { Pop-Location }
}

try {
    $ollama = Invoke-RestMethod -Uri "$($env:OLLAMA_BASE_URL.TrimEnd('/'))/api/tags" -TimeoutSec 3
    if ($ollama.models.name -contains $env:OLLAMA_MODEL) { Write-Host "Ollama model ready: $($env:OLLAMA_MODEL)" }
    else { Write-Warning "Ollama is running but '$($env:OLLAMA_MODEL)' is not listed. Simulator mode remains available." }
} catch { Write-Warning 'Ollama did not respond during setup. Simulator mode remains available.' }
Write-Host 'Setup complete. Run .\start.ps1 to launch the API and dashboard.'
