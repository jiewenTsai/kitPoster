<#
.SYNOPSIS
    Assemble a lean, 100% MIT-licensed Typst Universe submission bundle at:
      dist/typst-universe/packages/preview/kit-poster/<version>/
    Ready to copy directly into a fork of https://github.com/typst/packages.
#>
param(
    [string]$Version = "1.0.0",
    [string]$GitHubUser = "jiewenTsai"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$OutDir = Join-Path $RepoRoot "dist\typst-universe\packages\preview\kit-poster\$Version"

if (Test-Path $OutDir) { Remove-Item -Recurse -Force $OutDir }
New-Item -ItemType Directory -Force -Path "$OutDir\src", "$OutDir\assets\demo", "$OutDir\template\figures" | Out-Null

# 1. Core library (strip optional KIT raster/trademark references so Universe bundle is 100% MIT & < 1 MB)
$libSrc = Get-Content -Raw -Encoding UTF8 "$RepoRoot\_extensions\kit-poster\sciposter.typ"
# In Universe lean bundle, if someone writes `bg-theme: "kit"`, gracefully map to pure-vector `"wave"`!
$kitFallback = "let effective-bg = if effective-bg == `"kit`" { `"wave`" } else { effective-bg }`n  let is-kit-bg = false"
$libSrc = $libSrc -replace 'let is-kit-bg = effective-bg == "kit"', $kitFallback
$libSrc = $libSrc -replace 'image\("assets/kit/watercolor-top-300dpi\.jpg"[^)]+\)', '[]'
$libSrc = $libSrc -replace 'image\("assets/kit/kit-watermark-bird\.svg"[^)]+\)', '[]'
$libSrc = $libSrc -replace 'image\("assets/kit/kit-children-banner-compact\.svg"[^)]+\)', '[]'
$libSrc = $libSrc -replace '"assets/kit/kit-bird-badge\.svg"', '"/assets/demo/lab-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/kit-bird-emblem\.svg"', '"/assets/demo/lab-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/kit-logo\.svg"', '"/assets/demo/lab-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/ntnu-badge-blue\.svg"', '"/assets/demo/univ-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/ntnu-badge-classic\.svg"', '"/assets/demo/univ-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/ntnu-badge-red\.svg"', '"/assets/demo/univ-badge.svg"'
$libSrc = $libSrc -replace '"assets/kit/ntnu-logo\.svg"', '"/assets/demo/univ-badge.svg"'
$libSrc = $libSrc -replace '"assets/demo/', '"/assets/demo/'
[IO.File]::WriteAllText("$OutDir\src\poster.typ", $libSrc, (New-Object Text.UTF8Encoding $false))

# Thin public entrypoint (per typst/packages docs/typst.md: only expose public symbols)
$entrySrc = @'
#import "src/poster.typ": (
  circle-badge,
  demo-lab-logo,
  demo-univ-logo,
  metric,
  poster-box,
  references,
  sciposter,
  sig,
  sig-head,
  step-row,
)
'@
[IO.File]::WriteAllText("$OutDir\lib.typ", $entrySrc, (New-Object Text.UTF8Encoding $false))

# 2. MIT original demo vector assets
Copy-Item "$RepoRoot\_extensions\kit-poster\assets\demo\lab-badge.svg" "$OutDir\assets\demo\"
Copy-Item "$RepoRoot\_extensions\kit-poster\assets\demo\univ-badge.svg" "$OutDir\assets\demo\"
Copy-Item "$RepoRoot\figures\fig_traj_en.svg", "$RepoRoot\figures\fig_inter_en.svg" "$OutDir\template\figures\"
Copy-Item "$RepoRoot\LICENSE" "$OutDir\LICENSE"

# 3. Starter template using package-style `@preview/kit-poster:<version>` import (with `bg-theme: "wave"`)
$tplSrc = Get-Content -Raw -Encoding UTF8 "$RepoRoot\examples\en_3col.typ"
$tplSrc = $tplSrc -replace '#import "/typst/sciposter\.typ": \*', "#import `"@preview/kit-poster:$Version`": *"
$tplSrc = $tplSrc -replace 'bg-theme: "clean",[^\r\n]*', 'bg-theme: "wave",  // "clean" | "wave" | "grid" | "split"'
$tplSrc = $tplSrc -replace '"/figures/', '"figures/'
[IO.File]::WriteAllText("$OutDir\template\main.typ", $tplSrc, (New-Object Text.UTF8Encoding $false))

# 4. Typst Universe manifest (`typst.toml` with `[template]`)
$toml = @"
[package]
name = "kit-poster"
version = "$Version"
entrypoint = "lib.typ"
authors = ["Jie-Wen Tsai <@$GitHubUser>"]
license = "MIT AND MIT-0"
description = "Bilingual (ZH/EN) academic conference poster with Brite cards and APA 7th tables."
repository = "https://github.com/$GitHubUser/kitPoster"
keywords = ["poster", "academic", "conference", "apa", "bilingual"]
categories = ["poster", "layout"]
disciplines = ["education", "psychology", "sociology"]
compiler = "0.13.0"

[template]
path = "template"
entrypoint = "main.typ"
thumbnail = "thumbnail.png"
"@
[IO.File]::WriteAllText("$OutDir\typst.toml", $toml, (New-Object Text.UTF8Encoding $false))

# 5. Concise Universe README (use single-quoted here-string so backticks stay verbatim!)
$uReadme = @'
# kit-poster

