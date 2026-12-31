#!/usr/bin/env bash
# Cross-platform (macOS / Linux) one-command poster renderer for .typ and .qmd
# Usage:
#   ./tools/render.sh template.qmd --pptx
#   ./tools/render.sh examples/zh_3col.typ --preview
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
INPUT="${1:?Usage: ./tools/render.sh <file.typ|file.qmd> [--pptx] [--preview]}"
shift

DO_PPTX=0
DO_PREVIEW=0
EXTRA_ARGS=()
for arg in "$@"; do
  case "$arg" in
    --pptx) DO_PPTX=1 ;;
    --preview) DO_PREVIEW=1 ;;
    *) EXTRA_ARGS+=("$arg") ;;
  esac
done

FONT_ARGS=()
if [ -d "$REPO_ROOT/fonts" ]; then
  FONT_ARGS=(--font-path "$REPO_ROOT/fonts")
else
  echo "[Tip] Static fonts not found in fonts/ (using OS fallback). Run ./tools/fetch_fonts.sh once for print-exact Roboto + Noto Sans CJK TC."
fi

BASE="${INPUT%.*}"
EXT="${INPUT##*.}"

if [ "$EXT" = "typ" ]; then
  command -v typst >/dev/null 2>&1 || { echo "Typst not found. Install: brew install typst (or https://typst.app/open-source/)" >&2; exit 1; }
  typst compile --root "$REPO_ROOT" "${FONT_ARGS[@]}" "$INPUT" "$BASE.pdf"
  if [ "$DO_PREVIEW" -eq 1 ]; then
    typst compile --root "$REPO_ROOT" "${FONT_ARGS[@]}" --format png --ppi 90 --pages 1 "$INPUT" "$BASE-preview.png"
  fi
elif [ "$EXT" = "qmd" ] || [ "$EXT" = "md" ]; then
  command -v quarto >/dev/null 2>&1 || { echo "Quarto not found. Install: https://quarto.org/docs/get-started/" >&2; exit 1; }
  quarto render "$INPUT"
  if [ "$DO_PPTX" -eq 1 ]; then
    command -v uv >/dev/null 2>&1 || { echo "uv not found (needed for PPTX). Install: curl -LsSf https://astral.sh/uv/install.sh | sh" >&2; exit 1; }
    uv run "$SCRIPT_DIR/md_to_pptx.py" "$INPUT" "${EXTRA_ARGS[@]}"
  fi
else
  echo "Unsupported extension: .$EXT" >&2
  exit 1
fi
