"""Draws the ruler (and bones) on the pictures of scripts/blender/ortho_ruler.py.  python ortho_grid.py <out dir> <spec.json> [step m]"""
import json, os, sys
from PIL import Image, ImageDraw
out, spec = sys.argv[1:3]; step = float(sys.argv[3]) if len(sys.argv) > 3 else .05
AX = {"left": (1, 2, 1), "right": (1, 2, -1), "front": (0, 2, 1), "back": (0, 2, -1), "top": (0, 1, 1)}
for s in json.load(open(spec, encoding="utf-8")):
    f = os.path.join(out, s["name"] + ".png"); im = Image.open(f).convert("RGB"); d = ImageDraw.Draw(im); a0, b0, a1, b1 = s["box"]; k = im.width / (a1 - a0); i, j, g = AX[s["view"]]
    px = lambda a: (a - a0) * k if g > 0 else (a1 - a) * k
    py = lambda b: im.height - (b - b0) * k
    for n in range(int(a0 / step) - 1, int(a1 / step) + 2):
        a = n * step; d.line([(px(a), 0), (px(a), im.height)], fill=(90, 90, 90)); d.text((px(a) + 2, 2), "%.2f" % a, fill=(255, 255, 0))
    for n in range(int(b0 / step) - 1, int(b1 / step) + 2):
        b = n * step; d.line([(0, py(b)), (im.width, py(b))], fill=(90, 90, 90)); d.text((2, py(b) + 2), "%.2f" % b, fill=(255, 255, 0))
    if s.get("bones"):
        for n, (h, t) in json.load(open(s["bones"], encoding="utf-8")).items():
            if "keep_x" in s and not (s["keep_x"][0] <= h[0] <= s["keep_x"][1]): continue
            p, q = (px(h[i]), py(h[j])), (px(t[i]), py(t[j])); d.line([p, q], fill=(0, 255, 255), width=3); d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=(255, 0, 0)); d.text((p[0] + 7, p[1] - 5), n, fill=(255, 255, 255))
    im.save(f)
