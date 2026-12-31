<#
.SYNOPSIS
    Download open-source static fonts (Roboto, Noto Sans CJK TC, Noto Sans Mono, Noto Sans Math)
    into `fonts/` for 100% print-exact typography (SIL OFL 1.1 / Apache 2.0).
#>
$ErrorActionPreference = "Stop"
$FontsDir = Join-Path (Resolve-Path (Join-Path $PSScriptRoot "..")).Path "fonts"
New-Item -ItemType Directory -Force -Path $FontsDir | Out-Null

$Downloads = @{
    "Roboto-Regular.ttf"         = "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Regular.ttf"
    "Roboto-Medium.ttf"          = "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Medium.ttf"
    "Roboto-Bold.ttf"            = "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Bold.ttf"
    "Roboto-Italic.ttf"          = "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Italic.ttf"
    "Roboto-BoldItalic.ttf"      = "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-BoldItalic.ttf"
    "NotoSansMono-Regular.ttf"   = "https://github.com/notofonts/latin-greek-cyrillic/raw/main/hinted/ttf/NotoSansMono/NotoSansMono-Regular.ttf"
    "NotoSansMono-Bold.ttf"      = "https://github.com/notofonts/latin-greek-cyrillic/raw/main/hinted/ttf/NotoSansMono/NotoSansMono-Bold.ttf"
    "NotoSansMath-Regular.ttf"   = "https://github.com/notofonts/math/raw/main/fonts/NotoSansMath/full/ttf/NotoSansMath-Regular.ttf"
    "NotoSansCJKtc-Regular.otf"  = "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf"
    "NotoSansCJKtc-Medium.otf"   = "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Medium.otf"
    "NotoSansCJKtc-Bold.otf"     = "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Bold.otf"
}

foreach ($name in $Downloads.Keys) {
    $dest = Join-Path $FontsDir $name
    if (Test-Path $dest) {
        Write-Host "[Skip] $name already exists" -ForegroundColor DarkGray
        continue
    }
    Write-Host "[Fetch] $name ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $Downloads[$name] -OutFile $dest
}
Write-Host "[Done] All static fonts saved in $FontsDir" -ForegroundColor Green
