"""Sheet (JPEG) and step movie (MP4) of the paw test, from the folder written by paw_phase_test.py. Python with Pillow; ffmpeg.

    python -I paw_phase_sheet.py <out dir> [--labels pt] [--fps 8]
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--labels", choices=["en", "pt"], default="en"); ap.add_argument("--fps", type=int, default=8)
a = ap.parse_args()
PT = {"touch": "toque", "settle": "assentar", "stance": "apoio", "heel_up": "calcanhar sobe", "tip_off": "sai pela ponta",
      "mid_swing": "meio do balanço", "landing": "pouso", "L_front": "frente E", "R_front": "frente D", "L_hind": "trás E", "R_hind": "trás D",
      "side": "lado", "front": "frente", "ok": "ok", "FAIL": "FALHA"}
tr = (lambda s: PT.get(s, s)) if a.labels == "pt" else (lambda s: s)
S = json.load(open(os.path.join(a.out, "shots.json"))); R = json.load(open(os.path.join(a.out, "paw_test.json")))
font = lambda n: ImageFont.truetype("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf", n)


def shot(sh, bones=True):
    im = Image.open(os.path.join(a.out, "img", "s%04d.png" % sh["frame"])).convert("RGBA")
    bg = Image.new("RGBA", im.size, (128, 136, 146, 255)); bg.alpha_composite(im); im = bg.convert("RGB")
    if bones:
        d = ImageDraw.Draw(im); px = [tuple(p) for p in sh["px"]]
        d.line(px, fill=(255, 200, 0), width=3)
        for p in px: d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=(230, 60, 30))
    return im


paws = list(dict.fromkeys(s["paw"] for s in S["shots"])); by = {(s["pose"], s["paw"], s["angle"]): s for s in S["shots"]}
w, h = Image.open(os.path.join(a.out, "img", "s0001.png")).size
for kind in ("front", "hind"):                # one sheet for the front paws and one for the hind paws: large cells
    rows = [(p, g) for p in paws if p.endswith(kind) for g in ("side", "front")]
    if not rows: continue
    L, T = 130, 46; sheet = Image.new("RGB", (L + w * len(S["phases"]), T + (h + 4) * len(rows)), (24, 26, 28)); d = ImageDraw.Draw(sheet)
    for c, ph in enumerate(S["phases"]):
        d.text((L + c * w + 12, 8), "%d. %s" % (c + 1, tr(ph)), font=font(26), fill="white")
        for r, (p, g) in enumerate(rows):
            im = shot(by[(c * S["step"], p, g)]); bad = "%s %s" % (p, ph) in R["fails"]
            sheet.paste(im, (L + c * w, T + r * (h + 4)))
            d.text((L + c * w + 10, T + r * (h + 4) + 8), tr("FAIL" if bad else "ok"), font=font(24), fill=(255, 70, 50) if bad else (110, 230, 120))
            if bad: d.rectangle([L + c * w + 1, T + r * (h + 4) + 1, L + (c + 1) * w - 2, T + r * (h + 4) + h - 2], outline=(255, 70, 50), width=4)
    for r, (p, g) in enumerate(rows):
        d.text((10, T + r * (h + 4) + h // 2 - 26), tr(p) + "\n" + tr(g), font=font(24), fill="white")
    sheet.save(os.path.join(a.out, "paw_test_%s.jpg" % kind), quality=88)

tmp = tempfile.mkdtemp(prefix="paw_sheet_")
lp = [p for p in paws if p.startswith("L")]; n = len(S["phases"]) * S["step"]; T = 44
for i in range(n):
    im = Image.new("RGB", (2 * w, T + h * len(lp)), (24, 26, 28)); d = ImageDraw.Draw(im); ph = S["phases"][i // S["step"]]
    d.text((12, 8), tr(ph), font=font(26), fill="white")
    for r, p in enumerate(lp):
        for c, g in enumerate(("side", "front")): im.paste(shot(by[(i, p, g)], bones=c == 0), (c * w, T + r * h))
    im.save(os.path.join(tmp, "m%03d.png" % i))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "3", "-framerate", str(a.fps), "-i", os.path.join(tmp, "m%03d.png"), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-pix_fmt", "yuv420p", "-crf", "18", os.path.join(a.out, "paw_test.mp4")], check=True)
shutil.rmtree(tmp)
print("sheets and movie in", a.out)
