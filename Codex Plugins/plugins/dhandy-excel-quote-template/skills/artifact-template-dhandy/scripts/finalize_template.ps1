param(
    [string]$Source,
    [Parameter(Mandatory = $true)][string]$Artifact,
    [Parameter(Mandatory = $true)][string]$Output,
    [Parameter(Mandatory = $true)][string]$NativePdf,
    [switch]$RestorePageSetupFromSource,
    [int]$DetailLastRow = 47,
    [int]$DetailVatRow = 41,
    [int]$DetailFitTall = 1,
    [int]$DetailPageBreakRow = 0
)

$ErrorActionPreference = 'Stop'
Copy-Item -LiteralPath $Artifact -Destination $Output -Force

function Copy-PageSetup {
    param($From, $To)

    $properties = @(
        'PrintArea', 'PrintTitleRows', 'PrintTitleColumns',
        'Orientation', 'PaperSize', 'Order',
        'LeftMargin', 'RightMargin', 'TopMargin', 'BottomMargin',
        'HeaderMargin', 'FooterMargin',
        'CenterHorizontally', 'CenterVertically',
        'PrintHeadings', 'PrintGridlines', 'BlackAndWhite', 'Draft',
        'FirstPageNumber'
    )
    foreach ($name in $properties) {
        try { $To.PageSetup.$name = $From.PageSetup.$name } catch { }
    }

    $To.PageSetup.Zoom = $false
    $To.PageSetup.FitToPagesWide = $From.PageSetup.FitToPagesWide
    $To.PageSetup.FitToPagesTall = $From.PageSetup.FitToPagesTall
}

function Set-StandardPageSetup {
    param($Sheet, [int]$Index, [int]$DynamicDetailLastRow, [int]$DynamicDetailFitTall)

    $areas = @('$A$1:$M$50', ('$A$1:$K$' + $DynamicDetailLastRow), '$A$1:$H$25')
    $Sheet.PageSetup.PrintArea = $areas[$Index - 1]
    $Sheet.PageSetup.PrintTitleRows = if (($Index -eq 2) -and ($DynamicDetailFitTall -ne 1)) { '$3:$10' } else { '' }
    $Sheet.PageSetup.PrintTitleColumns = ''
    $Sheet.PageSetup.Orientation = 1
    $Sheet.PageSetup.PaperSize = 9
    $Sheet.PageSetup.Order = 1
    $Sheet.PageSetup.LeftMargin = 0
    $Sheet.PageSetup.RightMargin = 0
    $Sheet.PageSetup.TopMargin = 0
    $Sheet.PageSetup.BottomMargin = 0
    $Sheet.PageSetup.HeaderMargin = 0
    $Sheet.PageSetup.FooterMargin = 0
    $Sheet.PageSetup.CenterHorizontally = ($Index -eq 3)
    $Sheet.PageSetup.CenterVertically = $false
    $Sheet.PageSetup.PrintHeadings = $false
    $Sheet.PageSetup.PrintGridlines = $false
    $Sheet.PageSetup.BlackAndWhite = $false
    $Sheet.PageSetup.Draft = $false
    $Sheet.PageSetup.FirstPageNumber = -4105
    if (($Index -eq 2) -and ($DynamicDetailFitTall -eq 0)) {
        # Fit width only. A high page limit prevents Excel from compressing
        # the detail vertically while retaining one-page-wide output.
        $Sheet.PageSetup.Zoom = $false
        $Sheet.PageSetup.FitToPagesWide = 1
        $Sheet.PageSetup.FitToPagesTall = 999
    }
    else {
        $Sheet.PageSetup.Zoom = $false
        $Sheet.PageSetup.FitToPagesWide = 1
        $Sheet.PageSetup.FitToPagesTall = if ($Index -eq 2) { $DynamicDetailFitTall } else { 1 }
    }
}

function Restore-ShapesFromSource {
    param($From, $To)

    if (($To.Shapes.Count -gt 0) -or ($From.Shapes.Count -eq 0)) { return }
    foreach ($shape in $From.Shapes) {
        $shape.Copy()
        $To.Paste() | Out-Null
        $pasted = $To.Shapes.Item($To.Shapes.Count)
        try { $pasted.Name = $shape.Name } catch { }
        $pasted.Left = $shape.Left
        $pasted.Top = $shape.Top
        $pasted.Width = $shape.Width
        $pasted.Height = $shape.Height
        try { $pasted.Placement = $shape.Placement } catch { }
    }
}

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false

