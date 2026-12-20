"""Make the WebP images the page uses, from the original JPG/PNG files.

Run from the repository root after adding or changing a picture:
    python3 tools/optimize_images.py
Each image gets three files in img/: NAME-400.webp, NAME-800.webp
(for srcset) and NAME-full.webp (at most 1600 px wide, opened on click).
"""
from pathlib import Path
from PIL import Image

# name -> best source file we have (the large originals where they exist)
SOURCES = {
    "1home": "1home.jpg",
    "2booking": "2booking.jpg",
    "3doctor": "3doctor.jpg",
    "prototype": "img/prototype.jpg",
    "iot-poster": "img/iot-poster.jpg",
    "wss-poster": "img/wss-poster.jpg",
}

def save(im, width, out):
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(out, "WEBP", quality=78, method=6)
    return out.stat().st_size

for name, src in SOURCES.items():
    im = Image.open(src).convert("RGB")
    for label, width in (("400", 400), ("800", 800), ("full", 1600)):
        out = Path("img") / f"{name}-{label}.webp"
        print(f"{out}: {save(im, width, out) // 1024} KB")
