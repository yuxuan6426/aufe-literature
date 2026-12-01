param([Parameter(ValueFromRemainingArguments=$true)][string[]]$AufeArgs)
$ErrorActionPreference = 'Stop'
$workspace = $env:AUFE_WORKSPACE
$binding = Join-Path (Split-Path $PSScriptRoot -Parent) '.env.aufe-install'
$installed = if (Test-Path -LiteralPath $binding) {
    Get-Content -LiteralPath $binding -Raw | ConvertFrom-Json
}
if (-not $workspace) {
    if ($installed) {
        $workspace = $installed.workspace
    } else {
        $workspace = (Get-Location).Path
    }
}
$workspace = [IO.Path]::GetFullPath($workspace)
$runtime = Join-Path $workspace 'runtime'
if ($installed -and $installed.workspace -eq $workspace -and $installed.runtime) {
    $runtime = $installed.runtime
}
$python = $env:AUFE_PYTHON
if (-not $python) {
    $python = Join-Path $runtime '.venv/Scripts/python.exe'
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Run setup.ps1 install in the repository or set AUFE_PYTHON to a compatible interpreter.'
}
$env:AUFE_WORKSPACE = $workspace
if (-not $env:AUFE_PANDOC) {
    $pandoc = Join-Path $runtime 'tools/pandoc.exe'
    if (Test-Path -LiteralPath $pandoc) { $env:AUFE_PANDOC = $pandoc }
}
if (-not $env:AUFE_MODELS) {
    $models = Join-Path $runtime 'models'
    if (Test-Path -LiteralPath $models) { $env:AUFE_MODELS = $models }
}
& $python -X utf8 -B (Join-Path $PSScriptRoot 'aufe.py') @AufeArgs
exit $LASTEXITCODE
