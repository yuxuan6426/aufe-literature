param(
    [ValidateSet('doctor','install','update')][string]$Mode = 'doctor',
    [string]$Workspace = (Join-Path $env:LOCALAPPDATA 'AUFE-Literature'),
    [string]$SkillPath,
    [string]$Python,
    [string]$RuntimePath
)
$ErrorActionPreference = 'Stop'
$Workspace = [IO.Path]::GetFullPath($Workspace)
if (-not $SkillPath) {
    $legacy = Join-Path $HOME '.codex/skills/aufe-literature'
    $modern = Join-Path $HOME '.agents/skills/aufe-literature'
    if ((Test-Path $legacy) -and (Test-Path $modern)) {
        throw 'Two AUFE installations exist. Select the active Skill with -SkillPath.'
    }
    $SkillPath = $modern
    if (Test-Path $legacy) { $SkillPath = $legacy }
}
$SkillPath = [IO.Path]::GetFullPath($SkillPath)
if ((Split-Path $SkillPath -Leaf) -ne 'aufe-literature') { throw 'Skill directory must be named aufe-literature.' }
$bindingName = '.env.aufe-install'
$binding = Join-Path $SkillPath $bindingName
$priorBinding = if (Test-Path -LiteralPath $binding) { Get-Content -Raw -LiteralPath $binding | ConvertFrom-Json }
if (-not $RuntimePath -and $priorBinding) { $RuntimePath = $priorBinding.runtime }
$runtime = if ($RuntimePath) { [IO.Path]::GetFullPath($RuntimePath) } else { Join-Path $Workspace 'runtime' }
$venv = Join-Path $runtime '.venv'
$exe = Join-Path $venv 'Scripts/python.exe'
$models = Join-Path $runtime 'models'
$toolDir = Join-Path $runtime 'tools'
$pandoc = Join-Path $toolDir 'pandoc.exe'
$dotenv = Join-Path $Workspace '.env'
$lockFile = Join-Path $PSScriptRoot 'requirements-windows.lock'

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
    $state = [ordered]@{workspace=$Workspace; runtime=$runtime; skill=$SkillPath; python=$false; dependencies=$false;
                       models=(Test-Models); pandoc=$false; skill_files=(Test-Path -LiteralPath (Join-Path $SkillPath 'SKILL.md'));
                       workspace_bound=$false; zhipu_ocr_key=$false}
    if (Test-Path -LiteralPath $exe) {
        & $exe -B -I -c "import sys,sysconfig; assert sys.version_info[:2]==(3,12) and sysconfig.get_platform()=='win-amd64'" 2>$null
        $state.python = $LASTEXITCODE -eq 0
        & $exe -B -I -c "import docling,rapidocr,pypdfium2,onnxruntime,PIL" 2>$null
        $state.dependencies = $LASTEXITCODE -eq 0
    }
    if (Test-Path -LiteralPath $pandoc) { $state.pandoc = @(& $pandoc --version)[0] -eq 'pandoc 3.9.0.2' }
    if (Test-Path -LiteralPath $binding) {
        $saved = Get-Content -Raw -LiteralPath $binding | ConvertFrom-Json
        $state.workspace_bound = $saved.workspace -eq $Workspace
    }
    if (Test-Path -LiteralPath $dotenv) {
        $state.zhipu_ocr_key = [bool](Select-String -LiteralPath $dotenv -Quiet -CaseSensitive -Pattern '^\s*(?:export\s+)?ZHIPU_API_KEY\s*=\s*(?:"[A-Za-z0-9._~+/-]+=*"|''[A-Za-z0-9._~+/-]+=*''|[A-Za-z0-9._~+/-]+=*)\s*$')
    }
    $state.zhipu_ocr_key = $state.zhipu_ocr_key -or $env:ZHIPU_API_KEY -cmatch '^[A-Za-z0-9._~+/-]+=*$'
    $state.local_ready = $state.python -and $state.dependencies -and $state.models -and $state.pandoc -and $state.skill_files -and $state.workspace_bound
    return $state
}

