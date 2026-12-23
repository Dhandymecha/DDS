param([string]$Pptx, [string]$OutDir, [int]$W = 1920, [string]$Only = '')
# qa_report.py가 부르는 PowerPoint 쪽 검사: PNG 내보내기, 표 높이, 겹침, 바닥 침범, 글 넘침, 글꼴.
# 다른 사람이 쓰는 PowerPoint를 닫지 않도록 Quit을 부르지 않고 자기가 연 파일만 닫는다.
$ErrorActionPreference = 'Stop'
$Pptx = (Resolve-Path $Pptx).Path; New-Item -ItemType Directory -Force $OutDir | Out-Null; $OutDir = (Resolve-Path $OutDir).Path
$pp = New-Object -ComObject PowerPoint.Application
$pres = $pp.Presentations.Open($Pptx, -1, 0, 0)
$out = New-Object System.Collections.Generic.List[string]
function Tail($tr, $where) {
  $pc = $tr.Paragraphs().Count; if ($tr.Lines().Count -le $pc) { return }
  for ($p = 1; $p -le $pc; $p++) { $pa = $tr.Paragraphs($p); $n = $pa.Lines().Count
    if ($n -gt 1) { $l = $pa.Lines($n).Text.Trim(); if ($l.Length -le 4) { $out.Add("$where 끝줄 외톨이 [$l]: $($pa.Text.Trim())") } } }
}
try {
$lim = $pres.PageSetup.SlideHeight * 52.75 / 56.25
$pick = if ($Only) { $Only -split ',' | % { [int]$_ } } else { 1..$pres.Slides.Count }
foreach ($i in $pick) {
  $sl = $pres.Slides($i); $sl.Export((Join-Path $OutDir ('{0:D2}.png' -f $i)), 'PNG', $W, [int]($W * 9 / 16))
  $box = @()
  foreach ($s in $sl.Shapes) {
    $nm = $s.Name; $h = $s.Height; $w0 = $s.Width; $l0 = $s.Left
    if ($s.HasTable) {
      $tb = $s.Table; $h = 0; for ($r = 1; $r -le $tb.Rows.Count; $r++) { $h += $tb.Rows($r).Height }
      $out.Add("TBL|$i|$nm|$([math]::Round($h,1))")
      if ($s.Top + $h -gt $lim) { $out.Add(("[{0}] 바닥 침범: {1} {2:N0}>{3:N0}" -f $i, $nm, ($s.Top + $h), $lim)) }
      $cn = $tb.Columns.Count; $cols = if ($cn -gt 12) { @(1, 2, 3, 4, ($cn - 1), $cn) } else { 1..$cn }
      for ($r = 1; $r -le $tb.Rows.Count; $r++) { foreach ($c in $cols) { $f = $tb.Cell($r, $c).Shape.TextFrame; if ($f.HasText) { Tail $f.TextRange "[$i] $nm ($r,$c)" } } }
    } elseif ($s.HasTextFrame -and $s.TextFrame.HasText) {
      $tr = $s.TextFrame.TextRange; Tail $tr "[$i] $nm"
      if ($tr.BoundHeight -gt $h + 2) { $out.Add(("[{0}] 글 넘침: {1} {2:N0}>{3:N0}" -f $i, $nm, $tr.BoundHeight, $h)) }
      $h = $tr.BoundHeight; $l0 = $tr.BoundLeft; $w0 = $tr.BoundWidth
    } elseif (-not $s.HasChart) { continue }
    if ($nm -match '위험|이슈 \d|단계|마일스톤 |조직|사진') { continue }
    $box += , @($nm, $l0, $s.Top, ($l0 + $w0), ($s.Top + $h), [bool]$s.HasChart)
  }
  for ($a = 0; $a -lt $box.Count; $a++) { for ($b = $a + 1; $b -lt $box.Count; $b++) { $p = $box[$a]; $q = $box[$b]
    if (($p[5] -and $p[0] -like '간트*') -or ($q[5] -and $q[0] -like '간트*')) { continue }
    $ox = [math]::Min($p[3], $q[3]) - [math]::Max($p[1], $q[1]); $oy = [math]::Min($p[4], $q[4]) - [math]::Max($p[2], $q[2])
    if ($ox -gt 2 -and $oy -gt 2) { $out.Add(("[{0}] 겹침 {1:N0}x{2:N0}: {3} / {4}" -f $i, $ox, $oy, $p[0], $q[0])) } } }
}
$f = @(); for ($i = 1; $i -le $pres.Fonts.Count; $i++) { $f += $pres.Fonts($i).Name }
$hid = @(1..$pres.Slides.Count | ? { $pres.Slides($_).SlideShowTransition.Hidden })
$out.Add("INFO|쪽 $($pres.Slides.Count) / 글꼴 $($f -join ',') / 숨김 $($hid -join ',')")
} finally { $pres.Close() }
[IO.File]::WriteAllLines((Join-Path $OutDir 'qa.txt'), $out)
