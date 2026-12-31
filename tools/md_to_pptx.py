# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-pptx>=1.0.2",
#   "pyyaml>=6.0",
#   "pillow>=10.0",
#   "qrcode>=7.4",
# ]
# ///
"""
md_to_pptx.py
Converts a Quarto (.qmd) or Markdown (.md) poster file into a natively editable
A0/A1/A2/A3/90x120 PowerPoint (.pptx) with near-1:1 visual parity to `typst/sciposter.typ`:
  - Exact bundled font-metric wrapping (Pillow + fonts/NotoSansCJKtc + Roboto)
  - Real PowerPoint XML superscripts/subscripts & nested **bold** / *italic* parsing
  - Real APA 3-line booktabs XML borders (no gridlines) & proportional column widths
  - Real APA 7th hanging-indent references
  - 300-PPI Typst-typeset math equations ($$...$$) & 300-PPI SVG rasterization
  - Crisp scannable QR codes (Author QR + Poster Footer QR)

Usage:
    uv run tools/md_to_pptx.py examples/sciposter_quarto.qmd
    uv run tools/md_to_pptx.py examples/sciposter_quarto.qmd -o out/poster.pptx --preset kit
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import qrcode
import yaml
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Cm, Pt


PAPER_SIZES_CM: dict[str, tuple[float, float]] = {
    "a0": (83.96, 118.82),
    "a1": (59.40, 83.96),
    "a2": (41.98, 59.40),
    "a3": (29.70, 41.98),
    "90x120": (90.00, 120.00),
}

PRESETS: dict[str, dict[str, Any]] = {
    "kit":     {"page_bg": "FAF7F0", "primary": "006835", "accent": "C4D032", "tint": "EAF4EC", "ink": "141414", "card_bg": "FFFFFF", "line": "D6D2C6", "muted": "555550", "rounded": True},
    "navy":    {"page_bg": "FAF7F0", "primary": "234072", "accent": "E0B43C", "tint": "EAF0F8", "ink": "141414", "card_bg": "FFFFFF", "line": "D6D2C6", "muted": "555550", "rounded": True},
    "crimson": {"page_bg": "FFFFFF", "primary": "8E1919", "accent": "E0B873", "tint": "F7ECEC", "ink": "141414", "card_bg": "FFFFFF", "line": "D6D2C6", "muted": "555550", "rounded": False},
    "sienna":  {"page_bg": "FFFFFF", "primary": "9E4A24", "accent": "DFB565", "tint": "F8F0EA", "ink": "141414", "card_bg": "FFFFFF", "line": "D6D2C6", "muted": "555550", "rounded": False},
}

FONT_SETS: dict[str, dict[str, Any]] = {
    "ms": {
        "latin": "Arial",
        "cjk": "Microsoft JhengHei",
        "math": "Cambria Math",
        "mono": "Consolas",
        # Measured OS/2 (ascent + descent) / em ratios in PowerPoint DirectWrite
        "box_factor_latin": 1.15,
        "box_factor_cjk": 1.35,
    },
    "noto": {
        "latin": "Roboto",
        "cjk": "Noto Sans CJK TC",
        "math": "Noto Sans Math",
        "mono": "Noto Sans Mono",
        "box_factor_latin": 1.16,
        "box_factor_cjk": 1.28,
    },
}

ACTIVE_FONT_SET: dict[str, Any] = FONT_SETS["ms"]


def hex_rgb(code: str) -> RGBColor:
    c = code.lstrip("#")
    return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def find_quarto_tool(name: str) -> str | None:
    """Locate Typst/Pandoc on Windows, macOS (Intel/Apple Silicon), or Linux."""
    exe = shutil.which(name)
    if exe:
        return exe
    quarto = shutil.which("quarto")
    if quarto:
        qdir = Path(quarto).resolve().parent
        for sub in ("tools", "tools/x86_64", "tools/aarch64"):
            for fname in (name, f"{name}.exe"):
                cand = qdir / sub / fname
                if cand.exists():
                    return str(cand)
    return None


# =============================================================================
# Font-Metric Exact Wrapping (supports Windows MS defaults & bundled Noto/Roboto)
# =============================================================================
class FontMeasurer:
    def __init__(self, repo_root: Path, font_set: str = "ms"):
        self.fonts_dir = repo_root / "fonts"
        self.win_fonts = Path("C:/Windows/Fonts")
        self.font_set = font_set if font_set in FONT_SETS else "ms"
        self.spec = FONT_SETS[self.font_set]
        self._cache: dict[tuple[str, bool, int], ImageFont.FreeTypeFont | None] = {}

    def _load_first(self, candidates: list[tuple[Path, int]], px: int) -> ImageFont.FreeTypeFont | None:
        for fp, idx in candidates:
            if fp.exists():
                try:
                    return ImageFont.truetype(str(fp), px, index=idx)
                except Exception:
                    continue
        return None

    def _get_font(self, kind: str, bold: bool, px: int) -> ImageFont.FreeTypeFont | None:
        key = (kind, bold, px)
        if key not in self._cache:
            cands: list[tuple[Path, int]] = []
            if self.font_set == "ms":
                if kind == "cjk":
                    cands += [
                        (self.win_fonts / ("msjhbd.ttc" if bold else "msjh.ttc"), 0),
                        (self.fonts_dir / ("NotoSansCJKtc-Bold.otf" if bold else "NotoSansCJKtc-Regular.otf"), 0),
                    ]
                elif kind == "math":
                    cands += [
                        (self.win_fonts / "cambria.ttc", 1),
                        (self.win_fonts / "arial.ttf", 0),
                    ]
                else:
                    cands += [
                        (self.win_fonts / ("arialbd.ttf" if bold else "arial.ttf"), 0),
                        (self.fonts_dir / ("Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf"), 0),
                    ]
            else:
                if kind == "cjk":
                    cands += [
                        (self.fonts_dir / ("NotoSansCJKtc-Bold.otf" if bold else "NotoSansCJKtc-Regular.otf"), 0),
                        (self.win_fonts / ("msjhbd.ttc" if bold else "msjh.ttc"), 0),
                    ]
                else:
                    cands += [
                        (self.fonts_dir / ("Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf"), 0),
                        (self.win_fonts / ("arialbd.ttf" if bold else "arial.ttf"), 0),
                    ]
            self._cache[key] = self._load_first(cands, px)
        return self._cache[key]

    def _is_cjk_char(self, ch: str) -> bool:
        o = ord(ch)
        return (0x3000 <= o <= 0x9FFF) or (0xF900 <= o <= 0xFAFF) or (0xFF00 <= o <= 0xFFEF)

    def text_width_cm(self, plain: str, font_pt: float, bold: bool = False, math: bool = False) -> float:
        # Render-measure at 72 DPI so 1 px == 1 pt == 0.0352778 cm
        px = max(8, int(round(font_pt)))
        f_cjk = self._get_font("cjk", bold, px)
        f_lat = self._get_font("math" if math else "latin", bold, px)
        if f_cjk is None and f_lat is None:
            pts = sum((1.04 if self._is_cjk_char(ch) else 0.57) * font_pt for ch in plain)
            return pts * 0.0352778
        total_px = 0.0
        for ch in plain:
            f = f_cjk if (self._is_cjk_char(ch) and not math and f_cjk) else (f_lat or f_cjk)
            total_px += f.getlength(ch) if f else (font_pt * 0.62)
        return total_px * 0.0352778

    def count_lines(self, text: str, max_w_cm: float, font_pt: float, bold: bool = False) -> int:
        spans = parse_inline_spans(text)
        if not spans:
            return 1
        # Conservative 4% safety buffer for PowerPoint DirectWrite kerning & word-wrap margin
        usable = max(max_w_cm * 0.96, 1.5)
        lines = 1
        cur_w = 0.0
        for sp in spans:
            sp_bold = bold or sp["bold"]
            sp_math = bool(sp.get("math"))
            sp_pt = font_pt * (0.70 if (sp["sup"] or sp["sub"]) else (0.96 if sp_math else 1.0))
            tokens = re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]|\S+\s*|\s+", sp["text"])
            for tok in tokens:
                tw = self.text_width_cm(tok, sp_pt, bold=sp_bold, math=sp_math)
                if cur_w > 0 and cur_w + tw > usable:
                    lines += 1
                    cur_w = tw
                else:
                    cur_w += tw
        return lines

    def height_cm(self, text: str, max_w_cm: float, font_pt: float, line_spacing: float = 1.24, bold: bool = False, is_cjk: bool = True) -> float:
        n_lines = self.count_lines(text, max_w_cm, font_pt, bold=bold)
        box_factor = self.spec["box_factor_cjk"] if is_cjk else self.spec["box_factor_latin"]
        return n_lines * (font_pt * 0.0352778 * line_spacing * box_factor) + (0.16 if is_cjk else 0.12)


def strip_inline_markup(text: str) -> str:
    t = str(text)
    t = t.replace("\\*", "*")
    t = re.sub(r"\*\*|\*|_|`|\^|\$", "", t)
    t = re.sub(r"\{([^}]*)\}", r"\1", t)
    return t.strip()


# =============================================================================
# Inline Markdown Parser (nested **bold**, *italic*, ^super^, $math$)
# =============================================================================
def parse_inline_spans(text: str) -> list[dict[str, Any]]:
    """Tokenize inline Markdown into styled spans (supports nesting like **+1.25 *SD***, ^***^, inline $math$, and APA p-value stars)."""
    s = str(text).replace("\\*", "\uE000")
    # Protect APA significance stars after decimals (e.g., `0.14*`, `0.28***`, `* p < .05`) without touching `**RQ1**`!
    s = re.sub(r"(?<=\.\d)(\*{1,3})(?!\*)", lambda m: "\uE000" * len(m.group(1)), s)
    s = re.sub(r"(?<=\.\d\d)(\*{1,3})(?!\*)", lambda m: "\uE000" * len(m.group(1)), s)
    s = re.sub(r"(?<![A-Za-z0-9*])(\*{1,3})(?=\s+[pP]\s*<)", lambda m: "\uE000" * len(m.group(1)), s)
    # Translate common LaTeX inline Greek/math macros cleanly
    for macro, sym in (
        ("\\sum", "∑"), ("\\{", "{"), ("\\}", "}"),
        ("\\chi", "χ"), ("\\alpha", "α"), ("\\beta", "β"), ("\\lambda", "λ"),
        ("\\delta", "δ"), ("\\theta", "θ"), ("\\Delta", "Δ"), ("\\equiv", "≡"), ("\\in", "∈"),
    ):
        s = s.replace(macro, sym)
    spans: list[dict[str, Any]] = []
    buf: list[str] = []
    bold = False
    italic = False
    sup = False
    sub = False
    in_math = False
    i = 0
    n = len(s)

    def flush():
        if buf:
            txt = "".join(buf).replace("\uE000", "*")
            spans.append({"text": txt, "bold": bold, "italic": italic, "sup": sup, "sub": sub, "math": in_math})
            buf.clear()

    while i < n:
        ch = s[i]
        if ch == "$":
            flush()
            in_math = not in_math
            italic = in_math
            i += 1
            continue
        if in_math and ch in ("_", "^"):
            flush()
            is_sup = (ch == "^")
            i += 1
            if i < n and s[i] == "{":
                end = s.find("}", i + 1)
                if end != -1:
                    spans.append({"text": s[i + 1 : end], "bold": bold, "italic": not is_sup, "sup": is_sup, "sub": not is_sup, "math": True})
                    i = end + 1
                    continue
            if i < n:
                spans.append({"text": s[i], "bold": bold, "italic": not is_sup, "sup": is_sup, "sub": not is_sup, "math": True})
                i += 1
                continue
        if not in_math and s[i : i + 2] == "**":
            flush()
            bold = not bold
            i += 2
            continue
        if not in_math and ch in ("*", "_"):
            # Only treat `_` as italic when bounding words/letters
            flush()
            italic = not italic
            i += 1
            continue
        if not in_math and ch == "^":
            flush()
            sup = not sup
            i += 1
            continue
        if not in_math and ch == "`":
            i += 1
            continue
        buf.append(ch)
        i += 1

    flush()
    return spans


def set_run_baseline(run, pct_thousands: int):
    rPr = run._r.get_or_add_rPr()
    rPr.set("baseline", str(pct_thousands))


def set_run_fonts(run, latin_font: str, ea_font: str):
    """Set explicit OOXML <a:latin>, <a:ea>, and <a:cs> so bilingual text uses Arial + Microsoft JhengHei cleanly."""
    run.font.name = latin_font
    rPr = run._r.get_or_add_rPr()
    for tag, face in (("a:ea", ea_font), ("a:cs", latin_font)):
        for old in rPr.findall(qn(tag)):
            rPr.remove(old)
        el = OxmlElement(tag)
        el.set("typeface", face)
        rPr.append(el)


def add_rich_runs(
    paragraph,
    text: str,
    font_name: str,
    font_size: float,
    color: RGBColor,
    default_bold: bool = False,
    sup_color: RGBColor | None = None,
):
    latin_default = font_name
    ea_default = ACTIVE_FONT_SET["cjk"]
    math_default = ACTIVE_FONT_SET["math"]
    for sp in parse_inline_spans(text):
        if not sp["text"]:
            continue
        run = paragraph.add_run()
        run.text = sp["text"]
        is_math = bool(sp.get("math"))
        set_run_fonts(run, math_default if is_math else latin_default, ea_default)
        run.font.size = Pt(font_size * (0.96 if is_math else 1.0))
        run.font.bold = default_bold or sp["bold"]
        run.font.italic = sp["italic"]
        if sp["sup"]:
            set_run_baseline(run, 30000)
            run.font.color.rgb = sup_color or color
        elif sp["sub"]:
            set_run_baseline(run, -25000)
            run.font.color.rgb = color
        else:
            run.font.color.rgb = color


def set_hanging_indent(paragraph, indent_cm: float):
    pPr = paragraph._p.get_or_add_pPr()
    emu = int(Cm(indent_cm))
    pPr.set("marL", str(emu))
    pPr.set("indent", str(-emu))


def disable_shape_shadow(shape):
    spPr = shape._element.spPr
    eff = OxmlElement("a:effectLst")
    spPr.append(eff)


def set_cell_border(cell, side: str, width_pt: float | None, color_hex: str | None = None):
    """Set or clear a PowerPoint table cell border (`lnL`, `lnR`, `lnT`, `lnB`)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tag = f"a:{side}"
    for old in tcPr.findall(qn(tag)):
        tcPr.remove(old)
    ln = OxmlElement(tag)
    if width_pt is None or width_pt <= 0:
        ln.append(OxmlElement("a:noFill"))
    else:
        ln.set("w", str(int(width_pt * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", (color_hex or "141414").lstrip("#").upper())
        sf.append(srgb)
        ln.append(sf)
    tcPr.append(ln)


# =============================================================================
# High-Res Asset, Native OOXML SVG & Equation Rendering via Bundled Typst
# =============================================================================
_SVG_COUNTER = 0


def attach_svg_blip(slide, pic, svg_path: Path | None):
    """Attach native Office 2016+ SVG vector blip (`asvg:svgBlip`) alongside the PNG fallback."""
    global _SVG_COUNTER
    if svg_path is None or not svg_path.exists() or svg_path.suffix.lower() != ".svg":
        return
    _SVG_COUNTER += 1
    part_uri = PackURI(f"/ppt/media/vector_{_SVG_COUNTER}.svg")
    svg_part = Part(part_uri, "image/svg+xml", slide.part.package, svg_path.read_bytes())
    svg_rId = slide.part.relate_to(svg_part, RT.IMAGE)
    blip = pic._element.blipFill.blip
    extLst = blip.find(qn("a:extLst"))
    if extLst is None:
        extLst = parse_xml('<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        blip.append(extLst)
    ext = parse_xml(
        f'<a:ext xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
        f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" '
        f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{svg_rId}"/>'
        f'</a:ext>'
    )
    extLst.append(ext)


def resolve_image_asset(
    raw_path: str,
    base_dir: Path,
    repo_root: Path,
    tmp_dir: Path,
    fallback_ppi: int = 220,
) -> tuple[Path | None, Path | None]:
    """Resolve an image path into `(png_fallback_path, native_svg_path_or_None)`."""
    if not raw_path:
        return None, None
    ext_assets = repo_root / "_extensions" / "kit-poster" / "assets"
    shortcuts = {
        "demo-lab": ext_assets / "demo" / "lab-badge.svg",
        "demo-univ": ext_assets / "demo" / "univ-badge.svg",
        "kit-bird": ext_assets / "kit" / "kit-bird-badge.svg",
        "ntnu-red": ext_assets / "kit" / "ntnu-badge-red.svg",
        "ntnu-blue": ext_assets / "kit" / "ntnu-badge-blue.svg",
        "ntnu-classic": ext_assets / "kit" / "ntnu-badge-classic.svg",
    }
    if raw_path in shortcuts and shortcuts[raw_path].exists():
        p = shortcuts[raw_path]
    else:
        p = (repo_root / raw_path.lstrip("/")) if raw_path.startswith("/") else (base_dir / raw_path)
        if not p.exists():
            p = repo_root / raw_path.lstrip("/")
        if not p.exists():
            p = ext_assets / raw_path.lstrip("/").removeprefix("assets/")
    if not p.exists():
        return None, None
    if p.suffix.lower() != ".svg":
        return p, None

    svg_src = p
    # Only reuse a sibling PNG if it is newer than the SVG source
    svg_mtime = p.stat().st_mtime
    for cand in (p.with_name(f"{p.stem}-h1024.png"), p.with_suffix(".png")):
        if cand.exists() and cand.stat().st_mtime >= svg_mtime:
            return cand, svg_src

    typst_exe = find_quarto_tool("typst")
    if typst_exe:
        out_png = tmp_dir / f"{p.stem}_{fallback_ppi}dpi.png"
        if not out_png.exists():
            rel_img = "/" + p.resolve().relative_to(repo_root.resolve()).as_posix()
            # Use stdin (`-`) so Typst `--root` never rejects a temp file outside the repo!
            typ_src = f'#set page(width: auto, height: auto, margin: 0pt, fill: none)\n#image("{rel_img}")\n'
            cmd = [typst_exe, "compile", "--root", str(repo_root)]
            if (repo_root / "fonts").exists():
                cmd += ["--font-path", str(repo_root / "fonts")]
            cmd += ["--format", "png", "--ppi", str(fallback_ppi), "-", str(out_png)]
            res = subprocess.run(cmd, input=typ_src, capture_output=True, text=True, encoding="utf-8")
            if res.returncode == 0 and out_png.exists():
                return out_png, svg_src
        elif out_png.exists():
            return out_png, svg_src
    return None, svg_src


def resolve_raster_image(raw_path: str, base_dir: Path, repo_root: Path, tmp_dir: Path) -> Path | None:
    png_p, _ = resolve_image_asset(raw_path, base_dir, repo_root, tmp_dir)
    return png_p


def render_math_block_png(
    md_math: str,
    width_cm: float,
    font_pt: float,
    repo_root: Path,
    tmp_dir: Path,
    font_spec: dict[str, Any] | None = None,
) -> Path | None:
    """Compile Markdown $$...$$ equations via Pandoc -> Typst -> 300 PPI transparent PNG."""
    pandoc_exe = find_quarto_tool("pandoc")
    typst_exe = find_quarto_tool("typst")
    if not (pandoc_exe and typst_exe):
        return None
    fspec = font_spec or ACTIVE_FONT_SET
    math_font = fspec["math"]
    latin_font = fspec["latin"]
    cjk_font = fspec["cjk"]
    h = hashlib.md5(f"{math_font}:{md_math}".encode("utf-8")).hexdigest()[:10]
    out_png = tmp_dir / f"eq_{h}.png"
    if out_png.exists():
        return out_png

    conv = subprocess.run([pandoc_exe, "-f", "markdown", "-t", "typst"], input=md_math, capture_output=True, text=True, encoding="utf-8")
    if conv.returncode != 0 or not conv.stdout.strip():
        return None

    typ_code = (
        f'#set page(width: {width_cm:.2f}cm, height: auto, margin: (x: 0.2cm, y: 0.15cm), fill: none)\n'
        f'#set text(font: ("{latin_font}", "{cjk_font}"), size: {font_pt:.1f}pt, fill: rgb("#141414"))\n'
        f'#show math.equation: set text(font: ("{math_font}", "Noto Sans Math", "New Computer Modern Math"))\n'
        '#set math.equation(numbering: "(1)")\n'
        '#show math.equation.where(block: true): set block(above: 0.55em, below: 0.55em)\n'
        + conv.stdout
    )
    src_typ = tmp_dir / f"eq_{h}.typ"
    src_typ.write_text(typ_code, encoding="utf-8")
    cmd = [typst_exe, "compile"]
    if (repo_root / "fonts").exists():
        cmd += ["--font-path", str(repo_root / "fonts")]
    cmd += ["--format", "png", "--ppi", "300", str(src_typ), str(out_png)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return out_png if (res.returncode == 0 and out_png.exists()) else None


def make_qr_png(url: str, out_path: Path) -> Path:
    qr = qrcode.QRCode(border=1, box_size=12, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image(fill_color="#141414", back_color="#FFFFFF").save(out_path)
    return out_path


# =============================================================================
# QMD / Markdown Parser (Minimal 3-div schema: `.box`, `.colbreak`, `.references`)
# =============================================================================
def parse_qmd(text: str) -> tuple[dict[str, Any], str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, flags=re.S)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def extract_format_opts(meta: dict[str, Any]) -> dict[str, Any]:
    opts: dict[str, Any] = {}
    fmt = meta.get("format")
    if isinstance(fmt, dict):
        for k, v in fmt.items():
            if "kit-poster" in str(k) and isinstance(v, dict):
                opts.update(v)
    for k in (
        "paper", "orientation", "columns", "lang", "body-size", "preset", "pptx-font-set",
        "bg-theme", "kit-bg", "bg-style", "bottom-banner", "watermark",
        "conference", "institute", "email", "left-logo", "right-logo", "foot-logo",
        "author-qrs", "author-qr-url", "author-qr-label", "qr-url", "qr-label",
        "takeaways", "takeaways-label",
    ):
        if k in meta and k not in opts:
            opts[k] = meta[k]
    return opts


def parse_blocks(md_body: str) -> list[dict[str, Any]]:
    lines = md_body.splitlines()
    blocks: list[dict[str, Any]] = []
    i, n = 0, len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                i += 1
            i += 1
            continue

        # Greedy `{(.*)}` so `{0, 0.5, 1, 2, 3}` inside note="..." never truncates!
        if stripped.startswith(":::"):
            m = re.match(r"^:::\s*\{(.*)\}\s*$", stripped)
            if m:
                attrs_raw = m.group(1)
                classes = re.findall(r"(?:^|\s)\.([A-Za-z0-9_-]+)", attrs_raw)
                attrs = dict(re.findall(r'([A-Za-z0-9_-]+)="([^"]*)"', attrs_raw))
                inner_lines: list[str] = []
                i += 1
                while i < n and not re.match(r"^:::\s*$", lines[i].strip()):
                    inner_lines.append(lines[i])
                    i += 1
                i += 1
                inner = "\n".join(inner_lines).strip()

                if "colbreak" in classes:
                    blocks.append({"type": "colbreak"})
                elif "box" in classes:
                    non_empty = [l.strip() for l in inner_lines if l.strip()]
                    if non_empty and all(re.match(r"^[-*]\s+.+\|.+\|.+$", l) for l in non_empty):
                        steps = []
                        for l in non_empty:
                            parts = [p.strip() for p in re.sub(r"^[-*]\s+", "", l).split("|")]
                            steps.append((parts[0], parts[1], parts[2]))
                        blocks.append({"type": "pipeline", "title": attrs.get("title", ""), "note": attrs.get("note", ""), "steps": steps})
                    elif len(non_empty) == 1 and re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", non_empty[0]):
                        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", non_empty[0])
                        blocks.append({"type": "figure", "title": attrs.get("title", im.group(1).strip()), "note": attrs.get("note", ""), "path": im.group(2).strip()})
                    elif any(l.startswith("|") for l in non_empty):
                        rows = []
                        tbl_lines = [l for l in non_empty if l.startswith("|")]
                        for idx, tl in enumerate(tbl_lines):
                            if idx == 1 and re.match(r"^\|[\s:\-|]+\|?$", tl):
                                continue
                            rows.append([c.strip() for c in tl.strip("|").split("|")])
                        blocks.append({"type": "table", "title": attrs.get("title", ""), "note": attrs.get("note", ""), "rows": rows})
                    elif any(l.startswith("$$") for l in non_empty):
                        blocks.append({"type": "eq_box", "title": attrs.get("title", ""), "note": attrs.get("note", ""), "body": inner})
                    else:
                        blocks.append({"type": "box", "title": attrs.get("title", ""), "note": attrs.get("note", ""), "body": inner})
                elif "references" in classes:
                    entries = [p.strip() for p in re.split(r"\n\s*\n", inner) if p.strip()]
                    blocks.append({"type": "references", "title": attrs.get("title", ""), "entries": entries})
                continue
            i += 1
            continue

        hm = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if hm:
            blocks.append({"type": f"h{len(hm.group(1))}", "text": hm.group(2).strip()})
            i += 1
            continue

        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if im:
            blocks.append({"type": "figure", "title": im.group(1).strip(), "note": "", "path": im.group(2).strip()})
            i += 1
            continue

        if re.match(r"^([-*+]|\d+\.)\s+", stripped):
            items, is_num = [], bool(re.match(r"^\d+\.\s+", stripped))
            while i < n and re.match(r"^([-*+]|\d+\.)\s+", lines[i].strip()):
                items.append(re.sub(r"^([-*+]|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "list", "items": items, "ordered": is_num})
            continue

        para_lines = []
        while i < n:
            cur = lines[i].strip()
            if not cur or cur.startswith(("#", ":::", "```", "![", "|")) or re.match(r"^([-*+]|\d+\.)\s+", cur):
                break
            para_lines.append(cur)
            i += 1
        if para_lines:
            blocks.append({"type": "para", "text": " ".join(para_lines)})

    return blocks


# =============================================================================
# PowerPoint Drawing Primitives
# =============================================================================
def zero_tb_margins(tf):
    tf.margin_left = Cm(0)
    tf.margin_right = Cm(0)
    tf.margin_top = Cm(0)
    tf.margin_bottom = Cm(0)


def add_picture_fit(
    slide,
    img_path: Path,
    left_cm: float,
    top_cm: float,
    max_w_cm: float,
    max_h_cm: float,
    align_x: str = "center",
    svg_path: Path | None = None,
) -> tuple[float, float]:
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    w_cm = max_w_cm
    h_cm = w_cm / aspect
    if h_cm > max_h_cm:
        h_cm = max_h_cm
        w_cm = h_cm * aspect
    x_cm = left_cm + ((max_w_cm - w_cm) / 2 if align_x == "center" else (max_w_cm - w_cm if align_x == "right" else 0.0))
    y_cm = top_cm + (max_h_cm - h_cm) / 2
    pic = slide.shapes.add_picture(str(img_path), Cm(x_cm), Cm(y_cm), width=Cm(w_cm), height=Cm(h_cm))
    attach_svg_blip(slide, pic, svg_path)
    return w_cm, h_cm


def add_card(slide, x_cm: float, y_cm: float, w_cm: float, h_cm: float, fill_hex: str, border_hex: str, border_pt: float, shadow_cm: float = 0.155, rounded: bool = True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    rad_adj = min(0.05, 0.18 / max(min(w_cm, h_cm), 1.0)) if rounded else 0.0
    if shadow_cm > 0:
        sh = slide.shapes.add_shape(shape_type, Cm(x_cm + shadow_cm), Cm(y_cm + shadow_cm), Cm(w_cm), Cm(h_cm))
        if rounded:
            sh.adjustments[0] = rad_adj
        sh.fill.solid()
        sh.fill.fore_color.rgb = hex_rgb(border_hex)
        sh.line.fill.background()
        disable_shape_shadow(sh)
    card = slide.shapes.add_shape(shape_type, Cm(x_cm), Cm(y_cm), Cm(w_cm), Cm(h_cm))
    if rounded:
        card.adjustments[0] = rad_adj
    card.fill.solid()
    card.fill.fore_color.rgb = hex_rgb(fill_hex)
    card.line.color.rgb = hex_rgb(border_hex)
    card.line.width = Pt(border_pt)
    disable_shape_shadow(card)
    return card


def add_brite_card(
    slide,
    x_cm: float,
    y_cm: float,
    w_cm: float,
    h_cm: float,
    hdr_h_cm: float,
    pal: dict[str, Any],
    s: float,
    shadow: bool = True,
    hdr_fill_hex: str | None = None,
):
    """Unified Brite card matching `_brite-card` in `sciposter.typ`: 2.3pt #141414 border, 4.4pt shadow, header + 1.8pt divider."""
    sh_cm = (0.155 * s) if shadow else 0.0
    add_card(slide, x_cm, y_cm, w_cm, h_cm, pal["card_bg"], pal["ink"], 2.3 * s, shadow_cm=sh_cm, rounded=bool(pal.get("rounded", True)))
    if hdr_h_cm > 0:
        inset = 0.045 * s
        hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm + inset), Cm(y_cm + inset), Cm(w_cm - 2 * inset), Cm(hdr_h_cm - inset))
        hdr.fill.solid()
        hdr.fill.fore_color.rgb = hex_rgb(hdr_fill_hex or pal["tint"])
        hdr.line.fill.background()
        disable_shape_shadow(hdr)
        add_hline(slide, x_cm, y_cm + hdr_h_cm, w_cm, pal["ink"], 0.064 * s)


def add_circle_badge(slide, img_path: Path, x_cm: float, y_cm: float, diam_cm: float, pal: dict[str, str], s: float, svg_path: Path | None = None):
    """Brite black-ringed circular badge with crisp subtle shadow matching `_circle-badge` in `sciposter.typ`."""
    sh = 0.105 * s
    sh_ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x_cm + sh), Cm(y_cm + sh), Cm(diam_cm), Cm(diam_cm))
    sh_ov.fill.solid()
    sh_ov.fill.fore_color.rgb = hex_rgb(pal["ink"])
    sh_ov.line.fill.background()
    disable_shape_shadow(sh_ov)

    ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x_cm), Cm(y_cm), Cm(diam_cm), Cm(diam_cm))
    ov.fill.solid()
    ov.fill.fore_color.rgb = hex_rgb("FFFFFF")
    ov.line.color.rgb = hex_rgb(pal["ink"])
    ov.line.width = Pt(2.2 * s)
    disable_shape_shadow(ov)

    pad = diam_cm * 0.03
    add_picture_fit(slide, img_path, x_cm + pad, y_cm + pad, diam_cm - 2 * pad, diam_cm - 2 * pad, align_x="center", svg_path=svg_path)


def add_dual_vbar(slide, x_cm: float, y_cm: float, h_cm: float, pal: dict[str, str], s: float):
    """4.5mm dual-color vertical accent bar beside Conference Name (65% primary / 35% accent)."""
    w = 0.45 * s
    top_h = h_cm * 0.65
    bot_h = h_cm - top_h
    r1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(w), Cm(top_h))
    r1.fill.solid()
    r1.fill.fore_color.rgb = hex_rgb(pal["primary"])
    r1.line.color.rgb = hex_rgb(pal["ink"])
    r1.line.width = Pt(1.5 * s)
    disable_shape_shadow(r1)

    r2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm + top_h), Cm(w), Cm(bot_h))
    r2.fill.solid()
    r2.fill.fore_color.rgb = hex_rgb(pal["accent"])
    r2.line.color.rgb = hex_rgb(pal["ink"])
    r2.line.width = Pt(1.5 * s)
    disable_shape_shadow(r2)


