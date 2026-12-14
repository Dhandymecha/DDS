<#
Lumen 템플릿 조립(Windows PowerPoint 필요).
build_lumen.py가 만든 lumen-light.pptx·lumen-dark.pptx를 한 파일(마스터 2개: Lumen Light / Lumen Dark)로 합쳐
  - dhandy-lumen-reference.pptx : 견본 22장(라이트 11 + 다크 11)
  - dhandy-lumen.potx           : 같은 마스터·레이아웃, 슬라이드 없음
  - 미리보기 PNG(레이아웃별)    : -PreviewDir
를 만든다. -EmbedFonts를 주면 사용한 글꼴(Pretendard)을 파일에 포함한다(설치된 글꼴이 포함 허용일 때).

  powershell -File assemble_lumen.ps1 -Light lumen-light.pptx -Dark lumen-dark.pptx -OutDir ..\assets -PreviewDir ..\assets\layouts -EmbedFonts
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$Light,
  [Parameter(Mandatory)][string]$Dark,
  [Parameter(Mandatory)][string]$OutDir,
  [string]$PreviewDir,
  [switch]$EmbedFonts
)
$ErrorActionPreference = 'Stop'
$Light = (Resolve-Path $Light).Path; $Dark = (Resolve-Path $Dark).Path
New-Item -ItemType Directory -Force $OutDir | Out-Null
$OutDir = (Resolve-Path $OutDir).Path
$ref = Join-Path $OutDir 'dhandy-lumen-reference.pptx'
$potx = Join-Path $OutDir 'dhandy-lumen.potx'
$work = Join-Path $env:TEMP ("lumen-assemble-" + [guid]::NewGuid().ToString('N') + '.pptx')
Copy-Item $Light $work -Force

$pp = New-Object -ComObject PowerPoint.Application
try {
  $pres = $pp.Presentations.Open($work, $false, $false, $false)
  $nLight = $pres.Slides.Count
  $null = $pres.Slides.InsertFromFile($Dark, $nLight)
  $null = $pres.Designs.Load($Dark)
  if ($pres.Designs.Count -ne 2) { throw "디자인 수가 2가 아닙니다: $($pres.Designs.Count)" }
  $pres.Designs(1).Name = 'Lumen Light'
  $pres.Designs(2).Name = 'Lumen Dark'
  $dm = $pres.Designs(2).SlideMaster
  # 다크 견본 슬라이드는 레이아웃과 같은 순서로 만들어져 있다: j번째 다크 슬라이드 → 다크 마스터 j번째 레이아웃
  for ($i = $nLight + 1; $i -le $pres.Slides.Count; $i++) {
    $pres.Slides($i).CustomLayout = $dm.CustomLayouts($i - $nLight)
  }
  for ($i = 1; $i -le $pres.Slides.Count; $i++) {
    $d = if ($i -le $nLight) { 'Lumen Light' } else { 'Lumen Dark' }
    if (-not $pres.Slides($i).CustomLayout.Name.StartsWith($d)) { throw "슬라이드 $i 레이아웃 불일치: $($pres.Slides($i).CustomLayout.Name)" }
  }
  $pres.Designs(1).Preserved = -1; $pres.Designs(2).Preserved = -1
  if ($PreviewDir) {
    New-Item -ItemType Directory -Force $PreviewDir | Out-Null
    $PreviewDir = (Resolve-Path $PreviewDir).Path
    for ($i = 1; $i -le $pres.Slides.Count; $i++) {
      $name = $pres.Slides($i).CustomLayout.Name -replace '[ ·+]', '' -replace '[\\/:*?"<>|]', ''
      $pres.Slides($i).Export((Join-Path $PreviewDir ('{0:D2}-{1}.png' -f $i, $name)), 'PNG', 1920, 1080)
    }
  }
  $embed = if ($EmbedFonts) { -1 } else { 0 }
  if (Test-Path $ref) { Remove-Item $ref -Force }
  $pres.SaveAs($ref, 24, $embed)          # ppSaveAsOpenXMLPresentation
  while ($pres.Slides.Count -gt 0) { $pres.Slides(1).Delete() }
  if (Test-Path $potx) { Remove-Item $potx -Force }
  $pres.SaveAs($potx, 26, $embed)         # ppSaveAsOpenXMLTemplate
  $pres.Close()
} finally {
  $pp.Quit()
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($pp)
  Remove-Item $work -Force -ErrorAction SilentlyContinue
}
Write-Output "reference: $ref"
Write-Output "template : $potx"
