"""Render scenarios for several profiles side by side.
Usage: python3 compare_sheet.py out.png scenario1,scenario2 COOL,WARM[,WARM_ALL]"""
import sys
from PIL import Image, ImageDraw
import preview

out, scenarios, profiles = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(",")
tw, th = 480, 300
sheet = Image.new("RGB", (tw * len(profiles), th * len(scenarios)))
for r, sc in enumerate(scenarios):
    for c, prof in enumerate(profiles):
        img, _ = preview.render("/tmp/_cmp.png", sc, prof)
        im = Image.fromarray(img).resize((tw, th))
        ImageDraw.Draw(im).text((8, 6), f"{sc} / {prof}", fill=(255, 255, 255))
        sheet.paste(im, (c * tw, r * th))
sheet.save(out)
print("saved", out)