def add_hline(slide, x_cm: float, y_cm: float, w_cm: float, color_hex: str, thick_cm: float = 0.035):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x_cm), Cm(y_cm), Cm(w_cm), Cm(thick_cm))
    bar.fill.solid()
    bar.fill.fore_color.rgb = hex_rgb(color_hex)
    bar.line.fill.background()
    disable_shape_shadow(bar)
    return bar


# =============================================================================
# Main Slide Builder
# =============================================================================
def build_pptx(
    input_path: Path,
    output_path: Path,
    preset_override: str | None = None,
    kit_bg_override: bool | None = None,
    font_set_override: str | None = None,
):
    global ACTIVE_FONT_SET
    repo_root = Path(__file__).resolve().parent.parent
    meta, body = parse_qmd(input_path.read_text(encoding="utf-8"))
    opts = extract_format_opts(meta)

    font_set = (font_set_override or str(opts.get("pptx-font-set", "ms"))).lower()
    if font_set not in FONT_SETS:
        font_set = "ms"
    ACTIVE_FONT_SET = FONT_SETS[font_set]
    fm = FontMeasurer(repo_root, font_set=font_set)

    paper_key = str(opts.get("paper", "a0")).lower()
    orientation = str(opts.get("orientation", "portrait")).lower()
    n_cols = int(opts.get("columns", 3))
    lang = str(opts.get("lang", "zh")).lower()
    is_zh = lang == "zh"
    pal = PRESETS.get((preset_override or str(opts.get("preset", "kit"))).lower(), PRESETS["kit"])

    bg_theme_opt = str(opts.get("bg-theme", "")).lower()
    if kit_bg_override is not None:
        kit_bg = kit_bg_override
    elif bg_theme_opt:
        kit_bg = bg_theme_opt == "kit"
    else:
        kit_bg = bool(opts.get("kit-bg", False))
    bg_style = str(opts.get("bg-style", "watercolor" if kit_bg else "paper")).lower()
    bottom_banner = bool(opts.get("bottom-banner", kit_bg))
    watermark = bool(opts.get("watermark", kit_bg))

    base_w, base_h = PAPER_SIZES_CM.get(paper_key, (83.96, 118.82))
    page_w, page_h = (max(base_w, base_h), min(base_w, base_h)) if orientation == "landscape" else (min(base_w, base_h), max(base_w, base_h))
    s = min(page_w, page_h) / 83.96

    prs = Presentation()
    prs.slide_width = Cm(page_w)
    prs.slide_height = Cm(page_h)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = hex_rgb(pal["page_bg"])

    # Dual-script OOXML: <a:latin> uses Arial/Roboto, <a:ea> uses Microsoft JhengHei/Noto Sans CJK TC
    body_font = ACTIVE_FONT_SET["latin"]
    mono_font = ACTIVE_FONT_SET["mono"]
    raw_bs = str(opts.get("body-size", "32pt")).strip().lower().removesuffix("pt")
    try:
        user_base_pt = float(raw_bs)
    except ValueError:
        user_base_pt = 32.0
    base_pt = user_base_pt * s
    if font_set == "ms":
        # Microsoft JhengHei & Arial have wider glyph advances and taller OS/2 line boxes than Roboto/Noto
        text_pt = (base_pt * 0.855) if is_zh else (base_pt * 0.90)
        body_ls = 1.15 if is_zh else 1.16
        box_ls = 1.12 if is_zh else 1.13
    else:
        text_pt = (base_pt * 0.92) if is_zh else (base_pt * 0.94)
        body_ls = 1.24 if is_zh else 1.16
        box_ls = 1.20 if is_zh else 1.13
    pad_x = 0.88 * s
    pad_y = (0.54 if (is_zh and font_set == "ms") else (0.58 if is_zh else 0.56)) * s
    hdr_py = (0.38 if (is_zh and font_set == "ms") else (0.40 if is_zh else 0.38)) * s
    def measure_h(text: str, max_w: float, pt: float, ls: float = 1.16, bold: bool = False) -> float:
        return fm.height_cm(text, max_w, pt, ls, bold=bold, is_cjk=is_zh)

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        # 1. Decorative Layers (Blank/Split Paper Mode vs Bundled KIT Pack)
        if not kit_bg and bg_theme_opt == "split":
            sb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(0), Cm(0), Cm(page_w), Cm(page_h * 0.105))
            sb.fill.solid()
            sb.fill.fore_color.rgb = hex_rgb(pal["tint"])
            sb.line.fill.background()
            disable_shape_shadow(sb)
            add_hline(slide, 0.0, page_h * 0.105, page_w, pal["ink"], 0.056 * s)
        ext_kit = repo_root / "_extensions" / "kit-poster" / "assets" / "kit"
        if bg_style == "watercolor":
            wc_svg = ext_kit / "watercolor-top.svg"
            if wc_svg.exists():
                wc_png, wc_vec = resolve_image_asset("/_extensions/kit-poster/assets/kit/watercolor-top.svg", input_path.parent, repo_root, tmp_dir, fallback_ppi=96)
                if wc_png:
                    wc_pic = slide.shapes.add_picture(str(wc_png), Cm(0), Cm(0), width=Cm(page_w), height=Cm(page_h * 0.285))
                    attach_svg_blip(slide, wc_pic, wc_vec)
            else:
                wc = ext_kit / "watercolor-top-300dpi.jpg"
                if wc.exists():
                    slide.shapes.add_picture(str(wc), Cm(0), Cm(0), width=Cm(page_w), height=Cm(page_h * 0.285))
        banner_h_cm = (page_w * (248.0 / 2400.0)) if bottom_banner else 0.0
        if watermark:
            wm_p, wm_svg = resolve_image_asset("/_extensions/kit-poster/assets/kit/kit-watermark-bird.svg", input_path.parent, repo_root, tmp_dir, fallback_ppi=140)
            if wm_p:
                wm_w = page_w * 0.54
                with Image.open(wm_p) as im:
                    wm_h = wm_w * (im.size[1] / im.size[0])
                dy = -(banner_h_cm * 0.75 if bottom_banner else 4.0 * s)
                wm_pic = slide.shapes.add_picture(str(wm_p), Cm((page_w - wm_w) / 2), Cm((page_h - wm_h) / 2 + dy), width=Cm(wm_w), height=Cm(wm_h))
                attach_svg_blip(slide, wm_pic, wm_svg)

        # Signature 5.5mm Dual-Color Top Edge Trim (82% primary + 18% accent + 2pt bottom ink line)
        trim_h = 0.55 * s
        trim_l = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(0), Cm(0), Cm(page_w * 0.82), Cm(trim_h))
        trim_l.fill.solid()
        trim_l.fill.fore_color.rgb = hex_rgb(pal["primary"])
        trim_l.line.fill.background()
        disable_shape_shadow(trim_l)
        trim_r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(page_w * 0.82), Cm(0), Cm(page_w * 0.18), Cm(trim_h))
        trim_r.fill.solid()
        trim_r.fill.fore_color.rgb = hex_rgb(pal["accent"])
        trim_r.line.fill.background()
        disable_shape_shadow(trim_r)
        add_hline(slide, page_w * 0.82, 0.0, 0.064 * s, pal["ink"], trim_h)
        add_hline(slide, 0.0, trim_h, page_w, pal["ink"], 0.070 * s)

        margin = 0.046 * min(page_w, page_h)
        text_w = page_w - 2 * margin
        col_sep = 0.032 * text_w
        col_w = (text_w - (n_cols - 1) * col_sep) / n_cols

        # =====================================================================
        # TIER 1: Centered Display Title floating on watercolor/paper + Symmetric Brite Badges
        # =====================================================================
        y_cursor = margin * 0.78
        slot_w = 5.0 * s
        diam_cm = 4.4 * s

        left_logo_raw = str(opts.get("left-logo", "")).strip()
        right_logo_raw = str(opts.get("right-logo", "")).strip()
        if "kit-bird-emblem" in left_logo_raw:
            left_logo_raw = "kit-bird"
        if "ntnu-logo.svg" in right_logo_raw:
            right_logo_raw = "ntnu-red"
        left_logo, left_logo_svg = resolve_image_asset(left_logo_raw, input_path.parent, repo_root, tmp_dir)
        right_logo, right_logo_svg = resolve_image_asset(right_logo_raw, input_path.parent, repo_root, tmp_dir)

        has_logo = bool(left_logo or right_logo)
        title_x = margin + (slot_w + 0.8 * s if has_logo else 0.0)
        title_w = text_w - (2 * (slot_w + 0.8 * s) if has_logo else 0.0)
        title_str = str(meta.get("title", "Poster Title"))
        title_base = (64.0 if font_set == "ms" else 69.0) if is_zh else (64.0 if font_set == "ms" else 70.0)
        title_pt = (title_base if fm.count_lines(title_str, title_w, title_base * s, bold=True) <= 2 else title_base * 0.84) * s
        title_h = measure_h(title_str, title_w, title_pt, 1.08, bold=True)
        tier1_h = max(4.8 * s, title_h + 0.30 * s)

        if left_logo:
            add_circle_badge(slide, left_logo, margin, y_cursor + (tier1_h - diam_cm) / 2, diam_cm, pal, s, svg_path=left_logo_svg)
        if right_logo:
            add_circle_badge(slide, right_logo, page_w - margin - diam_cm, y_cursor + (tier1_h - diam_cm) / 2, diam_cm, pal, s, svg_path=right_logo_svg)

        tb_t = slide.shapes.add_textbox(Cm(title_x), Cm(y_cursor), Cm(title_w), Cm(tier1_h))
        tf_t = tb_t.text_frame
        zero_tb_margins(tf_t)
        tf_t.word_wrap = True
        tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
        pt = tf_t.paragraphs[0]
        pt.alignment = PP_ALIGN.CENTER
        pt.line_spacing = 1.08
        add_rich_runs(pt, title_str, body_font, title_pt, hex_rgb(pal["ink"]), default_bold=True)

        # Clean breathing space below Title (never collides with Tier 2 even for 2–3 line Arial/JhengHei titles)
        y_cursor += tier1_h + 1.85 * s

        # =====================================================================
        # TIER 2: Unified Brite Cards — 2/3 Takeaways | 1/3 Independent Author Card
        # =====================================================================
        right_w = col_w if n_cols >= 3 else text_w * 0.36
        left_w = text_w - right_w - col_sep
        takeaways = opts.get("takeaways") or []
        col12_top = y_cursor
        col3_top = y_cursor

        if takeaways:
            # --- Left 2/3 Takeaways Card (unique inverted dark-primary header + accent badges + 1.05x body text) ---
            t_lbl = str(opts.get("takeaways-label") or ("核心發現 · KEY TAKEAWAYS" if is_zh else "KEY TAKEAWAYS"))
            lh_pt = 0.86 * text_pt
            lh_text_h = measure_h(t_lbl, left_w - 2 * pad_x - 0.8 * s, lh_pt, 1.15, bold=True)
            l_hdr_h = lh_text_h + 2 * hdr_py

            tk_pt = 1.05 * text_pt
            tk_ls = 1.14 if (is_zh and font_set == "ms") else (1.28 if is_zh else 1.12)
            tk_text_w = left_w - 2 * pad_x - 1.60 * s
            tk_heights = [measure_h(str(p), tk_text_w, tk_pt, tk_ls) for p in takeaways]
            left_h = l_hdr_h + pad_y + sum(tk_heights) + max(0, len(takeaways) - 1) * (0.38 if is_zh else 0.26) * s + pad_y

            add_brite_card(slide, margin, y_cursor, left_w, left_h, l_hdr_h, pal, s, shadow=True, hdr_fill_hex=pal["primary"])
            # Small accent dot before white header label
            dot_d = 0.48 * s
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(margin + pad_x), Cm(y_cursor + (l_hdr_h - dot_d) / 2), Cm(dot_d), Cm(dot_d))
            dot.fill.solid()
            dot.fill.fore_color.rgb = hex_rgb(pal["accent"])
            dot.line.color.rgb = hex_rgb(pal["ink"])
            dot.line.width = Pt(1.4 * s)
            disable_shape_shadow(dot)

            tb_lbl = slide.shapes.add_textbox(Cm(margin + pad_x + dot_d + 0.38 * s), Cm(y_cursor + hdr_py * 0.85), Cm(left_w - 2 * pad_x - dot_d - 0.4 * s), Cm(lh_text_h + 0.1 * s))
            zero_tb_margins(tb_lbl.text_frame)
            add_rich_runs(tb_lbl.text_frame.paragraphs[0], t_lbl, body_font, lh_pt, hex_rgb("FFFFFF"), default_bold=True)

            py = y_cursor + l_hdr_h + pad_y
            for idx, (pt_text, ph) in enumerate(zip(takeaways, tk_heights)):
                bd = 1.08 * s
                badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(margin + pad_x), Cm(py + 0.10 * s), Cm(bd), Cm(bd))
                badge.fill.solid()
                badge.fill.fore_color.rgb = hex_rgb(pal["accent"])
                badge.line.color.rgb = hex_rgb(pal["ink"])
                badge.line.width = Pt(1.7 * s)
                disable_shape_shadow(badge)
                zero_tb_margins(badge.text_frame)
                badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                bp = badge.text_frame.paragraphs[0]
                bp.alignment = PP_ALIGN.CENTER
                add_rich_runs(bp, str(idx + 1), body_font, 0.66 * base_pt, hex_rgb(pal["ink"]), default_bold=True)

                tb_p = slide.shapes.add_textbox(Cm(margin + pad_x + 1.52 * s), Cm(py), Cm(tk_text_w), Cm(ph + 0.22 * s))
                tf_p = tb_p.text_frame
                zero_tb_margins(tf_p)
                tf_p.word_wrap = True
                pp = tf_p.paragraphs[0]
                pp.line_spacing = tk_ls
                add_rich_runs(pp, str(pt_text), body_font, tk_pt, hex_rgb(pal["ink"]))
                py += ph + (0.38 if is_zh else 0.26) * s

            # --- Right 1/3 Author Card (unified Brite card, larger author names, 2-tier body + 1-2 borderless QRs) ---
            rx = margin + left_w + col_sep
            authors_raw = meta.get("author", "")
            sep_auth = "、" if is_zh else ", "
            authors_str = sep_auth.join(str(a) for a in authors_raw) if isinstance(authors_raw, list) else str(authors_raw)
            auth_pt = (1.30 if is_zh else 1.10) * text_pt
            auth_h = measure_h(authors_str, right_w - 2 * pad_x, auth_pt, 1.12, bold=True)
            r_hdr_h = auth_h + 2 * hdr_py

            inst_raw = opts.get("institute", [])
            inst_list = inst_raw if isinstance(inst_raw, list) else ([str(inst_raw)] if inst_raw else [])
            inst_pt = 0.68 * text_pt
            inst_ls = 1.26 if is_zh else 1.12
            inst_h = sum(measure_h(str(li), right_w - 2 * pad_x, inst_pt, inst_ls) for li in inst_list)

            aqr_list = opts.get("author-qrs") or []
            if not aqr_list and opts.get("author-qr-url"):
                aqr_list = [{"url": str(opts["author-qr-url"]), "label": str(opts.get("author-qr-label", ""))}]
            n_aqr = len(aqr_list)
            aqr_sz = (1.75 if n_aqr >= 2 else 2.10) * s
            aqr_lbl_pt = 0.46 * text_pt
            aqr_lbl_w = aqr_sz + 0.92 * s
            aqr_lbl_h = max((measure_h(str(qd.get("label", "")).strip(), aqr_lbl_w, aqr_lbl_pt, 1.08, bold=True) for qd in aqr_list if str(qd.get("label", "")).strip()), default=0.0)
            has_email = bool(opts.get("email"))
            has_bottom_row = has_email or n_aqr > 0
            bot_row_h = max(1.0 * s if has_email else 0.0, (aqr_sz + (aqr_lbl_h + 0.14 * s if aqr_lbl_h > 0 else 0.0)) if n_aqr > 0 else 0.0)
            div_block = 0.45 * s if (inst_list and has_bottom_row) else 0.0
            right_h = r_hdr_h + pad_y + inst_h + div_block + bot_row_h + pad_y

            add_brite_card(slide, rx, y_cursor, right_w, right_h, r_hdr_h, pal, s, shadow=True)
            tb_a = slide.shapes.add_textbox(Cm(rx + pad_x), Cm(y_cursor + hdr_py * 0.85), Cm(right_w - 2 * pad_x), Cm(auth_h + 0.1 * s))
            tf_a = tb_a.text_frame
            zero_tb_margins(tf_a)
            tf_a.word_wrap = True
            add_rich_runs(tf_a.paragraphs[0], authors_str, body_font, auth_pt, hex_rgb(pal["ink"]), default_bold=True, sup_color=hex_rgb(pal["primary"]))

            ry = y_cursor + r_hdr_h + pad_y
            if inst_list:
                tb_i = slide.shapes.add_textbox(Cm(rx + pad_x), Cm(ry), Cm(right_w - 2 * pad_x), Cm(inst_h + 0.15 * s))
                tf_i = tb_i.text_frame
                zero_tb_margins(tf_i)
                tf_i.word_wrap = True
                for idx_i, line_i in enumerate(inst_list):
                    pi = tf_i.paragraphs[0] if idx_i == 0 else tf_i.add_paragraph()
                    pi.line_spacing = inst_ls
                    add_rich_runs(pi, str(line_i), body_font, inst_pt, hex_rgb(pal["ink"]), sup_color=hex_rgb(pal["primary"]))
                ry += inst_h
            if has_bottom_row:
                if inst_list:
                    add_hline(slide, rx + pad_x, ry + 0.20 * s, right_w - 2 * pad_x, pal["line"], 0.03 * s)
                    ry += 0.42 * s
                q_gap = 0.72 * s
                q_total_w = (n_aqr * aqr_sz + max(0, n_aqr - 1) * q_gap) if n_aqr > 0 else 0.0
                if has_email:
                    em_w = right_w - 2 * pad_x - (q_total_w + 0.55 * s if n_aqr > 0 else 0.0)
                    tb_e = slide.shapes.add_textbox(Cm(rx + pad_x), Cm(ry), Cm(em_w), Cm(bot_row_h))
                    zero_tb_margins(tb_e.text_frame)
                    tb_e.text_frame.word_wrap = True
                    tb_e.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                    add_rich_runs(tb_e.text_frame.paragraphs[0], str(opts["email"]), mono_font, 0.62 * base_pt, hex_rgb(pal["primary"]), default_bold=True)
                if n_aqr > 0:
                    qx0 = rx + right_w - pad_x - q_total_w
                    for qi, qd in enumerate(aqr_list):
                        qx = qx0 + qi * (aqr_sz + q_gap)
                        aqr_png = make_qr_png(str(qd.get("url", "")), tmp_dir / f"author_qr_{qi}.png")
                        add_picture_fit(slide, aqr_png, qx, ry, aqr_sz, aqr_sz, align_x="center")
                        qlbl = str(qd.get("label", "")).strip()
                        if qlbl:
                            tb_ql = slide.shapes.add_textbox(Cm(qx - (aqr_lbl_w - aqr_sz) / 2), Cm(ry + aqr_sz + 0.08 * s), Cm(aqr_lbl_w), Cm(aqr_lbl_h + 0.08 * s))
                            zero_tb_margins(tb_ql.text_frame)
                            tb_ql.text_frame.word_wrap = True
                            pql = tb_ql.text_frame.paragraphs[0]
                            pql.alignment = PP_ALIGN.CENTER
                            pql.line_spacing = 1.08
                            add_rich_runs(pql, qlbl, body_font, aqr_lbl_pt, hex_rgb(pal["muted"]), default_bold=True)

            col12_top = y_cursor + left_h + 0.85 * s
            col3_top = y_cursor + right_h + 0.85 * s

        # =====================================================================
        # BOTTOM FOOTLINE (Unified 2.2pt #141414 Rule + Dual-Color Bar in BOTH KIT & Blank Modes!)
        # =====================================================================
        qr_url = str(opts.get("qr-url", "")).strip()
        foot_qr = 3.4 * s if qr_url else 0.0
        qbox = (foot_qr + 0.44 * s) if qr_url else 0.0
        foot_h = (qbox + 0.45 * s) if qr_url else 2.6 * s

        if bottom_banner:
            kid_p, kid_svg = resolve_image_asset("/_extensions/kit-poster/assets/kit/kit-children-banner-compact.svg", input_path.parent, repo_root, tmp_dir, fallback_ppi=120)
            if kid_p:
                kid_pic = slide.shapes.add_picture(str(kid_p), Cm(0), Cm(page_h - banner_h_cm), width=Cm(page_w), height=Cm(banner_h_cm))
                attach_svg_blip(slide, kid_pic, kid_svg)
            foot_y = page_h - 5.1 * s - foot_h
            conf_max_w = 23.2 * s
            col_bottom = page_h - 11.0 * s
        else:
            foot_y = page_h - 1.4 * s - foot_h
            conf_max_w = 46.0 * s
            col_bottom = foot_y - 1.0 * s

        # Continuous 2.5pt #141414 top horizontal rule in BOTH modes
        add_hline(slide, margin, foot_y, text_w, pal["ink"], 0.088 * s)
        f_inner_y = foot_y + 0.45 * s
        f_inner_h = max(qbox, 2.2 * s)

        if opts.get("conference"):
            bar_h = 2.2 * s
            add_dual_vbar(slide, margin, f_inner_y + (f_inner_h - bar_h) / 2, bar_h, pal, s)
            conf_str = str(opts["conference"])
            conf_w = conf_max_w - 0.90 * s
            conf_pt = text_pt
            while conf_pt > 0.64 * text_pt and measure_h(conf_str, conf_w, conf_pt, 1.14, bold=True) > f_inner_h:
                conf_pt *= 0.93
            tb_c = slide.shapes.add_textbox(Cm(margin + 0.90 * s), Cm(f_inner_y), Cm(conf_w), Cm(f_inner_h))
            zero_tb_margins(tb_c.text_frame)
            tb_c.text_frame.word_wrap = True
            tb_c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            pc = tb_c.text_frame.paragraphs[0]
            pc.line_spacing = 1.14
            add_rich_runs(pc, conf_str, body_font, conf_pt, hex_rgb(pal["ink"]), default_bold=True)
        if qr_url:
            fqr_png = make_qr_png(qr_url, tmp_dir / "footer_qr.png")
            fqx = page_w - margin - qbox
            fqy = f_inner_y
            add_card(slide, fqx, fqy, qbox, qbox, "FFFFFF", pal["ink"], 2.0 * s, shadow_cm=0.125 * s)
            add_picture_fit(slide, fqr_png, fqx + 0.22 * s, fqy + 0.22 * s, foot_qr, foot_qr, align_x="center")
            if opts.get("qr-label"):
                lw = 14.5 * s
                qrl_str = str(opts["qr-label"])
                qrl_pt = text_pt
                while qrl_pt > 0.66 * text_pt and measure_h(qrl_str, lw, qrl_pt, 1.14) > qbox:
                    qrl_pt *= 0.93
                tb_fql = slide.shapes.add_textbox(Cm(fqx - lw - 0.50 * s), Cm(fqy), Cm(lw), Cm(qbox))
                zero_tb_margins(tb_fql.text_frame)
                tb_fql.text_frame.word_wrap = True
                tb_fql.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                pfql = tb_fql.text_frame.paragraphs[0]
                pfql.alignment = PP_ALIGN.RIGHT
                pfql.line_spacing = 1.14
                add_rich_runs(pfql, qrl_str, body_font, qrl_pt, hex_rgb(pal["ink"]))

        # =====================================================================
        # BODY: 3-Column Flow with Independent Col 3 Start & Unified Brite Cards
        # =====================================================================
        blocks = parse_blocks(body)
        col_idx, cur_y, sec_num = 0, col12_top, 0

        def col_x(idx: int) -> float:
            return margin + idx * (col_w + col_sep)

        def col_start_y(idx: int) -> float:
            if n_cols == 3:
                return col3_top if idx == 2 else col12_top
            return max(col12_top, col3_top)

        cur_y = col_start_y(0)

        def begin_card(x_pos: float, y_pos: float, title_txt: str, body_h: float, note_txt: str = "") -> tuple[float, float, float]:
            """Draw unified Brite card shell (header + border/shadow) and return (body_y, card_h, note_h)."""
            inner_w = col_w - 2 * pad_x
            t_pt = 0.86 * text_pt
            th = measure_h(title_txt, inner_w, t_pt, 1.12, bold=True) if title_txt else 0.0
            hdr_h = (th + 2 * hdr_py) if title_txt else 0.0
            note_h = (measure_h(note_txt, inner_w, 0.72 * text_pt, 1.16) + 0.22 * s) if note_txt else 0.0
            card_h = hdr_h + pad_y + body_h + note_h + pad_y
            add_brite_card(slide, x_pos, y_pos, col_w, card_h, hdr_h, pal, s, shadow=True)
            if title_txt:
                tb_t = slide.shapes.add_textbox(Cm(x_pos + pad_x), Cm(y_pos + hdr_py * 0.85), Cm(inner_w), Cm(th + 0.1 * s))
                zero_tb_margins(tb_t.text_frame)
                tb_t.text_frame.word_wrap = True
                add_rich_runs(tb_t.text_frame.paragraphs[0], title_txt, body_font, t_pt, hex_rgb(pal["ink"]), default_bold=True)
            return y_pos + hdr_h + pad_y, card_h, note_h

        def draw_card_note(x_pos: float, y_note: float, note_txt: str, note_h: float):
            if not note_txt:
                return
            tb_n = slide.shapes.add_textbox(Cm(x_pos + pad_x), Cm(y_note), Cm(col_w - 2 * pad_x), Cm(note_h))
            zero_tb_margins(tb_n.text_frame)
            tb_n.text_frame.word_wrap = True
            pn = tb_n.text_frame.paragraphs[0]
            pn.line_spacing = 1.24
            add_rich_runs(pn, note_txt, body_font, 0.72 * text_pt, hex_rgb(pal["muted"]))

        for blk in blocks:
            btype = blk["type"]
            if btype == "colbreak":
                if cur_y > col_bottom + 0.5 * s:
                    print(f"[PPTX WARN] Column {col_idx + 1} overflowed bottom margin by {cur_y - col_bottom:.1f} cm")
                else:
                    print(f"[PPTX OK] Column {col_idx + 1} clearance above footer: {col_bottom - cur_y:.1f} cm")
                col_idx = min(col_idx + 1, n_cols - 1)
                cur_y = col_start_y(col_idx)
                continue

            x = col_x(col_idx)
            c_top = col_start_y(col_idx)

            if btype == "h1":
                sec_num += 1
                num_w = 1.95 * s
                h1_pt = 1.12 * text_pt
                h1_ls = 1.16 if is_zh else 1.08
                title_avail_w = col_w - num_w - 0.95 * s
                title_text_h = measure_h(blk["text"], title_avail_w, h1_pt, h1_ls, bold=True)
                h_h = max((2.15 if is_zh else 1.90) * s, title_text_h + 0.58 * s)
                if cur_y > c_top + 0.2:
                    cur_y += (0.75 if is_zh else 0.52) * s
                # Brite Split-Badge section bar: [1 accent cell] | [left-aligned primary title cell] (auto-grows for 1–3+ lines!)
                add_card(slide, x, cur_y, col_w, h_h, pal["primary"], pal["ink"], 2.4 * s, shadow_cm=0.19 * s)
                inset = 0.045 * s
                ncell = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x + inset), Cm(cur_y + inset), Cm(num_w - inset), Cm(h_h - 2 * inset))
                ncell.fill.solid()
                ncell.fill.fore_color.rgb = hex_rgb(pal["accent"])
                ncell.line.fill.background()
                disable_shape_shadow(ncell)
                add_hline(slide, x + num_w, cur_y, 0.085 * s, pal["ink"], h_h)

                tb_n = slide.shapes.add_textbox(Cm(x), Cm(cur_y), Cm(num_w), Cm(h_h))
                zero_tb_margins(tb_n.text_frame)
                tb_n.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                pn = tb_n.text_frame.paragraphs[0]
                pn.alignment = PP_ALIGN.CENTER
                add_rich_runs(pn, str(sec_num), body_font, 1.08 * base_pt, hex_rgb(pal["ink"]), default_bold=True)

                tb = slide.shapes.add_textbox(Cm(x + num_w + 0.55 * s), Cm(cur_y + 0.20 * s), Cm(title_avail_w), Cm(h_h - 0.40 * s))
                zero_tb_margins(tb.text_frame)
                tb.text_frame.word_wrap = True
                tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                ph = tb.text_frame.paragraphs[0]
                ph.alignment = PP_ALIGN.LEFT
                ph.line_spacing = h1_ls
                add_rich_runs(ph, blk["text"], body_font, h1_pt, hex_rgb("FFFFFF"), default_bold=True)
                cur_y += h_h + (0.72 if is_zh else 0.52) * s

            elif btype in ("h2", "h3"):
                h_pt = (1.04 if btype == "h2" else 1.0) * text_pt
                h_ls = 1.18 if is_zh else 1.10
                h_est = measure_h(blk["text"], col_w, h_pt, h_ls, bold=True)
                tb = slide.shapes.add_textbox(Cm(x), Cm(cur_y), Cm(col_w), Cm(h_est + 0.16 * s))
                zero_tb_margins(tb.text_frame)
                tb.text_frame.word_wrap = True
                ph2 = tb.text_frame.paragraphs[0]
                ph2.line_spacing = h_ls
                add_rich_runs(ph2, blk["text"], body_font, h_pt, hex_rgb(pal["ink"]), default_bold=True)
                cur_y += h_est + 0.26 * s

            elif btype == "para":
                h_est = measure_h(blk["text"], col_w, text_pt, body_ls)
                tb = slide.shapes.add_textbox(Cm(x), Cm(cur_y), Cm(col_w), Cm(h_est + 0.16 * s))
                zero_tb_margins(tb.text_frame)
                tb.text_frame.word_wrap = True
                pp = tb.text_frame.paragraphs[0]
                pp.line_spacing = body_ls
                add_rich_runs(pp, blk["text"], body_font, text_pt, hex_rgb(pal["ink"]))
                cur_y += h_est + (0.58 if is_zh else 0.36) * s

            elif btype == "list":
                item_hs = [measure_h("• " + it, col_w - 0.5 * s, text_pt, body_ls) for it in blk["items"]]
                item_gap = (0.42 if is_zh else 0.24) * s
                total_h = sum(item_hs) + max(0, len(item_hs) - 1) * item_gap
                tb = slide.shapes.add_textbox(Cm(x + 0.35 * s), Cm(cur_y), Cm(col_w - 0.35 * s), Cm(total_h + 0.22 * s))
                zero_tb_margins(tb.text_frame)
                tb.text_frame.word_wrap = True
                for idx_l, it in enumerate(blk["items"]):
                    pl = tb.text_frame.paragraphs[0] if idx_l == 0 else tb.text_frame.add_paragraph()
                    pl.line_spacing = body_ls
                    pl.space_after = Pt((11.5 if is_zh else 6.5) * s)
                    prefix = f"{idx_l + 1}. " if blk.get("ordered") else "• "
                    add_rich_runs(pl, prefix, body_font, text_pt, hex_rgb(pal["primary"]), default_bold=True)
                    add_rich_runs(pl, it, body_font, text_pt, hex_rgb(pal["ink"]))
                cur_y += total_h + (0.45 if is_zh else 0.32) * s

            elif btype == "box":
                inner_w = col_w - 2 * pad_x
                b_pt = text_pt
                lines_in = [l.strip() for l in blk["body"].splitlines() if l.strip()]
                b_gap = (0.36 if is_zh else 0.22) * s
                body_h = sum(measure_h(re.sub(r"^[-*]\s+", "• ", l), inner_w - 0.1 * s, b_pt, box_ls) for l in lines_in) + max(0, len(lines_in) - 1) * b_gap
                iy, card_h, note_h = begin_card(x, cur_y, blk["title"], body_h, blk["note"])
                tb_b = slide.shapes.add_textbox(Cm(x + pad_x), Cm(iy), Cm(inner_w), Cm(body_h + 0.18 * s))
                zero_tb_margins(tb_b.text_frame)
                tb_b.text_frame.word_wrap = True
                for idx_b, l in enumerate(lines_in):
                    pb = tb_b.text_frame.paragraphs[0] if idx_b == 0 else tb_b.text_frame.add_paragraph()
                    pb.line_spacing = box_ls
                    pb.space_after = Pt((9.5 if is_zh else 5.5) * s)
                    if re.match(r"^[-*]\s+", l):
                        add_rich_runs(pb, "• ", body_font, b_pt, hex_rgb(pal["primary"]), default_bold=True)
                        add_rich_runs(pb, re.sub(r"^[-*]\s+", "", l), body_font, b_pt, hex_rgb(pal["ink"]))
                    else:
                        add_rich_runs(pb, l, body_font, b_pt, hex_rgb(pal["ink"]))
                draw_card_note(x, iy + body_h + 0.12 * s, blk["note"], note_h)
                cur_y += card_h + (0.80 if is_zh else 0.56) * s

            elif btype == "pipeline":
                inner_w = col_w - 2 * pad_x
                steps = blk["steps"]
                ns = max(1, len(steps))
                sw = inner_w / ns
                head_pt = (0.64 if n_cols >= 3 else 0.70) * text_pt
                desc_pt = 0.66 * text_pt
                step_hs = [
                    measure_h(f"{snum}. {shead} →", sw - 0.55 * s, head_pt, 1.14, bold=True)
                    + measure_h(sdesc, sw - 0.55 * s, desc_pt, 1.16)
                    + 0.20 * s
                    for snum, shead, sdesc in steps
                ]
                body_h = max(step_hs) if step_hs else 2.5 * s
                iy, card_h, note_h = begin_card(x, cur_y, blk["title"], body_h, blk.get("note", ""))
                for si, (snum, shead, sdesc) in enumerate(steps):
                    sx = x + pad_x + si * sw
                    if si > 0:
                        add_hline(slide, sx, iy, 0.03 * s, pal["line"], body_h - 0.1 * s)
                    pl_in = 0.35 * s if si > 0 else 0.0
                    pr_in = 0.32 * s if si < ns - 1 else 0.0
                    tb_s = slide.shapes.add_textbox(Cm(sx + pl_in), Cm(iy), Cm(sw - pl_in - pr_in), Cm(body_h))
                    zero_tb_margins(tb_s.text_frame)
                    tb_s.text_frame.word_wrap = True
                    arrow = " →" if si < ns - 1 else ""
                    add_rich_runs(tb_s.text_frame.paragraphs[0], f"{snum}. {shead}{arrow}", body_font, head_pt, hex_rgb(pal["primary"]), default_bold=True)
                    pd = tb_s.text_frame.add_paragraph()
                    pd.line_spacing = 1.16
                    pd.space_before = Pt(3.0 * s)
                    add_rich_runs(pd, sdesc, body_font, desc_pt, hex_rgb(pal["muted"]))
                draw_card_note(x, iy + body_h + 0.12 * s, blk.get("note", ""), note_h)
                cur_y += card_h + (0.80 if is_zh else 0.56) * s

            elif btype == "eq_box":
                inner_w = col_w - 2 * pad_x
                eq_pt = (0.72 if n_cols >= 3 else 0.80) * base_pt
                eq_png = render_math_block_png(blk["body"], inner_w, eq_pt, repo_root, tmp_dir, ACTIVE_FONT_SET)
                if eq_png:
                    with Image.open(eq_png) as im:
                        eq_h = inner_w * (im.size[1] / im.size[0])
                else:
                    eq_h = 3.2 * s
                iy, card_h, note_h = begin_card(x, cur_y, blk["title"], eq_h, blk["note"])
                if eq_png:
                    slide.shapes.add_picture(str(eq_png), Cm(x + pad_x), Cm(iy), width=Cm(inner_w), height=Cm(eq_h))
                draw_card_note(x, iy + eq_h + 0.16 * s, blk["note"], note_h)
                cur_y += card_h + (0.80 if is_zh else 0.56) * s

            elif btype == "figure":
                inner_w = col_w - 2 * pad_x
                img_p, img_svg = resolve_image_asset(blk["path"], input_path.parent, repo_root, tmp_dir)
                if img_p:
                    fig_cap = (15.8 if n_cols == 2 else 17.8) * s
                    with Image.open(img_p) as im:
                        fig_h = min(fig_cap, inner_w * (im.size[1] / im.size[0]))
                else:
                    fig_h = (12.0 if n_cols == 2 else 14.0) * s
                iy, card_h, note_h = begin_card(x, cur_y, blk["title"], fig_h, blk["note"])
                if img_p:
                    add_picture_fit(slide, img_p, x + pad_x, iy, inner_w, fig_h, align_x="center", svg_path=img_svg)
                draw_card_note(x, iy + fig_h + 0.18 * s, blk["note"], note_h)
                cur_y += card_h + (0.80 if is_zh else 0.56) * s

            elif btype == "table":
                inner_w = col_w - 2 * pad_x
                cell_pt = 0.76 * text_pt
                rows = blk["rows"]
                n_r, n_c = len(rows), max(len(r) for r in rows)

                col_max_w = [
                    max(fm.text_width_cm(strip_inline_markup(r[ci] if ci < len(r) else ""), cell_pt, bold=(ri == 0)) for ri, r in enumerate(rows)) * 1.07
                    + (0.55 if ci == 0 else 0.88) * s
                    for ci in range(n_c)
                ]
                tot_mw = sum(col_max_w)
                col_ws = [inner_w * (w / tot_mw) for w in col_max_w]
                row_hs = [
                    max((1.02 if is_zh else 0.90) * s, max(measure_h(r[ci] if ci < len(r) else "", col_ws[ci] - 0.28 * s, cell_pt, 1.08, bold=(ri == 0)) for ci in range(n_c)) + 0.16 * s)
                    for ri, r in enumerate(rows)
                ]
                tbl_h = sum(row_hs)
                tbl_note_gap = (0.36 * s) if blk["note"] else 0.0
                iy, card_h, note_h = begin_card(x, cur_y, blk["title"], tbl_h + tbl_note_gap, blk["note"])

                tbl_shape = slide.shapes.add_table(n_r, n_c, Cm(x + pad_x), Cm(iy), Cm(inner_w), Cm(tbl_h))
                tbl = tbl_shape.table
                for ci, cw in enumerate(col_ws):
                    tbl.columns[ci].width = Cm(cw)
                for ri, rh in enumerate(row_hs):
                    tbl.rows[ri].height = Cm(rh)
                tblPr = tbl._tbl.tblPr
                for attr in ("bandRow", "firstRow", "lastRow", "bandCol", "firstCol", "lastCol"):
                    tblPr.set(attr, "0")
                for ri, row in enumerate(rows):
                    for ci in range(n_c):
                        cell = tbl.cell(ri, ci)
                        cell.margin_left = Cm(0.14 * s)
                        cell.margin_right = Cm(0.14 * s)
                        cell.margin_top = Cm(0.06 * s)
                        cell.margin_bottom = Cm(0.06 * s)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = hex_rgb(pal["card_bg"])
                        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                        set_cell_border(cell, "lnL", None)
                        set_cell_border(cell, "lnR", None)
                        set_cell_border(cell, "lnT", 1.8 * s if ri == 0 else (1.0 * s if ri == 1 else None), pal["ink"])
                        set_cell_border(cell, "lnB", 1.8 * s if ri == n_r - 1 else None, pal["ink"])
                        pc = cell.text_frame.paragraphs[0]
                        pc.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT
                        add_rich_runs(pc, row[ci] if ci < len(row) else "", body_font, cell_pt, hex_rgb(pal["ink"]), default_bold=(ri == 0))
                draw_card_note(x, iy + tbl_h + tbl_note_gap, blk["note"], note_h)
                cur_y += card_h + (0.80 if is_zh else 0.56) * s

            elif btype == "references":
                add_hline(slide, x, cur_y + 0.20 * s, col_w, pal["line"], 0.05 * s)
                cur_y += 0.45 * s
                rtitle = blk["title"] or ("參考文獻" if is_zh else "References")
                rtitle_h = measure_h(rtitle, col_w, 0.90 * text_pt, 1.10, bold=True)
                tb_rt = slide.shapes.add_textbox(Cm(x), Cm(cur_y), Cm(col_w), Cm(rtitle_h + 0.12 * s))
                zero_tb_margins(tb_rt.text_frame)
                add_rich_runs(tb_rt.text_frame.paragraphs[0], rtitle, body_font, 0.90 * text_pt, hex_rgb("3A3A36"), default_bold=True)
                cur_y += rtitle_h + 0.20 * s
                ref_pt = 0.60 * text_pt
                ref_ls = 1.24 if is_zh else 1.14
                entries = blk["entries"]
                if n_cols == 2 and len(entries) >= 4:
                    # 2-column compact reference grid matching examples/en_2col.typ & zh_2col.typ
                    mid = (len(entries) + 1) // 2
                    rgap = 0.70 * s
                    rw = (col_w - rgap) / 2
                    avail_h = max(4.0 * s, col_bottom - cur_y)
                    sub_hs = []
                    for ci_r, chunk in enumerate((entries[:mid], entries[mid:])):
                        rx_r = x + ci_r * (rw + rgap)
                        tb_r = slide.shapes.add_textbox(Cm(rx_r), Cm(cur_y), Cm(rw), Cm(avail_h))
                        zero_tb_margins(tb_r.text_frame)
                        tb_r.text_frame.word_wrap = True
                        for ri, entry in enumerate(chunk):
                            pr = tb_r.text_frame.paragraphs[0] if ri == 0 else tb_r.text_frame.add_paragraph()
                            pr.line_spacing = ref_ls
                            pr.space_after = Pt(3.5 * s)
                            set_hanging_indent(pr, 0.85 * s)
                            add_rich_runs(pr, entry, body_font, ref_pt, hex_rgb("3A3A36"))
                        sub_hs.append(sum(measure_h(e, rw - 0.85 * s, ref_pt, ref_ls) + 0.12 * s for e in chunk))
                    cur_y += max(sub_hs) if sub_hs else 0.0
                else:
                    avail_h = max(4.0 * s, col_bottom - cur_y)
                    tb_r = slide.shapes.add_textbox(Cm(x), Cm(cur_y), Cm(col_w), Cm(avail_h))
                    zero_tb_margins(tb_r.text_frame)
                    tb_r.text_frame.word_wrap = True
                    for ri, entry in enumerate(entries):
                        pr = tb_r.text_frame.paragraphs[0] if ri == 0 else tb_r.text_frame.add_paragraph()
                        pr.line_spacing = ref_ls
                        pr.space_after = Pt(3.8 * s)
                        set_hanging_indent(pr, 0.90 * s)
                        add_rich_runs(pr, entry, body_font, ref_pt, hex_rgb("3A3A36"))
                    cur_y += sum(measure_h(e, col_w - 0.90 * s, ref_pt, ref_ls) + 0.14 * s for e in entries)

        if cur_y > col_bottom + 0.5 * s:
            print(f"[PPTX WARN] Column {col_idx + 1} overflowed bottom margin by {cur_y - col_bottom:.1f} cm")
        else:
            print(f"[PPTX OK] Final column {col_idx + 1} clearance above footer: {col_bottom - cur_y:.1f} cm")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(output_path))
        print(f"[PPTX] Saved editable {paper_key.upper()} ({orientation}, kit_bg={kit_bg}, font_set={font_set}: {ACTIVE_FONT_SET['latin']}/{ACTIVE_FONT_SET['cjk']}/{ACTIVE_FONT_SET['math']}) -> {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Convert .qmd/.md poster into editable A0 PPTX matching sciposter.typ.")
    parser.add_argument("input", type=Path, help="Input .qmd or .md file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output .pptx path")
    parser.add_argument("--preset", "--theme", dest="preset", default=None, choices=list(PRESETS.keys()))
    parser.add_argument(
        "--font-set",
        choices=list(FONT_SETS.keys()),
        default=None,
        help="Font stack: 'ms' (default: Arial + Microsoft JhengHei + Cambria Math + Consolas) or 'noto' (Roboto + Noto Sans CJK TC + Noto Sans Math)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--bg-theme", choices=["clean", "kit"], default=None, help="Override background theme (clean or kit)")
    mode.add_argument("--kit-bg", action="store_true", help="Alias for --bg-theme kit")
    mode.add_argument("--blank", action="store_true", help="Alias for --bg-theme clean")
    args = parser.parse_args()
    if args.bg_theme == "kit" or args.kit_bg:
        kit_override = True
    elif args.bg_theme == "clean" or args.blank:
        kit_override = False
    else:
        kit_override = None
    build_pptx(args.input.resolve(), (args.output or args.input.with_suffix(".pptx")).resolve(), args.preset, kit_override, args.font_set)


if __name__ == "__main__":
    main()
