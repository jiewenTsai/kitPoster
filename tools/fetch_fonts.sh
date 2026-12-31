#!/usr/bin/env bash
# Download open-source static fonts into fonts/ for print-exact typography (macOS / Linux)
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FONTS_DIR="$(cd "$SCRIPT_DIR/.." && pwd)/fonts"
mkdir -p "$FONTS_DIR"

fetch() {
  local name="$1" url="$2"
  if [ -f "$FONTS_DIR/$name" ]; then
    echo "[Skip] $name already exists"
  else
    echo "[Fetch] $name ..."
    curl -fsSL "$url" -o "$FONTS_DIR/$name"
  fi
}

fetch "Roboto-Regular.ttf"        "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Regular.ttf"
fetch "Roboto-Medium.ttf"         "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Medium.ttf"
fetch "Roboto-Bold.ttf"           "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Bold.ttf"
fetch "Roboto-Italic.ttf"         "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-Italic.ttf"
fetch "Roboto-BoldItalic.ttf"     "https://github.com/googlefonts/roboto-2/raw/main/src/hinted/Roboto-BoldItalic.ttf"
fetch "NotoSansMono-Regular.ttf"  "https://github.com/notofonts/latin-greek-cyrillic/raw/main/hinted/ttf/NotoSansMono/NotoSansMono-Regular.ttf"
fetch "NotoSansMono-Bold.ttf"     "https://github.com/notofonts/latin-greek-cyrillic/raw/main/hinted/ttf/NotoSansMono/NotoSansMono-Bold.ttf"
fetch "NotoSansMath-Regular.ttf"  "https://github.com/notofonts/math/raw/main/fonts/NotoSansMath/full/ttf/NotoSansMath-Regular.ttf"
fetch "NotoSansCJKtc-Regular.otf" "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf"
fetch "NotoSansCJKtc-Medium.otf"  "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Medium.otf"
fetch "NotoSansCJKtc-Bold.otf"    "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Bold.otf"
echo "[Done] All static fonts saved in $FONTS_DIR"
