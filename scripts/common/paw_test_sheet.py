"""Joins the close-ups of paw_test.py in one sheet.  python paw_test_sheet.py <dir> <out.jpg>"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1:3]; R = json.load(open(os.path.join(d, "result.json"))); legs = list(dict.fromkeys(r["leg"] for r in R)); ph = list(dict.fromkeys(r["phase"] for r in R)); f = ImageFont.load_default(20)
w, h = Image.open(os.path.join(d, "%s_%s.png" % (legs[0], ph[0]))).size; S = Image.new("RGB", (w * len(ph), (h + 30) * len(legs)), (25, 25, 25)); D = ImageDraw.Draw(S)
for r in R:
    x, y = ph.index(r["phase"]) * w, legs.index(r["leg"]) * (h + 30); S.paste(Image.open(os.path.join(d, "%s_%s.png" % (r["leg"], r["phase"]))).convert("RGB"), (x, y + 30))
    D.text((x + 6, y + 4), "%s %s  %s" % (r["leg"], r["phase"], "ok" if r["ok"] else "FAIL"), font=f, fill=(120, 255, 120) if r["ok"] else (255, 90, 90))
S.save(out, quality=90); print(S.size)
