"""Builds "Carteira de Investimentos.app" on the Desktop: one click starts the server (if needed) and opens the app.

Run again after moving the project folder:  uv run --with pillow tools/make_mac_app.py
"""

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
NAME = "Carteira de Investimentos"
APP = Path.home() / "Desktop" / f"{NAME}.app"
URL = "http://localhost:8000"

LAUNCHER = f"""#!/bin/bash
# Starts the Carteira server in the background (if it is not running) and opens the app window.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
ROOT="{ROOT}"
URL="{URL}"
LOG="$ROOT/data/server.log"

healthy() {{ curl -sf --max-time 2 "$URL/api/health" >/dev/null; }}

if ! healthy; then
  if [ ! -d "$ROOT" ]; then
    osascript -e 'display alert "{NAME}" message "Project folder not found: {ROOT}. Run tools/make_mac_app.py again."'
    exit 1
  fi
  cd "$ROOT"
  # A new session, so the server outlives this launcher.
  nohup ./run.py >"$LOG" 2>&1 </dev/null &
  disown
  for _ in $(seq 180); do
    healthy && break
    sleep 1
  done
  if ! healthy; then
    osascript -e "display alert \\"{NAME}\\" message \\"The server did not start. See $LOG\\""
    exit 1
  fi
fi

if [ -d "/Applications/Google Chrome.app" ]; then
  # App window: no tabs or address bar.
  open -na "Google Chrome" --args --app="$URL" --new-window
else
  open "$URL"
fi
"""

PLIST = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>{NAME}</string>
  <key>CFBundleDisplayName</key><string>{NAME}</string>
  <key>CFBundleIdentifier</key><string>local.carteira.launcher</string>
  <key>CFBundleExecutable</key><string>carteira</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSUIElement</key><true/>
</dict>
</plist>
"""


def draw_icon(size: int) -> Image.Image:
    """macOS style rounded square with a rising chart: bars, trend line and arrow."""
    scale = 4
    s = size * scale
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    margin = s * 0.1
    # Vertical gradient, green to teal.
    gradient = Image.new("RGBA", (s, s))
    top, bottom = (52, 199, 89), (10, 132, 120)
    for y in range(s):
        t = y / s
        color = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom, strict=True))
        ImageDraw.Draw(gradient).line([(0, y), (s, y)], fill=(*color, 255))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([margin, margin, s - margin, s - margin], radius=s * 0.18, fill=255)
    image.paste(gradient, (0, 0), mask)

    unit = (s - 2 * margin) / 100
    x0, base = margin + 18 * unit, margin + 80 * unit
    bars = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    for i, height in enumerate((16, 26, 38)):  # translucent bars under the line
        left = x0 + i * 22 * unit
        ImageDraw.Draw(bars).rounded_rectangle(
            [left, base - height * unit, left + 13 * unit, base], radius=3 * unit, fill=(255, 255, 255, 85)
        )
    image = Image.alpha_composite(image, bars)
    draw = ImageDraw.Draw(image)
    points = [(16, 52), (38, 36), (54, 42), (74, 22)]
    line = [(margin + x * unit, margin + y * unit) for x, y in points]
    width = round(7 * unit)
    draw.line(line, fill="white", width=width, joint="curve")
    for x, y in line[:-1]:
        draw.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill="white")
    tip = (margin + 84 * unit, margin + 13 * unit)
    draw.polygon(
        [tip, (margin + 64 * unit, margin + 15 * unit), (margin + 82 * unit, margin + 33 * unit)], fill="white"
    )
    return image.resize((size, size), Image.LANCZOS)


def main() -> None:
    if APP.exists():
        shutil.rmtree(APP)
    (APP / "Contents" / "MacOS").mkdir(parents=True)
    (APP / "Contents" / "Resources").mkdir()
    (APP / "Contents" / "Info.plist").write_text(PLIST)
    launcher = APP / "Contents" / "MacOS" / "portfolio"
    launcher.write_text(LAUNCHER)
    launcher.chmod(0o755)
    with tempfile.TemporaryDirectory() as folder:
        iconset = Path(folder) / "icon.iconset"
        iconset.mkdir()
        for base in (16, 32, 128, 256, 512):
            draw_icon(base).save(iconset / f"icon_{base}x{base}.png")
            draw_icon(base * 2).save(iconset / f"icon_{base}x{base}@2x.png")
        subprocess.run(
            ["iconutil", "-c", "icns", iconset, "-o", APP / "Contents" / "Resources" / "icon.icns"], check=True
        )
    subprocess.run(["touch", APP], check=True)  # makes Finder pick up the new icon
    print(f"Created {APP}")


if __name__ == "__main__":
    main()
