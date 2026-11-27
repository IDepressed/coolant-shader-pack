"""Render several scenarios and tile them into one contact sheet.
Usage: python3 sheet.py out.png noon,sunset,night [COOL|COOLEST]"""
import os
import sys
from PIL import Image, ImageDraw
import preview

out = sys.argv[1]
# The single renders go next to the sheet (not into the repo's previews/ folder)
PREVIEW_DIR = os.path.dirname(os.path.abspath(out))
os.makedirs(PREVIEW_DIR, exist_ok=True)
names = sys.argv[2].split(",")
profile = sys.argv[3] if len(sys.argv) > 3 else "COOL"
tiles = []
for n in names:
    img, hdr = preview.render(os.path.join(PREVIEW_DIR, f"{n}.png"), n, profile)
    im = Image.fromarray(img).resize((480, 300))
    ImageDraw.Draw(im).text((8, 6), n, fill=(255, 255, 255))
    tiles.append(im)
cols = 2
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (480 * cols, 300 * rows))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * 480, (i // cols) * 300))
sheet.save(out)
print("saved", out)
