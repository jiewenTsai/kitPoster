# kitPoster

**A bilingual (Traditional Chinese & English) A0 / A1 / A2 / A3 academic poster toolkit for Typst, Quarto, and editable PowerPoint (`.pptx`).**

`kitPoster` pairs classic `sciposter` academic structure with crisp Bootswatch Brite / Neo-Brutalist geometry (`2.3pt #141414` borders, hard offset shadows, `1`–`6` split-badge section bars, unnumbered bold subheadings, pure APA 7th three-line tables, and optical CJK–Latin typography calibration). Switch background themes in one line via **`bg-theme`**: `"clean"` (default), `"wave"`, `"grid"`, `"split"`, or **`"kit"`** (full decorative watercolor + watermark + bottom banner asset pack).

> **Demo Disclaimer:** Every example poster in this repository uses **100% synthetic, fictional data, authors, universities, conferences, and references** strictly for layout demonstration.

---

## Complete Preview Gallery (`{Blank, Decorative} × {3-Col, 2-Col} × {ZH, EN}`)

### Traditional Chinese (`lang: "zh"`)

| 3-Column · `bg-theme: "clean"` ([`zh_3col.typ`](examples/zh_3col.typ)) | 3-Column · `bg-theme: "kit"` ([`zh_3col.typ`](examples/zh_3col.typ)) |
| :---: | :---: |
| ![ZH 3-Col Blank](docs/previews/poster_zh_3col_blank.png) | ![ZH 3-Col KIT BG](docs/previews/poster_zh_3col_kitbg.png) |

| 2-Column · `bg-theme: "clean"` ([`zh_2col.typ`](examples/zh_2col.typ)) | 2-Column · `bg-theme: "kit"` ([`zh_2col.typ`](examples/zh_2col.typ)) |
| :---: | :---: |
| ![ZH 2-Col Blank](docs/previews/poster_zh_2col_blank.png) | ![ZH 2-Col KIT BG](docs/previews/poster_zh_2col_kitbg.png) |

### English (`lang: "en"`)

| 3-Column · `bg-theme: "clean"` ([`en_3col.typ`](examples/en_3col.typ)) | 3-Column · `bg-theme: "kit"` ([`en_3col.typ`](examples/en_3col.typ)) |
| :---: | :---: |
| ![EN 3-Col Blank](docs/previews/poster_en_3col_blank.png) | ![EN 3-Col KIT BG](docs/previews/poster_en_3col_kitbg.png) |

| 2-Column · `bg-theme: "clean"` ([`en_2col.typ`](examples/en_2col.typ)) | 2-Column · `bg-theme: "kit"` ([`en_2col.typ`](examples/en_2col.typ)) |
| :---: | :---: |
| ![EN 2-Col Blank](docs/previews/poster_en_2col_blank.png) | ![EN 2-Col KIT BG](docs/previews/poster_en_2col_kitbg.png) |

### Built-In Pure-Vector Background Themes (`bg-theme`) × Color Presets (`preset`)

Zero extra image files, 100% MIT-licensed pure vector geometry (`∞ DPI`) — works identically on **Typst Universe (`typst.app`)**, local Typst, and Quarto (`4 presets × 4 bg-themes = 16 combinations`):

| `bg-theme: "wave"` (`preset: "kit"`) | `bg-theme: "grid"` (`preset: "navy"`) | `bg-theme: "split"` (`preset: "crimson"`) |
| :---: | :---: | :---: |
| ![Wave Theme](docs/previews/theme_wave.png) | ![Grid Theme](docs/previews/theme_grid.png) | ![Split Theme](docs/previews/theme_split.png) |

---

## How to Use `kitPoster` (3 Workflows)

Choose whichever environment fits your workflow — all three compile from the exact same single-source engine (`_extensions/kit-poster/sciposter.typ`):

