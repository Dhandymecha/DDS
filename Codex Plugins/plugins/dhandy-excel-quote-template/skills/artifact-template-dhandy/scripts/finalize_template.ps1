param(
    [string]$Source,
    [Parameter(Mandatory = $true)][string]$Artifact,
    [Parameter(Mandatory = $true)][string]$Output,
    [Parameter(Mandatory = $true)][string]$NativePdf,
    [switch]$RestorePageSetupFromSource,
    [int]$DetailLastRow = 47,
    [int]$DetailVatRow = 41,
    # Legacy switches. Page fitting is now measured, so these are accepted
    # for old callers and otherwise ignored.
    [int]$DetailFitTall = 1,
    [int]$DetailPageBreakRow = 0,
    # First row of every detail page block after the first one, e.g. 67 or
    # 67,133. Each block ends with a flexible spacer row and 3 footer rows.
    [int[]]$DetailPageBreakRows = @(),
    [int]$CoverSpacerRow = 39,
    [int]$FooterRows = 3,
    [double]$MinSpacerPt = 6,
    # Excel paginates with the active printer's metrics. A driver that cannot
    # print A4 (or has hard margins) silently produces Letter-shaped pages.
    [string]$Printer = 'Microsoft Print to PDF',
    [string]$FitReportJson,
    [switch]$SkipA4Fit
)

$ErrorActionPreference = 'Stop'
Copy-Item -LiteralPath $Artifact -Destination $Output -Force

$xlPaperA4 = 9
$xlMaxRowHeight = 409.5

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
}