function Install-Tool($Name, $Url, $Hash) {
    $target = Join-Path $toolDir $Name
    if (Test-Path -LiteralPath $target) { return $target }
    $stage = Join-Path $runtime ("tool-" + [Guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $stage
    $zip = Join-Path $stage 'download.zip'
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $zip -TimeoutSec 180
    if ((Get-FileHash -LiteralPath $zip).Hash -ne $Hash) { throw "Checksum mismatch for $Name." }
    Expand-Archive -LiteralPath $zip -DestinationPath $stage
    $items = @(Get-ChildItem -LiteralPath $stage -Recurse -File -Filter $Name)
    if ($items.Count -ne 1) { throw "Expected one $Name in verified archive." }
    Move-Item -LiteralPath $items[0].FullName -Destination $target
    return $target
}

function Invoke-Step($Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$(Split-Path $Program -Leaf) failed: $($Arguments[0]) (exit $LASTEXITCODE)." }
}

function Install-Skill {
    $source = Join-Path $PSScriptRoot 'skill'
    if ($priorBinding -and $priorBinding.workspace -eq $Workspace -and $priorBinding.runtime -eq $runtime) {
        $sourceFiles = @(Get-ChildItem -LiteralPath $source -Recurse -File -Force)
        $installedFiles = @(Get-ChildItem -LiteralPath $SkillPath -Recurse -File -Force |
            Where-Object Name -ne $bindingName)
        if ($sourceFiles.Count -eq $installedFiles.Count) {
            $different = @($sourceFiles | Where-Object {
                $target = Join-Path $SkillPath $_.FullName.Substring($source.Length + 1)
                -not (Test-Path -LiteralPath $target) -or
                    (Get-FileHash -LiteralPath $_.FullName).Hash -ne (Get-FileHash -LiteralPath $target).Hash
            })
            if ($different.Count -eq 0) { return }
        }
    }
    $parent = Split-Path $SkillPath -Parent
    $null = New-Item -ItemType Directory -Force -Path $parent
    $stage = Join-Path $parent ('.aufe-stage-' + [Guid]::NewGuid().ToString('N'))
    Copy-Item -LiteralPath $source -Destination $stage -Recurse
    $metadata = @{workspace=$Workspace; runtime=$runtime; release='0.2.0'}
    $metadata | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stage $bindingName) -Encoding UTF8
    $backup = $null
    if (Test-Path -LiteralPath $SkillPath) {
        $backupHome = Join-Path (Split-Path $parent -Parent) '.aufe-skill-backups'
        $backup = Join-Path $backupHome ([Guid]::NewGuid().ToString('N'))
        $null = New-Item -ItemType Directory -Force -Path (Split-Path $backup -Parent)
        Move-Item -LiteralPath $SkillPath -Destination $backup
    }
    try { Move-Item -LiteralPath $stage -Destination $SkillPath }
    catch {
        if ($backup -and -not (Test-Path -LiteralPath $SkillPath)) {
            Move-Item -LiteralPath $backup -Destination $SkillPath
        }
        throw
    }
}

if ($Mode -eq 'doctor') {
    Get-Status | ConvertTo-Json
    exit 0
}
if ($env:OS -ne 'Windows_NT' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'Run the bootstrap from 64-bit PowerShell on Windows x64.'
}
if ((Test-Path -LiteralPath $SkillPath) -and -not (Test-Path -LiteralPath $binding)) {
    $known = Test-Path -LiteralPath (Join-Path $SkillPath 'SKILL.md')
    if (-not $known -or (Get-Content -Raw -LiteralPath (Join-Path $SkillPath 'SKILL.md')) -notmatch '(?m)^name: aufe-literature\s*$') {
        throw 'Existing unmanaged Skill directory. Choose a verified Skill location.'
    }
    if ($Mode -ne 'update') { throw 'Existing AUFE Skill found. Use setup.ps1 update to retain a backup.' }
}
if ((Test-Path -LiteralPath $binding) -and -not (Get-Status).workspace_bound) {
    throw 'Existing installation is bound to a different workspace. Use the original workspace or an isolated -SkillPath.'
}
$null = New-Item -ItemType Directory -Force -Path $toolDir,(Join-Path $Workspace 'work')
if (-not (Test-Path -LiteralPath $dotenv)) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot '.env.example') -Destination $dotenv }
$env:UV_CACHE_DIR = Join-Path $runtime 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $runtime 'python'
$env:HF_HOME = Join-Path $runtime 'hf-cache'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$uv = Install-Tool 'uv.exe' 'https://github.com/astral-sh/uv/releases/download/0.13.6/uv-x86_64-pc-windows-msvc.zip' 'a2a8820d5eea32f08ef467ef3b7f66883a9b076d5737a2fc2fbb5f458d1bb50f'
if (@(& $uv --version)[0] -notmatch '^uv 0\.13\.6\b') { throw 'Expected uv 0.13.6.' }
$null = Install-Tool 'pandoc.exe' 'https://github.com/jgm/pandoc/releases/download/3.9.0.2/pandoc-3.9.0.2-windows-x86_64.zip' 'c97542f2800f446e788d9f74237856d995421ad1bb3cc8324286840c5f272d3a'
if (-not (Test-Path -LiteralPath $exe)) {
    if ($Python) {
        Invoke-Step $Python @('-B','-I','-c',"import sys,sysconfig; assert sys.version_info[:2]==(3,12) and sysconfig.get_platform()=='win-amd64'")
        Invoke-Step $uv @('venv','--python',$Python,$venv)
    } else {
        Invoke-Step $uv @('python','install','3.12.14','--no-bin')
        Invoke-Step $uv @('venv','--managed-python','--python','3.12.14',$venv)
    }
}
Invoke-Step $uv @('pip','sync','--python',$exe,'--strict','--require-hashes','--only-binary',':all:','--link-mode','copy',$lockFile)
if (-not (Test-Models)) {
    Invoke-Step (Join-Path $venv 'Scripts/docling-tools.exe') @('models','download','--output-dir',$models,
        '--rapidocr-backend-lang','onnxruntime:ch','layout','tableformer','code_formula','rapidocr')
}
if (-not (Test-Models)) { throw 'Model preparation is incomplete. Fix model access and rerun setup.' }
$modelReceipt = Join-Path $runtime 'model-receipt.json'
if (-not (Test-Path -LiteralPath $modelReceipt)) {
    $weights = Get-ChildItem -LiteralPath $models -Recurse -File | Where-Object Extension -in '.safetensors','.onnx'
    @($weights | ForEach-Object {
        [ordered]@{file=$_.FullName.Substring($models.Length+1); bytes=$_.Length;
                   sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
    }) | ConvertTo-Json | Set-Content -LiteralPath $modelReceipt -Encoding UTF8
}
Install-Skill
$status = Get-Status
$status | ConvertTo-Json
if (-not $status.local_ready) { exit 2 }