| Workflow | Needs Local Install? | Outputs | Best For |
| :--- | :--- | :--- | :--- |
| **1. Local Quarto CLI** | Yes ([Quarto](https://quarto.org/) — *Typst is bundled!*) | Print-ready PDF + Editable `.pptx` | Markdown / R / Python users & co-authors needing PowerPoint |
| **2. Local Typst CLI / VS Code** | Yes ([Typst](https://typst.app/open-source/) or [Tinymist](https://marketplace.visualstudio.com/items?itemName=myriad-dreamin.tinymist)) | Print-ready PDF + PNG | Fast live-preview Typst authoring without Quarto |
| **3. Typst Web App (`typst.app`)** | **No** (browser only!) | Print-ready PDF + PNG | Zero-install editing in the browser (includes Roboto & Noto Sans CJK TC) |

---

### Option 1: Local Quarto CLI (Recommended for `.qmd` → PDF + Editable `.pptx`)

Install [Quarto](https://quarto.org/docs/get-started/) (`>= 1.5`; Typst is built in — no separate Typst install needed).

Create a starter poster project directly from GitHub:

```bash
quarto use template jiewenTsai/kitPoster
```

Or add the extension to an existing Quarto project:

```bash
quarto add jiewenTsai/kitPoster
```

Render to A0 PDF (and optionally editable A0 PowerPoint via [`uv`](https://docs.astral.sh/uv/)):

```bash
# Print-ready A0 PDF
quarto render template.qmd

# Windows PowerShell: PDF + editable A0 PPTX
.\tools\render.ps1 template.qmd -Pptx

# macOS / Linux: PDF + editable A0 PPTX
./tools/render.sh template.qmd --pptx

# Export editable PPTX with either clean or kit background theme without editing YAML
uv run tools/md_to_pptx.py template.qmd -o poster_blank.pptx --bg-theme clean
uv run tools/md_to_pptx.py template.qmd -o poster_kitbg.pptx --bg-theme kit
```

---

### Option 2: Local Typst CLI (Lightweight, No Quarto Required)

Clone this repository and compile any of the 8 examples:

```powershell
# Windows PowerShell (automatically finds standalone typst or Quarto's bundled typst)
.\tools\render.ps1 examples\zh_3col.typ -PreviewPng
.\tools\render.ps1 examples\en_2col.typ -PreviewPng
```

```bash
# macOS / Linux
typst compile --root . examples/zh_3col.typ examples/zh_3col.pdf
```

*(Optional)* For 100% print-exact `Roboto` + `Noto Sans CJK TC` + `Noto Sans Math` metrics locally (SIL OFL 1.1 / Apache 2.0), fetch the static font pack once:

```powershell
.\tools\fetch_fonts.ps1   # Windows
./tools/fetch_fonts.sh    # macOS / Linux
```

---

### Option 3: Typst Web App (`https://typst.app` — Zero Local Install)

`kitPoster` works directly in the Typst web editor (which already pre-installs **Roboto**, **Noto Sans CJK TC**, and automatically fetches `@preview/cades:0.3.1` for vector QR codes):

1. Download this repository as a ZIP (or clone it) and create a new empty project on [typst.app](https://typst.app).
2. Upload the following into your web project:
   - `_extensions/kit-poster/sciposter.typ`
   - `_extensions/kit-poster/assets/` (keep `demo/` and/or `kit/` inside the same `assets/` folder next to `sciposter.typ`)
   - One starter `.typ` file (e.g., `examples/zh_3col.typ`) and `figures/`
3. In your `.typ` file, update the first line to match where you placed `sciposter.typ` (for example, `#import "_extensions/kit-poster/sciposter.typ": *` or `#import "sciposter.typ": *` if placed at the project root) and edit live in the browser.

> **Publishing to Typst Universe:** You do **not** need a separate GitHub repo. Run `.\tools\build_universe_pkg.ps1 -GitHubUser jiewenTsai` to generate a lean, 100% MIT-licensed submission folder (`dist/typst-universe/packages/preview/kit-poster/1.0.0/`, `~383 KB` total including thumbnail & demo figures) ready to PR into [`typst/packages`](https://github.com/typst/packages). Once merged, any `typst.app` user can start with `#import "@preview/kit-poster:1.0.0": *` and pick from all 16 pure-vector `preset × bg-theme` combinations (`clean`, `wave`, `grid`, `split`).

---

## Customizing Logos, Colors & Backgrounds

All bundled assets live inside `_extensions/kit-poster/assets/`:

- **`assets/demo/`** — Generic open-source circular badges (`lab-badge.svg`, `univ-badge.svg`). Default in blank examples via `"demo-lab"` / `"demo-univ"` (Quarto) or `demo-lab-logo()` / `demo-univ-logo()` (Typst).
- **`assets/kit/`** — Toggleable 100% pure-vector SVG KIT decorative pack (`watercolor-top.svg`, `kit-bird-badge.svg`, `kit-watermark-bird.svg`, `kit-children-banner-compact.svg`, `ntnu-badge-red/blue/classic.svg`). Enable in one line with **`bg-theme: "kit"`** plus `"kit-bird"` / `"ntnu-red"` (Quarto) or `kit-bird-emblem()` / `ntnu-logo(color: "red" | "blue" | "classic")` (Typst).

**Bring your own logo or background:**

```yaml
# Quarto YAML (template.qmd)
left-logo: "path/to/your-lab-logo.svg"    # automatically framed in a Brite circular badge
right-logo: "path/to/your-univ-seal.png"
format:
  kit-poster-typst:
    paper: "a0"          # "a0" | "a1" | "a2" | "a3" | "90x120"
    orientation: "portrait"  # "portrait" | "landscape"
    columns: 3           # 2 or 3
    lang: "en"           # "zh" | "en"
    preset: "navy"       # "kit" | "navy" | "crimson" | "sienna"
    bg-theme: "grid"     # "clean" | "wave" | "grid" | "split" | "kit"
```

```typst
// Pure Typst (.typ) — zero-noise arrays & auto-scaled badges
authors: ("Hsiao-Yuan Lin¹", "Da-Fang Chen²", "Szu-Yuan Chang³"),
institute: ("¹Dept. of Quantitative Studies, FFU", "²Center for Measurement, NIFC"),
email: "author@example.org",
left-logo: circle-badge()[#image("your-lab-logo.svg", height: 40mm)],
right-logo: circle-badge()[#image("your-univ-seal.png", height: 40mm)],
font: auto,         // Optional custom font family (e.g. `("Inter", "PingFang TC")`)
bg-theme: "wave",   // "clean" | "wave" | "grid" | "split" | "kit"
```

---

## Minimal Grammar Cheat Sheet

| Element | Pure Typst (`.typ`) | Quarto Markdown (`.qmd`) |
| :--- | :--- | :--- |
| Section header (`1`–`6` split badge, auto multi-line) | `= Section Title` | `# Section Title` |
| Subheading (unnumbered bold) | `== Subheading` | `## Subheading` |
| Unified Brite box (text, figure, APA table, equation) | `#poster-box(title: [...], note: [...])[...]` | `::: {.box title="..." note="..."}` |
| Horizontal step pipeline (no nested boxes) | `#step-row(("1", [Step], [Desc]), ...)` | `- 1 \| Step \| Desc` inside `.box` |
| APA table significance alignment | `#sig-head[Slope _b_]` / `#sig("0.28***")` | Standard Markdown table `0.28***` |
| Column break | `#colbreak()` | `::: {.colbreak}` |
| APA 7th references (hanging indent) | `#references[...]` | `::: {.references}` |
| Highlight key metric or phrase | `#metric[+1.25 _SD_]` | `**+1.25 *SD***` |

---

## Repository Structure

```text
kitPoster/
├── _extensions/kit-poster/       # Standalone Quarto extension + single-source Typst engine
│   ├── _extension.yml
│   ├── sciposter.typ             # Core Typst poster engine
│   ├── template.typ              # Quarto -> Typst bridge
│   ├── poster-blocks.lua         # Minimal 3-div filter (.box / .colbreak / .references)
│   └── assets/
│       ├── demo/                 # Generic open-source circular badges
│       └── kit/                  # Toggleable KIT watercolor, watermark, banner & badge pack
├── typst/sciposter.typ           # Pure Typst entrypoint re-export
├── typst.toml                    # Typst package manifest
├── template.qmd                  # Starter template for `quarto use template`
├── examples/                     # 4 clean starter templates: zh_3col, zh_2col, en_3col, en_2col
├── figures/                      # Reproducible synthetic vector SVGs
├── docs/previews/                # All 8 optimized PNG previews for README
└── tools/
    ├── md_to_pptx.py             # Quarto/Markdown -> editable A0 PPTX converter
    ├── render.ps1 / render.sh    # Cross-platform build wrappers
    ├── fetch_fonts.ps1 / .sh     # Optional static Google Fonts downloader
    └── generate_demo_figures.py  # Script to regenerate synthetic SVG figures
```

## License

MIT License — see [LICENSE](LICENSE).
