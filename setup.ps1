param(
    [ValidateSet('doctor','install','update')][string]$Mode = 'doctor',
    [string]$Workspace = (Join-Path $env:LOCALAPPDATA 'ChinaUni-Literature'),
    [string]$SkillPath,
    [string]$Python,
    [string]$RuntimePath
)
$ErrorActionPreference = 'Stop'
$Workspace = [IO.Path]::GetFullPath($Workspace)
if (-not $SkillPath) {
    $SkillPath = Join-Path $HOME '.agents/skills/china-uni-literature'
}
$SkillPath = [IO.Path]::GetFullPath($SkillPath)
if ((Split-Path $SkillPath -Leaf) -notin @('china-uni-literature', 'aufe-literature')) {
    throw 'Skill directory must be named china-uni-literature (or legacy aufe-literature).'
}
$bindingName = '.env.skill-install'
$binding = Join-Path $SkillPath $bindingName
$priorBinding = if (Test-Path -LiteralPath $binding) { Get-Content -Raw -LiteralPath $binding | ConvertFrom-Json }
if (-not $RuntimePath -and $priorBinding) { $RuntimePath = $priorBinding.runtime }
$runtime = if ($RuntimePath) { [IO.Path]::GetFullPath($RuntimePath) } else { Join-Path $Workspace 'runtime' }
$venv = Join-Path $runtime '.venv'
$exe = if (Test-Path -LiteralPath (Join-Path $venv 'python.exe')) { Join-Path $venv 'python.exe' } else { Join-Path $venv 'Scripts/python.exe' }
$condaExe = 'C:\ProgramData\miniconda3\python.exe'
$models = Join-Path $runtime 'models'
$toolDir = Join-Path $runtime 'tools'
$pandoc = if (Test-Path -LiteralPath (Join-Path $toolDir 'pandoc.exe')) { Join-Path $toolDir 'pandoc.exe' } else { (Get-Command pandoc -ErrorAction SilentlyContinue).Source }
$dotenv = if (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.env')) { Join-Path $PSScriptRoot '.env' } else { Join-Path $Workspace '.env' }
$lockFile = Join-Path $PSScriptRoot 'requirements-windows.lock'
$cliDist = Join-Path $PSScriptRoot 'dist/cli.js'

function Test-Models {
    $members = @(
        'docling-project--docling-layout-heron/config.json',
        'docling-project--docling-layout-heron/model.safetensors',
        'docling-project--docling-models/model_artifacts/tableformer/accurate/tableformer_accurate.safetensors',
        'docling-project--CodeFormulaV2/config.json',
        'docling-project--CodeFormulaV2/model.safetensors'
    )
    foreach ($member in $members) {
        $file = Get-Item -LiteralPath (Join-Path $models $member) -ErrorAction SilentlyContinue
        if (-not $file -or $file.Length -lt 1) { return $false }
    }
    $ocr = @(Get-ChildItem -LiteralPath (Join-Path $models 'RapidOcr') -Recurse -File -Filter '*.onnx' -ErrorAction SilentlyContinue)
    return $ocr.Count -ge 3
}

function Get-Status {
    $nodeOk = $false
    if (Get-Command node -ErrorAction SilentlyContinue) {
        $ver = (& node -v) -replace '^v',''
        $nodeOk = ([int]($ver.Split('.')[0])) -ge 22
    }
    $activePy = if (Test-Path -LiteralPath $exe) { $exe } elseif (Test-Path -LiteralPath $condaExe) { $condaExe } else { '' }
    $pyOk = [bool]$activePy
    $pandocOk = $false
    if ($pandoc -and (Test-Path -LiteralPath $pandoc)) {
        $pandocOk = @(& $pandoc --version)[0] -eq 'pandoc 3.9.0.2'
    }
    $zhipuOk = $false
    if (Test-Path -LiteralPath $dotenv) {
        $zhipuOk = [bool](Select-String -LiteralPath $dotenv -Quiet -CaseSensitive -Pattern '^\s*(?:export\s+)?ZHIPU_API_KEY\s*=\s*(?:"[A-Za-z0-9._~+/-]+=*"|''[A-Za-z0-9._~+/-]+=*''|[A-Za-z0-9._~+/-]+=*)\s*$')
    }
    $zhipuOk = $zhipuOk -or ($env:ZHIPU_API_KEY -cmatch '^[A-Za-z0-9._~+/-]+=*$')
    return [ordered]@{
        workspace = $Workspace
        runtime = $runtime
        skill = $SkillPath
        node_ready = $nodeOk
        cli_built = (Test-Path -LiteralPath $cliDist)
        python = $pyOk
        python_executable = $activePy
        local_models = (Test-Models)
        pandoc = $pandocOk
        skill_files = (Test-Path -LiteralPath (Join-Path $SkillPath 'SKILL.md'))
        zhipu_ocr_key = $zhipuOk
        cloud_ready = ($nodeOk -and (Test-Path -LiteralPath $cliDist) -and $pyOk -and $pandocOk -and $zhipuOk)
    }
}

function Invoke-Step($Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$(Split-Path $Program -Leaf) failed: $($Arguments[0]) (exit $LASTEXITCODE)." }
}

function Install-Skill {
    $source = Join-Path $PSScriptRoot 'skills/china-uni-literature'
    $parent = Split-Path $SkillPath -Parent
    $null = New-Item -ItemType Directory -Force -Path $parent
    $stage = Join-Path $parent ('.china-uni-stage-' + [Guid]::NewGuid().ToString('N'))
    Copy-Item -LiteralPath $source -Destination $stage -Recurse
    $metadata = @{workspace=$Workspace; runtime=$runtime; release='0.8.4'}
    $metadata | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stage $bindingName) -Encoding UTF8
    if (Test-Path -LiteralPath $SkillPath) {
        $backupHome = Join-Path (Split-Path $parent -Parent) '.aufe-skill-backups'
        $backup = Join-Path $backupHome ([Guid]::NewGuid().ToString('N'))
        $null = New-Item -ItemType Directory -Force -Path (Split-Path $backup -Parent)
        Move-Item -LiteralPath $SkillPath -Destination $backup
    }
    Move-Item -LiteralPath $stage -Destination $SkillPath
}

if ($Mode -eq 'doctor') {
    Get-Status | ConvertTo-Json
    exit 0
}

$npmCmd = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (-not $npmCmd) { throw 'Node.js >= 22 and npm are required.' }
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'node_modules'))) {
        Invoke-Step $npmCmd @('install', '--no-audit', '--no-fund')
    }
    Invoke-Step $npmCmd @('run', 'build')
} finally {
    Pop-Location
}

$null = New-Item -ItemType Directory -Force -Path (Join-Path $Workspace 'work')
if (-not (Test-Path -LiteralPath (Join-Path $Workspace '.env'))) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '.env.example') -Destination (Join-Path $Workspace '.env')
}
Install-Skill
Get-Status | ConvertTo-Json
