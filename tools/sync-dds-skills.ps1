[CmdletBinding()]
param([string]$GitExecutable = 'git')

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$git = (Get-Command $GitExecutable -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source

function Invoke-DdsGit {
    param([string[]]$GitArguments)
    $output = & $git -C $repo @GitArguments
    if ($LASTEXITCODE -ne 0) {
        throw "DDS 동기화 중 git $($GitArguments[0]) 실패"
    }
    $output
}

$branch = Invoke-DdsGit -GitArguments @('branch','--show-current')
if ($branch -ne 'main') { throw 'DDS main 체크아웃에서 실행하세요.' }
$dirty = Invoke-DdsGit -GitArguments @('status','--porcelain')
if ($dirty) { throw 'DDS에 작업 중인 변경이 있습니다. 깨끗한 main 체크아웃에서 실행하세요.' }
Invoke-DdsGit -GitArguments @('pull','--ff-only','origin','main')

$revision = Invoke-DdsGit -GitArguments @('rev-parse','--short','HEAD')
Write-Output "DDS main $revision"
$catalog = Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $repo '.agents/plugins/marketplace.json') | ConvertFrom-Json
foreach ($entry in $catalog.plugins) {
    $plugin = Join-Path $repo $entry.source.path
    $manifest = Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $plugin '.codex-plugin/plugin.json') | ConvertFrom-Json
    $skillRoot = Join-Path $plugin $manifest.skills
    Get-ChildItem -Directory -LiteralPath $skillRoot | ForEach-Object {
        $skill = Join-Path $_.FullName 'SKILL.md'
        if (Test-Path -LiteralPath $skill) {
            Write-Output ("{0} {1} · {2}" -f $manifest.name,$manifest.version,$skill)
        }
    }
}
