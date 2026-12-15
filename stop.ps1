[CmdletBinding()]
param([switch]$StopDatabase)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$runDir = Join-Path $root '.run'
foreach ($service in @('backend','frontend')) {
    $pidFile = Join-Path $runDir "$service.pid"
    if (!(Test-Path -LiteralPath $pidFile)) { continue }
    $processId = 0
    if ([int]::TryParse((Get-Content -LiteralPath $pidFile -Raw).Trim(), [ref]$processId)) {
        $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($proc) {
            $expectedName = if ($service -eq 'backend') { 'python' } else { 'node' }
            if ($proc.ProcessName -eq $expectedName) { Stop-Process -Id $processId -Force }
        }
    }
    Remove-Item -LiteralPath $pidFile -Force
}
if ($StopDatabase) {
    docker compose -f (Join-Path $root 'docker-compose.yml') stop db
    if ($LASTEXITCODE -ne 0) { throw 'Could not stop this project PostgreSQL service.' }
}
Write-Host 'Project API and dashboard stopped. PostgreSQL was left running unless -StopDatabase was supplied.'
