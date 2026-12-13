param(
    # Workbook to edit in place (a working copy, never the retained reference).
    [Parameter(Mandatory = $true)][string]$Workbook,
    # First table row that moves to the new page. Use a major category row
    # (10.00, 20.00, ...) so no subtotal is separated from its children.
    [Parameter(Mandatory = $true)][int]$BreakBeforeRow,
    # Current last row of the detail print area (the last footer row).
    [Parameter(Mandatory = $true)][int]$DetailLastRow,
    [int]$FooterRows = 3,
    [int]$TableHeaderRow = 10
)

# Splits the detail sheet at $BreakBeforeRow into two page blocks by inserting
#   - a spacer row and the footer rows that close the current page, and
#   - gradient rows 1:4 and the table header row that open the next page,
# then duplicating the top gradient shapes for the new page. Row heights are
# left for finalize_template.ps1, which sizes every block to one A4 page.

$ErrorActionPreference = 'Stop'
$closingRows = 1 + $FooterRows
$openingRows = 5
$inserted = $closingRows + $openingRows

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
try {
    $book = $excel.Workbooks.Open($Workbook, 0, $false)
    $sheet = $book.Worksheets.Item(2)
    if (($BreakBeforeRow -le $TableHeaderRow + 1) -or ($BreakBeforeRow -gt $DetailLastRow - $closingRows)) {
        throw "BreakBeforeRow must be a table row between $($TableHeaderRow + 2) and $($DetailLastRow - $closingRows)."
    }

    $gradient = @()
    foreach ($shape in $sheet.Shapes) {
        if (($shape.Type -eq 1) -and ($shape.Height -le 60) -and ($shape.Width -le 60) -and ($shape.TopLeftCell.Row -eq 1)) { $gradient += $shape }
    }
    $pageNumber = 2
    foreach ($shape in $sheet.Shapes) {
        if ($shape.Name -match '_P(\d+)$') { $pageNumber = [math]::Max($pageNumber, [int]$Matches[1] + 1) }
    }

    $sheet.Rows.Item("${BreakBeforeRow}:$($BreakBeforeRow + $inserted - 1)").Insert() | Out-Null
    $newLastRow = $DetailLastRow + $inserted

    # Copy only the customer columns A:K so the internal analysis panel to
    # the right is not duplicated; row heights are carried over by hand.
    function Copy-CustomerRow {
        param([int]$From, [int]$To, [bool]$KeepText)
        $sheet.Range("A${From}:K${From}").Copy($sheet.Range("A${To}:K${To}")) | Out-Null
        if (-not $KeepText) { $sheet.Range("A${To}:K${To}").ClearContents() | Out-Null }
        $sheet.Rows.Item($To).RowHeight = $sheet.Rows.Item($From).RowHeight
    }

    # Close the current page: a spacer row plus the footer rows copied from
    # the sheet end. The footer cells are merged across all footer rows, so
    # copy them as one range; a row-by-row copy breaks the merge and leaves
    # only the first footer row filled.
    Copy-CustomerRow ($newLastRow - $FooterRows) $BreakBeforeRow $false
    $sheet.Rows.Item($BreakBeforeRow).RowHeight = 20
    $footerFirst = $newLastRow - $FooterRows + 1
    $sheet.Range("A${footerFirst}:K${newLastRow}").Copy($sheet.Range("A$($BreakBeforeRow + 1)")) | Out-Null
    for ($offset = 0; $offset -lt $FooterRows; $offset++) {
        $sheet.Rows.Item($BreakBeforeRow + 1 + $offset).RowHeight = $sheet.Rows.Item($footerFirst + $offset).RowHeight
    }

    # Open the next page: gradient rows 1:4 (no title text) + table header.
    $blockFirstRow = $BreakBeforeRow + $closingRows
    for ($offset = 0; $offset -lt 4; $offset++) {
        Copy-CustomerRow (1 + $offset) ($blockFirstRow + $offset) $false
    }
    Copy-CustomerRow $TableHeaderRow ($blockFirstRow + 4) $true

    $top = [double]$sheet.Rows.Item($blockFirstRow).Top + 1.5
    $index = 0
    foreach ($shape in ($gradient | Sort-Object { [double]$_.Left })) {
        $index++
        $copy = $shape.Duplicate()
        $copy.Left = $shape.Left
        $copy.Top = $top
        try { $copy.Placement = $shape.Placement } catch { }
        try { $copy.Name = ('D_GRAD_{0:000}_P{1}' -f $index, $pageNumber) } catch { }
    }

    $sheet.PageSetup.PrintArea = '$A$1:$K$' + $newLastRow
    $book.Save()
    $book.Close($true)

    Write-Output "new_block_first_row=$blockFirstRow"
    Write-Output "detail_last_row=$newLastRow"
    Write-Output "rows_inserted=$inserted (rows at or below the old row $BreakBeforeRow moved down by this many, including the VAT row)"
}
finally {
    $excel.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
}
