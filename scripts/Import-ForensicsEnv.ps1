function Import-ForensicsEnv {
    param([Parameter(Mandatory=$true)][string]$Path)
    if (!(Test-Path -LiteralPath $Path)) { throw "Environment file not found: $Path" }
    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmed = $line.Trim()
        if (!$trimmed -or $trimmed.StartsWith('#')) { continue }
        if ($trimmed -match '^([^=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim().Trim('"').Trim("'")
            [Environment]::SetEnvironmentVariable($name, $value, 'Process')
        }
    }
    if (!$env:DATABASE_URL) { $env:DATABASE_URL = 'postgresql+psycopg://forensics:forensics@localhost:5433/forensics' }
    if (!$env:OLLAMA_BASE_URL) { $env:OLLAMA_BASE_URL = 'http://localhost:11434' }
    if (!$env:OLLAMA_MODEL) { $env:OLLAMA_MODEL = 'qwen2.5:7b' }
    if (!$env:NEXT_PUBLIC_API_URL) { $env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8000' }
}
