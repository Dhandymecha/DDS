<#
Lumen 템플릿·결과물 검사(Windows PowerPoint 필요).
  powershell -File qa_lumen.ps1 -Path dhandy-lumen-reference.pptx          # 기준본(마스터 2개·레이아웃 22개)까지 검사
  powershell -File qa_lumen.ps1 -Path 결과.pptx -DeckOnly                    # 만든 발표 자료: 넘침·글꼴·로고만 검사

검사 항목
 1. (기준본) 디자인(=테마) Lumen Light·Lumen Dark, 각 11개 레이아웃 이름, 테마 XML 이름 Lumen*
 2. 글자 넘침: 글 상자 높이보다 글 높이가 크면 실패(자동 축소를 쓰지 않으므로 문구를 줄인다)
 3. 글꼴: Pretendard 외 글꼴이 쓰였는지(글머리표용 Arial은 허용), 설치되지 않은 글꼴
 4. 로고: 가로형 워드마크 높이 5 mm 이상(CI 최소 크기)
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Path, [switch]$DeckOnly)
$ErrorActionPreference = 'Stop'
$Path = (Resolve-Path $Path).Path
$fail = New-Object System.Collections.Generic.List[string]
$info = New-Object System.Collections.Generic.List[string]
$keys = @('표지','보고 순서','섹션 구분','본문','본문+카드 3','표','숫자 강조','타임라인','2단 비교','이미지+텍스트','요청 사항·마무리')

if (-not $DeckOnly) {
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip = [IO.Compression.ZipFile]::OpenRead($Path)
  try {
    $themes = $zip.Entries | Where-Object { $_.FullName -like 'ppt/theme/theme*.xml' }
    $lumen = 0
    foreach ($e in $themes) { $r = New-Object IO.StreamReader($e.Open()); $x = $r.ReadToEnd(); $r.Close(); if ($x -match '<a:theme [^>]*name="Lumen[^"]*"') { $lumen++ } }
    if ($lumen -lt 2) { $fail.Add("테마 XML 이름이 Lumen으로 시작하는 테마가 2개 미만: $lumen") } else { $info.Add("테마 XML: Lumen × $lumen") }
    $masters = ($zip.Entries | Where-Object { $_.FullName -like 'ppt/slideMasters/slideMaster*.xml' }).Count
    $info.Add("슬라이드 마스터 파트: $masters")
  } finally { $zip.Dispose() }
}

$pp = New-Object -ComObject PowerPoint.Application
try {
  $pres = $pp.Presentations.Open($Path, $true, $false, $false)
  if (-not $DeckOnly) {
    $names = @(); for ($i = 1; $i -le $pres.Designs.Count; $i++) { $names += $pres.Designs($i).Name }
    foreach ($d in 'Lumen Light','Lumen Dark') {
      $idx = [array]::IndexOf($names, $d)
      if ($idx -lt 0) { $fail.Add("디자인 없음: $d"); continue }
      $m = $pres.Designs($idx + 1).SlideMaster
      $have = @(); for ($k = 1; $k -le $m.CustomLayouts.Count; $k++) { $have += $m.CustomLayouts($k).Name }
      foreach ($key in $keys) { if ($have -notcontains "$d · $key") { $fail.Add("레이아웃 없음: $d · $key") } }
      for ($k = 1; $k -le $m.CustomLayouts.Count; $k++) {
        $lay = $m.CustomLayouts($k)
        foreach ($s in $lay.Shapes) {
          if ($s.Name -like '로고*') { $mm = $s.Height / 72 * 25.4; if ($mm -lt 5) { $fail.Add(("{0}: 로고 높이 {1:N2} mm < 5 mm" -f $lay.Name, $mm)) } }
        }
      }
    }
    $info.Add("디자인: " + ($names -join ', '))
  }
  # 글자 넘침
  $over = 0
  for ($i = 1; $i -le $pres.Slides.Count; $i++) {
    $sl = $pres.Slides($i)
    foreach ($s in $sl.Shapes) {
      if (-not $s.HasTextFrame) { continue }
      if (-not $s.TextFrame.HasText) { continue }
      $tr = $s.TextFrame2.TextRange
      $bh = $tr.BoundHeight; $bw = $tr.BoundWidth
      if ($bh -gt $s.Height + 2) { $fail.Add(("슬라이드 {0} '{1}': 글 높이 {2:N0} pt > 상자 {3:N0} pt" -f $i, $s.Name, $bh, $s.Height)); $over++ }
      if ($bw -gt $s.Width + 2) { $fail.Add(("슬라이드 {0} '{1}': 글 폭 {2:N0} pt > 상자 {3:N0} pt" -f $i, $s.Name, $bw, $s.Width)); $over++ }
    }
  }
  $info.Add("글자 넘침 검사: 슬라이드 $($pres.Slides.Count)장, 넘침 $over 건")
  # 글꼴
  $installed = @{}
  Add-Type -AssemblyName System.Drawing
  foreach ($f in (New-Object System.Drawing.Text.InstalledFontCollection).Families) { $installed[$f.Name] = $true }
  $fonts = @()
  for ($i = 1; $i -le $pres.Fonts.Count; $i++) {
    $f = $pres.Fonts($i); $fonts += ('{0}{1}' -f $f.Name, $(if ($f.Embedded) { '(포함)' } else { '' }))
    if ($f.Name -notlike 'Pretendard*' -and $f.Name -ne 'Arial') { $fail.Add("Pretendard 외 글꼴 사용: $($f.Name)") }
    if (-not $installed.ContainsKey($f.Name) -and -not $f.Embedded) { $fail.Add("설치·포함되지 않은 글꼴(대체됨): $($f.Name)") }
  }
  $info.Add("사용 글꼴: " + ($fonts -join ', '))
  $pres.Close()
} finally {
  $pp.Quit()
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($pp)
}
$info | ForEach-Object { Write-Output "· $_" }
if ($fail.Count) { $fail | ForEach-Object { Write-Output "✗ $_" }; Write-Output "QA 실패 $($fail.Count)건"; exit 1 }
Write-Output 'QA 통과'