Bilingual (Traditional Chinese & English) A0 / A1 / A2 / A3 academic conference poster with Bootswatch Brite styling, pure APA 7th three-line tables, optical CJK–Latin typography calibration, and 4 built-in pure-vector background themes (`clean`, `wave`, `grid`, `split`) across 4 color presets (`kit`, `navy`, `crimson`, `sienna`).

## Quick Start

```bash
typst init @preview/kit-poster:__VERSION__
```

Or import directly in a new document:

```typst
#import "@preview/kit-poster:__VERSION__": *

#show: sciposter.with(
  title: [Your Research Poster Title],
  authors: ("Author A¹", "Author B²"),
  institute: ("¹Department of Education, University A", "²Research Center, University B"),
  email: "author@example.org",
  left-logo: demo-lab-logo(),
  right-logo: demo-univ-logo(),
  takeaways: (
    [*Key Finding 1:* Highlight numbers or phrases with #metric[+1.25 _SD_].],
    [*Key Finding 2:* Concise quantitative or qualitative takeaway.],
    [*Key Finding 3:* Practical implication.],
  ),
  paper: "a0",
  columns: 3,        // 2 or 3
  lang: "en",        // "en" or "zh"
  preset: "kit",     // "kit" | "navy" | "crimson" | "sienna"
  bg-theme: "wave",  // "clean" | "wave" | "grid" | "split"
)

= Introduction

#poster-box(title: [Background])[
  Write concise research questions and hypotheses inside unified Brite cards.
]
```

## Public API

| Function | Purpose |
| :--- | :--- |
| `sciposter(...)` | Main document show rule (`paper`, `orientation`, `columns`, `lang`, `preset`, `bg-theme`, `font`, `takeaways`, `qrcodes`, `footline`). |
| `poster-box(title: ..., note: ...)[...]` | Unified card container for prose, figures, APA 7th tables, and equations. |
| `step-row(("1", [Label], [Detail]), ...)` | Horizontal step pipeline inside a `poster-box`. |
| `metric[...]` | Soft highlight wash for key metrics or phrases inside takeaways and prose. |
| `sig("0.28***")` / `sig-head[Slope _b_]` | Align APA table numeric columns while hanging significance stars to the right. |
| `references[...]` | Hanging-indent APA 7th reference list. |
| `circle-badge(height: auto)[...]` | Wrap any custom SVG/PNG logo in a crisp circular Brite badge. |
| `demo-lab-logo()` / `demo-univ-logo()` | Built-in MIT-licensed circular vector badges. |

## Full Repository (Quarto & PowerPoint)

For the **Quarto extension** (`quarto use template __GH_USER__/kitPoster`), **editable A0 PowerPoint (`.pptx`) converter**, and optional decorative image packs, see the GitHub repository: https://github.com/__GH_USER__/kitPoster.

## License

The core library (`lib.typ`, `src/`, and `assets/`) is licensed under the **MIT License** (see `LICENSE`). All starter files inside `template/` are licensed under **MIT-0** (MIT No Attribution), so you may freely use, modify, and distribute posters created from the template without attribution.
'@
$uReadme = $uReadme.Replace('__VERSION__', $Version).Replace('__GH_USER__', $GitHubUser)
[IO.File]::WriteAllText("$OutDir\README.md", $uReadme, (New-Object Text.UTF8Encoding $false))

# 6. Compile thumbnail.png by temporarily compiling template/main.typ against local lib.typ
$TypstExe = (Get-Command typst -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $TypstExe) {
    $QuartoExe = (Get-Command quarto -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
    if ($QuartoExe) { $TypstExe = Join-Path (Split-Path $QuartoExe -Parent) "tools\x86_64\typst.exe" }
}
$tmpTest = Join-Path $OutDir "template\_thumb_check.typ"
$testSrc = $tplSrc -replace [regex]::Escape("#import `"@preview/kit-poster:$Version`": *"), '#import "../lib.typ": *'
[IO.File]::WriteAllText($tmpTest, $testSrc, (New-Object Text.UTF8Encoding $false))
$fontArgs = @()
$sibFonts = Join-Path (Split-Path $RepoRoot -Parent) "lab20261230-poster-style\fonts"
if (Test-Path "$RepoRoot\fonts") { $fontArgs = @("--font-path", "$RepoRoot\fonts") }
elseif (Test-Path $sibFonts) { $fontArgs = @("--font-path", $sibFonts) }

& $TypstExe compile --root $OutDir @fontArgs --ppi 50 --pages 1 $tmpTest "$OutDir\thumbnail.png"
if ($LASTEXITCODE -ne 0) { throw "Universe bundle compile check failed!" }
Remove-Item $tmpTest

# Optimize thumbnail.png: longer edge >= 1080 px (Typst Universe requirement) and well under 3 MiB
uv run --with pillow python -c "
from PIL import Image
p = r'$OutDir\thumbnail.png'
im = Image.open(p).convert('RGB')
w = 900
h = int(round(im.height * w / im.width))
im = im.resize((w, h), Image.Resampling.LANCZOS)
im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(p, format='PNG', optimize=True)
print(f'thumbnail.png dimensions: {w}x{h}')
"

$files = Get-ChildItem -Recurse -File $OutDir
$totalKB = [math]::Round((($files | Measure-Object Length -Sum).Sum / 1KB), 1)
Write-Host "`n[Universe Bundle Ready] $OutDir" -ForegroundColor Green
$files | ForEach-Object { Write-Host ("  {0,-38} {1,6:N1} KB" -f $_.FullName.Substring($OutDir.Length + 1), ($_.Length / 1KB)) }
Write-Host ("Total Universe Package Size: {0} KB" -f $totalKB) -ForegroundColor Cyan
