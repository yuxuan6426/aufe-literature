param([Parameter(ValueFromRemainingArguments=$true)][string[]]$AufeArgs)
$ErrorActionPreference = 'Stop'
$python = $env:AUFE_PYTHON
if (-not $python) {
    $python = 'D:/SkillWorkspaces/aufe-literature/runtime/.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        $python = 'D:/SkillWorkspaces/paper-research/runtime/.venv/Scripts/python.exe'
    }
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Set AUFE_PYTHON to a Python environment with the documented AUFE dependencies.'
}
& $python -X utf8 -B (Join-Path $PSScriptRoot 'aufe.py') @AufeArgs
exit $LASTEXITCODE
