param([string]$In, [string]$OutPdf, [string]$OutPages)
# Word로 읽기 전용으로 열어 PDF로 내보내고, 제목 문단의 쪽 번호를 적는다. docx는 저장하지 않는다(다시 저장하면 기준본 스타일·글꼴 포함이 깨짐).
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($In, $false, $true)
  $d.Repaginate()
  $lines = New-Object System.Collections.Generic.List[string]
  foreach ($p in $d.Paragraphs) {
    $lv = $p.OutlineLevel
    if ($lv -ge 1 -and $lv -le 3) {
      $t = $p.Range.Text.Trim()
      $pg = $p.Range.Information(1)
      $lines.Add("$lv`t$pg`t$t")
    }
  }
  [IO.File]::WriteAllLines($OutPages, $lines, [Text.UTF8Encoding]::new($false))
  $d.ExportAsFixedFormat($OutPdf, 17)
  "pages: " + $d.ComputeStatistics(2)
  $d.Close(0)
} finally { $w.Quit() }