function Set-StandardPageSetup {
    param($Sheet, [int]$Index, [int]$DynamicDetailLastRow)

    $areas = @('$A$1:$M$50', ('$A$1:$K$' + $DynamicDetailLastRow), '$A$1:$H$25')
    $Sheet.PageSetup.PrintArea = $areas[$Index - 1]
    # Every detail page block carries its own gradient, table header and
    # footer rows, so repeated title rows would print the header twice.
    $Sheet.PageSetup.PrintTitleRows = ''
    $Sheet.PageSetup.PrintTitleColumns = ''
    $Sheet.PageSetup.Orientation = 1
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

function Set-ExportPrinter {
    # Application.ActivePrinter needs the localized "<name> on <port>" form,
    # whose wording differs per Excel language. Build it from the current
    # value instead of hardcoding a language. Only this Excel instance is
    # affected; the Windows default printer is left alone.
    param($Excel, [string]$Name)

    if (-not $Name) { return }
    $current = [string]$Excel.ActivePrinter
    if ($current.Contains($Name)) { return }
    $devices = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Devices'
    $targetPort = ([string]$devices.$Name -split ',')[-1]
    if (-not $targetPort) { throw "Printer '$Name' is not installed. Install it or pass -Printer with an A4-capable PDF printer." }
    $candidates = @()
    foreach ($property in $devices.PSObject.Properties) {
        if ($property.Name -like 'PS*') { continue }
        $port = ([string]$property.Value -split ',')[-1]
        if ($port -and $current.Contains($property.Name) -and $current.Contains($port)) {
            $candidates += $current.Replace($property.Name, '{N}').Replace($port, '{P}').Replace('{N}', $Name).Replace('{P}', $targetPort)
        }
    }
    $candidates += @("$Name on $targetPort", $Name)
    foreach ($candidate in $candidates) {
        try { $Excel.ActivePrinter = $candidate; return } catch { }
    }
    throw "Could not select printer '$Name' in Excel."
}

function Test-OnePage {
    param($Sheet, [string]$Area)

    $Sheet.PageSetup.PrintArea = $Area
    return ($Sheet.PageSetup.Pages.Count -eq 1)
}

function Add-ColumnStep {
    # Widen one column by the smallest step Excel accepts (one screen pixel).
    param($Column)

    $before = [double]$Column.Width
    $chars = [double]$Column.ColumnWidth
    foreach ($delta in 0.05, 0.1, 0.15, 0.2, 0.3, 0.5) {
        $Column.ColumnWidth = $chars + $delta
        if ([double]$Column.Width -gt $before + 0.01) { return }
    }
}

function Get-GradientGroups {
    # The top gradient is a run of thin rectangles that Excel moves with the
    # cells but does not resize. Remember each run so it can be stretched
    # back over the full print width after the columns change.
    param($Sheet)

    $groups = @{}
    foreach ($shape in $Sheet.Shapes) {
        if (($shape.Type -ne 1) -or ($shape.Height -gt 60) -or ($shape.Width -gt 60)) { continue }
        $row = $shape.TopLeftCell.Row
        if (-not $groups.ContainsKey($row)) { $groups[$row] = New-Object System.Collections.ArrayList }
        [void]$groups[$row].Add($shape)
    }
    return $groups
}

function Restore-GradientGroups {
    param($Sheet, $Groups, [double]$TotalWidth)

    foreach ($row in $Groups.Keys) {
        $strips = @($Groups[$row] | Sort-Object { [double]$_.Left })
        if ($strips.Count -lt 20) { continue }
        $step = $TotalWidth / $strips.Count
        # A continuation block's gradient starts a hair below its first row.
        # Shapes that touch the page break are drawn on both pages, so a
        # flush gradient leaves a coloured sliver under the previous footer.
        $anchorRow = $strips[0].TopLeftCell.Row
        $top = if ($anchorRow -gt 1) { [double]$Sheet.Rows.Item($anchorRow).Top + 1.5 } else { $null }
        for ($index = 0; $index -lt $strips.Count; $index++) {
            $strip = $strips[$index]
            $strip.Left = $index * $step
            if ($null -ne $top) { $strip.Top = $top }
            # A small overlap hides hairline seams between neighbours.
            $strip.Width = if ($index -eq $strips.Count - 1) { $step } else { $step + 0.36 }
        }
    }
}

function Fit-SheetToA4 {
    # Make every page block of one sheet fill an A4 page edge to edge:
    #   1. pick the largest whole-percent zoom at which the columns fit,
    #   2. widen the two blank margin columns until one more step would spill
    #      onto a second page,
    #   3. grow each block's spacer row until one more step would spill.
    # Excel's own pagination (PageSetup.Pages.Count) is the measuring tool,
    # so the result holds for the printer driver and fonts actually in use.
    param(
        $Sheet,
        [string]$LastColumn,
        [double]$MarginColumnWidth,
        [object[]]$Blocks,
        [double]$MinSpacer
    )

    $setup = $Sheet.PageSetup
    try { $setup.PaperSize = $xlPaperA4 } catch { throw "The active printer cannot print A4. Use -Printer 'Microsoft Print to PDF'." }
    $Sheet.ResetAllPageBreaks()
    $leftMargin = $Sheet.Columns.Item('A')
    $rightMargin = $Sheet.Columns.Item($LastColumn)
    $gradients = Get-GradientGroups $Sheet

    # Start from the standard margin width so repeated runs do not drift.
    $leftMargin.ColumnWidth = $MarginColumnWidth
    $rightMargin.ColumnWidth = $MarginColumnWidth

    $firstRow = $Blocks[0].First
    $widthArea = '$A$' + $firstRow + ':$' + $LastColumn + '$' + $firstRow

    $low = 10; $high = 200
    $setup.Zoom = $low
    if (-not (Test-OnePage $Sheet $widthArea)) { throw "Sheet '$($Sheet.Name)' is too wide for A4 even at 10 % zoom." }
    while ($low -lt $high) {
        $middle = [int][math]::Ceiling(($low + $high) / 2)
        $setup.Zoom = $middle
        if (Test-OnePage $Sheet $widthArea) { $low = $middle } else { $high = $middle - 1 }
    }
    $zoom = $low
    $setup.Zoom = $zoom

    $open = @{ last = $true; first = $true }
    $turn = 'last'
    for ($guard = 0; ($guard -lt 80) -and ($open.last -or $open.first); $guard++) {
        if ($open[$turn]) {
            $column = if ($turn -eq 'last') { $rightMargin } else { $leftMargin }
            $previous = [double]$column.ColumnWidth
            Add-ColumnStep $column
            if (-not (Test-OnePage $Sheet $widthArea)) {
                $column.ColumnWidth = $previous
                $open[$turn] = $false
            }
        }
        $turn = if ($turn -eq 'last') { 'first' } else { 'last' }
    }
    $totalWidth = [double]$Sheet.Range('$A$1:$' + $LastColumn + '$1').Width
    Restore-GradientGroups $Sheet $gradients $totalWidth

    $spacers = @()
    for ($index = 0; $index -lt $Blocks.Count; $index++) {
        $block = $Blocks[$index]
        if ($block.Spacer -le 0) { continue }
        $spacerRows = @($block.Spacer)
        while ($true) {
            $area = '$A$' + $block.First + ':$' + $LastColumn + '$' + $block.Last
            $active = $Sheet.Rows.Item($spacerRows[-1])
            $active.RowHeight = $MinSpacer
            if (-not (Test-OnePage $Sheet $area)) {
                throw ("Sheet '{0}' rows {1}:{2} do not fit one A4 page at {3} % zoom. Move rows to a new page block (see the page-block rule) and pass its first row in -DetailPageBreakRows." -f $Sheet.Name, $block.First, $block.Last, $zoom)
            }
            $active.RowHeight = $xlMaxRowHeight
            if (-not (Test-OnePage $Sheet $area)) { break }
            # The page is emptier than one row can absorb (Excel caps a row at
            # 409.5 pt): add another spacer row with the same formatting.
            if ($spacerRows.Count -ge 3) { throw "Sheet '$($Sheet.Name)' rows $($block.First):$($block.Last) leave more than two full spacer rows empty. Check -DetailLastRow and -DetailPageBreakRows." }
            $filled = $spacerRows[-1]
            $Sheet.Rows.Item($filled).Insert() | Out-Null
            $Sheet.Rows.Item($filled + 1).Copy($Sheet.Rows.Item($filled)) | Out-Null
            # Park the filled row below the cap so the row under it has room
            # to be searched from the minimum height.
            $Sheet.Rows.Item($filled).RowHeight = 300
            $spacerRows += ($filled + 1)
            $block.Last += 1
            for ($later = $index + 1; $later -lt $Blocks.Count; $later++) {
                $Blocks[$later].First += 1; $Blocks[$later].Last += 1
                if ($Blocks[$later].Spacer -gt 0) { $Blocks[$later].Spacer += 1 }
            }
        }
        $active = $Sheet.Rows.Item($spacerRows[-1])
        $area = '$A$' + $block.First + ':$' + $LastColumn + '$' + $block.Last
        $fit = $MinSpacer; $over = $xlMaxRowHeight
        while (($over - $fit) -gt 0.2) {
            $middle = [math]::Round(($fit + $over) / 2 * 8) / 8
            if (($middle -le $fit) -or ($middle -ge $over)) { break }
            $active.RowHeight = $middle
            if (Test-OnePage $Sheet $area) { $fit = $middle } else { $over = $middle }
        }
        $active.RowHeight = $fit
        if (-not (Test-OnePage $Sheet $area)) { throw "Spacer search failed on sheet '$($Sheet.Name)' rows $($block.First):$($block.Last)." }
        $block.Spacer = $spacerRows[-1]
        $spacers += [ordered]@{ first = $block.First; last = $block.Last; spacerRow = $spacerRows[-1]; spacerPt = [double]$active.RowHeight; extraSpacerRows = $spacerRows.Count - 1 }
    }
    Restore-GradientGroups $Sheet $gradients $totalWidth

    $lastRow = $Blocks[-1].Last
    $setup.PrintArea = '$A$' + $Blocks[0].First + ':$' + $LastColumn + '$' + $lastRow
    $Sheet.ResetAllPageBreaks()
    # Keep the measured fixed zoom. Fit-to-page picks its own, more
    # conservative zoom (leaving white strips) and ignores manual breaks.
    $setup.Zoom = $zoom
    for ($index = 1; $index -lt $Blocks.Count; $index++) {
        $Sheet.HPageBreaks.Add($Sheet.Range('A' + $Blocks[$index].First)) | Out-Null
    }
    $pages = $setup.Pages.Count
    if ($pages -ne $Blocks.Count) { throw "Sheet '$($Sheet.Name)' prints $pages pages; expected $($Blocks.Count)." }

    return [ordered]@{
        sheet = $Sheet.Name
        zoom = $zoom
        pages = $pages
        printArea = $setup.PrintArea
        printWidthPt = $totalWidth
        marginColumnsPt = @([double]$leftMargin.Width, [double]$rightMargin.Width)
        blocks = $spacers
        lastRow = $lastRow
    }
}

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false

try {
    $sourceBook = $null
    # ActivePrinter can only be set while a workbook is open, and the output
    # must be opened under the export printer so its page setup is honoured.
    $scratchBook = $excel.Workbooks.Add()
    Set-ExportPrinter $excel $Printer
    $outputBook = $excel.Workbooks.Open($Output, 0, $false)
    $scratchBook.Close($false)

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
            Set-StandardPageSetup $outputBook.Worksheets.Item($index) $index $DetailLastRow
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
    # Only the table rows of each page block are cleaned: the footer rows that
    # close a continued page keep their full-bleed fill in A and K.
    $breakRows = @($DetailPageBreakRows | Where-Object { $_ -gt 1 })
    if (($DetailPageBreakRow -gt 1) -and ($breakRows -notcontains $DetailPageBreakRow)) { $breakRows += $DetailPageBreakRow }
    $breakRows = @($breakRows | Sort-Object -Unique)
    $cleanRanges = @()
    $cleanStart = 11
    foreach ($breakRow in $breakRows) {
        $cleanRanges += , @($cleanStart, ($breakRow - 1 - $FooterRows))
        $cleanStart = $breakRow + 5
    }
    $cleanRanges += , @($cleanStart, $DetailVatRow)
    foreach ($cleanRange in $cleanRanges) {
        if ($cleanRange[1] -lt $cleanRange[0]) { continue }
        foreach ($column in 'A', 'K') {
            $marginRange = $detail.Range("$column$($cleanRange[0]):$column$($cleanRange[1])")
            $marginRange.Borders.LineStyle = -4142
            $marginRange.Interior.Pattern = 1
            $marginRange.Interior.Color = 16777215
        }
    }

    # Keep the table's final boundary within the same standard rule set. Excel
    # stores adjacent top/bottom borders as one shared edge, so the remaining
    # rows retain their native borders and PDF output normalizes the widths.
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).LineStyle = 1
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).Weight = 2
    $detail.Range("B${DetailVatRow}:J${DetailVatRow}").Borders.Item(9).Color = 1526512

    $fitReport = @()
    if (-not $SkipA4Fit) {
        $detailBlocks = @()
        $start = 1
        foreach ($breakRow in $breakRows) {
            $detailBlocks += @{ First = $start; Last = $breakRow - 1; Spacer = $breakRow - 1 - $FooterRows }
            $start = $breakRow
        }
        $detailBlocks += @{ First = $start; Last = $DetailLastRow; Spacer = $DetailLastRow - $FooterRows }

        $fitReport += Fit-SheetToA4 $cover 'M' 4.56 @(@{ First = 1; Last = 50; Spacer = $CoverSpacerRow }) $MinSpacerPt
        # Columns before the logo may have changed width.
        foreach ($shape in $cover.Shapes) {
            if ($shape.Type -ne 13) { continue }
            if ($shape.Name -eq 'COMPANY_STAMP') { continue }
            if ($shape.TopLeftCell.Column -le 4) { $shape.Left = $cover.Range('B5').Left }
        }
        $fitReport += Fit-SheetToA4 $detail 'K' 4.56 $detailBlocks $MinSpacerPt
        $labor = $outputBook.Worksheets.Item(3)
        $fitReport += Fit-SheetToA4 $labor 'H' 2.44 @(@{ First = 1; Last = 25; Spacer = 0 }) $MinSpacerPt
    }

    # Company stamp: always on the cover, beside SUPPLIER INFORMATION,
    # inside the print area. Re-add it from assets/company-stamp.png when an
    # earlier edition lost it, so a revised quotation never inherits a missing stamp.
    $stampPath = @((Join-Path $PSScriptRoot '..\assets\company-stamp.png'), (Join-Path $PSScriptRoot 'company-stamp.png')) |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    $stamp = $null
    foreach ($shape in $cover.Shapes) {
        if ($shape.Type -ne 13) { continue }
        if ($shape.Name -eq 'COMPANY_STAMP' -or $shape.TopLeftCell.Column -gt 4) { $stamp = $shape; break }
    }
    if ($null -eq $stamp) {
        if (-not $stampPath) { throw "Company stamp image not found next to finalize_template.ps1" }
        $stamp = $cover.Shapes.AddPicture((Resolve-Path -LiteralPath $stampPath).Path, 0, -1, 0, 0, 40, 40)
        Write-Output 'Stamp was missing; re-added company-stamp.png.'
    }
    $stamp.Name = 'COMPANY_STAMP'
    $stamp.LockAspectRatio = -1
    $stamp.Height = 40
    $stamp.Left = $cover.Range('L20').Left + $cover.Range('L20').Width - $stamp.Width - 4
    $stamp.Top = $cover.Range('G20').Top + 5

    $excel.CalculateFullRebuild()
    $cover.Activate()
    $outputBook.Save()

    $laborSheet = $outputBook.Worksheets.Item(3)
    $laborSheet.Visible = 0
    $outputBook.ExportAsFixedFormat(0, $NativePdf, 0, $true, $false)
    $laborSheet.Visible = -1
    $outputBook.Save()

    $outputBook.Close($true)
    if ($null -ne $sourceBook) { $sourceBook.Close($false) }

    if ($fitReport.Count -gt 0) {
        $customerPages = [int]$fitReport[0].pages + [int]$fitReport[1].pages
        $summary = [ordered]@{ printer = $Printer; paper = 'A4'; customerPdfPages = $customerPages; sheets = $fitReport }
        $json = $summary | ConvertTo-Json -Depth 6
        if ($FitReportJson) { [IO.File]::WriteAllText($FitReportJson, $json, (New-Object Text.UTF8Encoding($false))) }
        foreach ($sheetReport in $fitReport) {
            Write-Output ("a4_fit sheet='{0}' zoom={1} pages={2} print_area={3}" -f $sheetReport.sheet, $sheetReport.zoom, $sheetReport.pages, $sheetReport.printArea)
        }
        Write-Output "customer_pdf_pages=$customerPages"
    }
}
finally {
    $excel.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
}
