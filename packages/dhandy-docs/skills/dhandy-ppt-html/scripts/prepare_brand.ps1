[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$TemplatePptx,
    [Parameter(Mandatory)][string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$template = (Resolve-Path -LiteralPath $TemplatePptx).ProviderPath
New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
$output = (Resolve-Path -LiteralPath $OutputDirectory).ProviderPath
$temp = Join-Path ([IO.Path]::GetTempPath()) ("dds-brand-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $temp | Out-Null
$app = New-Object -ComObject PowerPoint.Application
$deck = $null
try {
    $deck = $app.Presentations.Open($template, 0, -1, 0)
    if ($deck.Slides.Count -lt 4 -or [Math]::Abs($deck.PageSetup.SlideWidth / $deck.PageSetup.SlideHeight - 16/9) -gt .001) {
        throw '단디메카 F_251031의 16:9 기준본을 지정하세요.'
    }

    foreach ($number in @(1, 4)) {
        $slide = $deck.Slides.Item($number)
        for ($i = $slide.Shapes.Count; $i -ge 1; $i--) { $slide.Shapes.Item($i).Delete() }
        $slide.Export((Join-Path $temp "brand-$number.png"), 'PNG', 1600, 900)
    }
    Copy-Item -LiteralPath (Join-Path $temp 'brand-1.png') -Destination (Join-Path $output 'brand-cover.png')
    $source = [Drawing.Bitmap]::new((Join-Path $temp 'brand-4.png'))
    try {
        $header = $source.Clone([Drawing.Rectangle]::new(0,0,1600,78), $source.PixelFormat)
        try { $header.Save((Join-Path $output 'brand-bar.png'), [Drawing.Imaging.ImageFormat]::Png) }
        finally { $header.Dispose() }
    } finally { $source.Dispose() }
    Write-Output $output
} finally {
    if ($deck) { $deck.Saved = -1; $deck.Close() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
    foreach ($number in @(1, 4)) {
        $file = Join-Path $temp "brand-$number.png"
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    Remove-Item -LiteralPath $temp
}