try {
    $sourceBook = $null
    $outputBook = $excel.Workbooks.Open($Output, 0, $false)

    if ($Source) {
        $sourceBook = $excel.Workbooks.Open($Source, 0, $true)
    }

    if ($RestorePageSetupFromSource) {
        if ($null -eq $sourceBook) { throw 'Source is required with -RestorePageSetupFromSource.' }
        for ($index = 1; $index -le $sourceBook.Worksheets.Count; $index++) {
            Copy-PageSetup $sourceBook.Worksheets.Item($index) $outputBook.Worksheets.Item($index)
        }
    }
    else {
        for ($index = 1; $index -le $outputBook.Worksheets.Count; $index++) {
            Set-StandardPageSetup $outputBook.Worksheets.Item($index) $index $DetailLastRow $DetailFitTall
        }
    }

    if ($null -ne $sourceBook) {
        Restore-ShapesFromSource $sourceBook.Worksheets.Item(1) $outputBook.Worksheets.Item(1)
        Restore-ShapesFromSource $sourceBook.Worksheets.Item(2) $outputBook.Worksheets.Item(2)
    }

    $cover = $outputBook.Worksheets.Item(1)

    # B:C is unmerged and centered across selection. Fill every physical cell.
    $cover.Range('B32:L33').Interior.Color = 15791615

    # Remove the duplicate boundary border and retain one thin final rule.
    $cover.Range('B34:L34').Borders.LineStyle = -4142
    $finalRule = $cover.Range('B35:L36').Borders.Item(8)
    $finalRule.LineStyle = 1
    $finalRule.Weight = 2
    $finalRule.Color = 1331188

    # Horizontal shape rules can become segmented or visually heavier after PDF
    # export. Use one native cell-border rule for every body row instead.
    foreach ($row in 25..33) {
        try { $cover.Shapes.Item("COVER_RULE_$row").Delete() } catch { }
        $rowRange = $cover.Range("B${row}:L${row}")
        $rowRange.Borders.Item(8).LineStyle = -4142
        $rowRange.Borders.Item(9).LineStyle = -4142
    }
    foreach ($row in 25..33) {
        $bottomRule = $cover.Range("B${row}:L${row}").Borders.Item(9)
        $bottomRule.LineStyle = 1
        $bottomRule.Weight = 2
        $bottomRule.Color = 14277081
    }

    # Keep the code column visually stable without merging cells. This applies
    # the same alignment to numeric rows and ADJ./NEG. alike.
    $cover.Range('B25:C33').HorizontalAlignment = 7
    $cover.Range('B25:C33').VerticalAlignment = -4108
    $cover.Range('B24').Value2 = 'CODE'
    $cover.Range('C24').ClearContents()
    $cover.Range('B24:C24').HorizontalAlignment = 7
    $cover.Range('B24:C24').VerticalAlignment = -4108
    $cover.Range('B24:C24').Font.Underline = -4142
    $cover.Range('B24:L24').Borders.Item(9).LineStyle = -4142

    $detail = $outputBook.Worksheets.Item(2)

    # The retained template previously used columns A and K for an analysis
    # panel. Keep those print margins clean when the detail table grows across
    # the old panel rows so no stale fill or accent rule appears in the PDF.
    foreach ($marginRange in @(
        $detail.Range("A11:A${DetailVatRow}"),
        $detail.Range("K11:K${DetailVatRow}")
    )) {
        $marginRange.Borders.LineStyle = -4142
        $marginRange.Interior.Pattern = 1
        $marginRange.Interior.Color = 16777215
    }

    if ($DetailPageBreakRow -gt 0) {
        $detail.ResetAllPageBreaks()
        $detail.HPageBreaks.Add($detail.Range("A$DetailPageBreakRow")) | Out-Null
    }

    # Keep the table's final boundary within the same standard rule set. Excel
    # stores adjacent top/bottom borders as one shared edge, so the remaining
    # rows retain their native borders and PDF output normalizes the widths.
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).LineStyle = 1
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).Weight = 2
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).Color = 1526512

    $excel.CalculateFullRebuild()
    $outputBook.Save()

    $laborSheet = $outputBook.Worksheets.Item(3)
    $laborSheet.Visible = 0
    $outputBook.ExportAsFixedFormat(0, $NativePdf, 0, $true, $false)
    $laborSheet.Visible = -1
    $outputBook.Save()

    $outputBook.Close($true)
    if ($null -ne $sourceBook) { $sourceBook.Close($false) }
}
finally {
    $excel.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
}
