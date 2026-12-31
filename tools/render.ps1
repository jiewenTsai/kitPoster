<#
.SYNOPSIS
    One-command poster renderer for .typ (Typst) and .qmd (Quarto) files.
    Produces print-ready A0 PDF, optional PNG preview, optional editable PPTX,
    and automatically warns if a poster spills onto 2+ pages.

.EXAMPLE
    .\tools\render.ps1 template.qmd -Pptx
    .\tools\render.ps1 examples\zh_3col.typ -PreviewPng
    .\tools\render.ps1 examples\en_2col.typ -PreviewPng
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$InputFile,

    [switch]$Pptx,
    [switch]$PreviewPng,
    [int]$Ppi = 90,
    [string]$Preset = "",
    [ValidateSet("", "clean", "kit")]
    [string]$BgTheme = "",
    [switch]$KitBg,
    [switch]$Blank
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Target = (Resolve-Path $InputFile).Path
$Ext = [System.IO.Path]::GetExtension($Target).ToLowerInvariant()
$BaseNoExt = Join-Path ([System.IO.Path]::GetDirectoryName($Target)) ([System.IO.Path]::GetFileNameWithoutExtension($Target))

$FontsDir = Join-Path $RepoRoot "fonts"
if (-not (Test-Path $FontsDir)) {
    Write-Host "[Tip] Static fonts not found in fonts/ (using OS fallback). Run .\tools\fetch_fonts.ps1 once for print-exact Roboto + Noto Sans CJK TC." -ForegroundColor Yellow
}

$TypstExe = (Get-Command typst -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $TypstExe) {
    $QuartoExe = (Get-Command quarto -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
    if ($QuartoExe) {
        $Candidate = Join-Path (Split-Path $QuartoExe -Parent) "tools\x86_64\typst.exe"
        if (Test-Path $Candidate) { $TypstExe = $Candidate }
    }
}

function Test-SinglePagePdf([string]$PdfPath) {
    if (-not (Test-Path $PdfPath)) { return }
    $pdfRaw = [System.Text.Encoding]::GetEncoding(28591).GetString([System.IO.File]::ReadAllBytes($PdfPath))
    $nPages = [regex]::Matches($pdfRaw, '/Type\s*/Page\b(?!s)').Count
    if ($nPages -gt 1) {
        Write-Warning "Poster compiled to $nPages pages! Trim content slightly so it fits 1 single page before printing."
    }
}

if ($Ext -eq ".typ") {
    if (-not $TypstExe) {
        throw "Typst not found. Install Typst (`winget install Typst.Typst`) or Quarto (`winget install Posit.Quarto`)."
    }
    $FontArgs = if (Test-Path $FontsDir) { @("--font-path", $FontsDir) } else { @() }
    $OutPdf = "$BaseNoExt.pdf"
    Write-Host "[Typst] Compiling $Target -> $OutPdf" -ForegroundColor Cyan
    & $TypstExe compile --root $RepoRoot @FontArgs $Target $OutPdf
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Test-SinglePagePdf $OutPdf

    if ($PreviewPng) {
        $OutPng = "$BaseNoExt-preview.png"
        Write-Host "[Typst] Rendering preview PNG ($Ppi PPI) -> $OutPng" -ForegroundColor Cyan
        & $TypstExe compile --root $RepoRoot @FontArgs --format png --ppi $Ppi --pages 1 $Target $OutPng
    }
}
elseif ($Ext -eq ".qmd" -or $Ext -eq ".md") {
    if (-not (Get-Command quarto -ErrorAction SilentlyContinue)) {
        throw "Quarto not found. Install Quarto: `winget install Posit.Quarto` or https://quarto.org/docs/get-started/"
    }
    Write-Host "[Quarto] Rendering $Target -> PDF" -ForegroundColor Cyan
    quarto render $Target
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Test-SinglePagePdf "$BaseNoExt.pdf"

    if ($Pptx) {
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
            throw "`uv` not found (needed for PPTX export). Install with: `irm https://astral.sh/uv/install.ps1 | iex`"
        }
        $ScriptPath = Join-Path $PSScriptRoot "md_to_pptx.py"
        $PptxArgs = @("run", $ScriptPath, $Target)
        if ($Preset -ne "") { $PptxArgs += @("--preset", $Preset) }
        if ($BgTheme -ne "") { $PptxArgs += @("--bg-theme", $BgTheme) }
        elseif ($KitBg) { $PptxArgs += @("--bg-theme", "kit") }
        elseif ($Blank) { $PptxArgs += @("--bg-theme", "clean") }
        Write-Host "[PPTX] Generating editable A0 PPTX..." -ForegroundColor Cyan
        & uv @PptxArgs
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
}
else {
    throw "Unsupported file extension '$Ext'. Use .typ, .qmd, or .md."
}

Write-Host "[Done] Poster build complete." -ForegroundColor Green
