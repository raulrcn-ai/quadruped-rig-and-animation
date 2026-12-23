"""Movie (MP4, side + 3/4) and paw sheets (JPEG, the reference on the first row), from clip_review.py's folder.

    python -I clip_review_sheet.py <clip.json> <out dir> [--labels pt]
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser(); ap.add_argument("clip"); ap.add_argument("out"); ap.add_argument("--labels", choices=["en", "pt"], default="en"); a = ap.parse_args()
PT = {"touch": "toque", "settle": "assentar", "stance": "apoio", "heel_up": "calcanhar sobe", "tip_off": "sai pela ponta", "mid_swing": "balanço", "landing": "pouso", "L_front": "frente E",
      "R_front": "frente D", "L_hind": "trás E", "R_hind": "trás D", "side": "lado", "front": "frente", "reference": "referência", "key": "quadro"}
tr = (lambda s: PT.get(s, s)) if a.labels == "pt" else (lambda s: s)
K = json.load(open(a.clip, encoding="utf-8")); S = json.load(open(os.path.join(a.out, "shots.json"))); base = os.path.dirname(os.path.abspath(a.clip)); ref = K["reference"]
path = lambda p: p if os.path.isabs(p) else os.path.join(base, p); font = lambda n: ImageFont.truetype("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf", n)


def img(sh, bones=False):
    im = Image.open(os.path.join(a.out, "img", "s%04d.png" % sh["frame"])).convert("RGBA"); bg = Image.new("RGBA", im.size, (128, 136, 146, 255)); bg.alpha_composite(im); im = bg.convert("RGB")
    if bones:
        d = ImageDraw.Draw(im); px = [tuple(p) for p in sh["px"]]; d.line(px, fill=(255, 200, 0), width=3)
        for p in px: d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=(230, 60, 30))
    return im


tmp = tempfile.mkdtemp(prefix="clip_sheet_"); vid = {}
if ref.get("video"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path(ref["video"]), "-vf", "select='between(n,%d,%d)'" % (ref["first"] - 1, ref["first"] + ref["cycle"]), "-vsync", "0", os.path.join(tmp, "v%03d.png")], check=True)
    vid = {ref["first"] + i: os.path.join(tmp, "v%03d.png" % (i + 1)) for i in range(ref["cycle"])}
mv = sorted([s for s in S["shots"] if s["kind"] == "movie"], key=lambda s: s["clip_frame"]); n = K["cycle"]; w, h = 720, 480
for f in range(1, n + 1):
    im = Image.new("RGB", (2 * w, h + 40), (24, 26, 28)); d = ImageDraw.Draw(im)
    for s in mv:
        if s["clip_frame"] == f: im.paste(img(s), (0 if s["view"] == "side" else w, 40))
    d.text((12, 6), "%s %d / %d" % (tr("key"), f, n), font=font(24), fill="white"); im.save(os.path.join(tmp, "m%03d.png" % f))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(max(3, int(6 * K["fps"] / n))), "-framerate", str(K["fps"]), "-start_number", "1", "-i", os.path.join(tmp, "m%03d.png"), "-pix_fmt", "yuv420p", "-crf", "16", os.path.join(a.out, "clip.mp4")], check=True)
M = json.load(open(path(ref["marks"]))) if vid else {}
near = ref.get("near", "L"); chain = {"front": ["elbow", "carpus", "frontball", "fronttoe"], "hind": ["knee", "hock", "hindball", "hindtoe"]}
for kind in ("front", "hind"):
    rows = [(near + "_" + kind, "reference")] * bool(vid) + [(p + "_" + kind, v) for p in (near, "R" if near == "L" else "L") for v in ("side", "front")]
    first = {}
    for s in S["shots"]:
        if s["kind"] == "paw": first.setdefault((s["paw"], s["view"]), []).append(s)
    cols = len(first[(near + "_" + kind, "side")]); cw, chh, L, T = 480, 320, 130, 40; sheet = Image.new("RGB", (L + cw * cols, T + (chh + 26) * len(rows)), (24, 26, 28)); d = ImageDraw.Draw(sheet)
    e = K["events"][kind]; order = lambda s: ((s["video"] or 0) - e["touch"] + 1) % ref["cycle"] if s["video"] else s["clip_frame"]
    for r, (p, v) in enumerate(rows):
        y = T + r * (chh + 26); d.text((8, y + chh // 2 - 26), tr(p) + "\n" + tr(v), font=font(23), fill="white")
        for c, s in enumerate(sorted(first[(p, "side" if v == "reference" else v)], key=order)):
            if v == "reference":
                im = Image.open(vid[s["video"]]).convert("RGB"); js = [M[str(s["video"])][p + "." + j] for j in chain[kind]]; pxm = ref.get("mm_per_px", 1.4)
                ww = K.get("ref_crop_px", 0.75 * S["H"] * 1000 / pxm); cx, cy = [(js[1][i] + js[3][i]) / 2 for i in (0, 1)]; hh = ww * chh / cw; z = cw / ww
                im = im.crop((int(cx - ww / 2), int(cy - hh / 2), int(cx + ww / 2), int(cy + hh / 2))).resize((cw, chh), Image.LANCZOS); q = ImageDraw.Draw(im); px = [((j[0] - cx + ww / 2) * z, (j[1] - cy + hh / 2) * z) for j in js]
                q.line(px, fill=(255, 200, 0), width=3)
                for b, j in zip(px, js): q.ellipse([b[0] - 5, b[1] - 5, b[0] + 5, b[1] + 5], fill=(230, 60, 30) if j[2] == "high" else (240, 240, 240))
            else: im = img(s, bones=v == "side").resize((cw, chh), Image.LANCZOS)
            sheet.paste(im, (L + c * cw, y)); d.text((L + c * cw + 8, y + chh), "%s  (%s %d)" % (tr(s["phase"] or ""), tr("key"), s["clip_frame"]), font=font(19), fill=(220, 220, 220))
    sheet.save(os.path.join(a.out, "paws_%s.jpg" % kind), quality=88)
shutil.rmtree(tmp); print("clip.mp4, paws_front.jpg, paws_hind.jpg in", a.out)
