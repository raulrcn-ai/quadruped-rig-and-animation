"""Reads a reference video of a step cycle once: is it usable, which stride to mark, when each paw touches. No 3D program needed.

    python -I video_check.py <video.mp4> <out dir> [--print print.png] [--legs legs.json] [--crops 49,53,57] [--scale 3]

Side view, fixed camera, capture suit with one color per leg and the toes in the color of the leg (method/generated-reference.md,
section 3). legs.json: {"L_front": [r, g, b], ...} as they look on the print, 0-255; without it red, blue, yellow, green.
Writes video_check.json, sheet.jpg (numbered frames), legs.jpg (the lower half of the chosen stride, every frame) and, with --crops,
paws_<frame>.jpg: each leg enlarged with a ruler in pixels of the original, to mark the joints. Frames count from 1.
A few seconds for 6 s of video. What it cannot see: a near and a far leg that swap places. Look at legs.jpg.
"""
import argparse
import json
import os

import cv2
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("--print", dest="plate"); ap.add_argument("--legs"); ap.add_argument("--crops"); ap.add_argument("--scale", type=int, default=3)
A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
LEGS = json.load(open(A.legs)) if A.legs else {"L_front": [242, 82, 82], "L_hind": [71, 122, 255], "R_front": [224, 184, 0], "R_hind": [51, 173, 64]}
cap = cv2.VideoCapture(A.video); fps = cap.get(cv2.CAP_PROP_FPS); F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
N = len(F); hh, ww = F[0].shape[:2]; R = {"video": os.path.basename(A.video), "fps": round(fps, 3), "frames": N, "size": [ww, hh], "problems": []}
bad = R["problems"].append
hue = {k: int(cv2.cvtColor(np.uint8([[v[::-1]]]), cv2.COLOR_BGR2HSV)[0, 0, 0]) for k, v in LEGS.items()}


def suit(f, s=90): q = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); return (q[..., 1] > s) & (q[..., 2] > 40)


def leg(f, k):
    q = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); d = np.abs(q[..., 0].astype(int) - hue[k]); d = np.minimum(d, 180 - d)
    near = np.min([np.minimum(np.abs(q[..., 0].astype(int) - h), 180 - np.abs(q[..., 0].astype(int) - h)) for h in hue.values()], axis=0)
    return cv2.morphologyEx(((d <= 11) & (d == near) & (q[..., 1] > 110) & (q[..., 2] > 40)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


# ------------------------------------------------ first frame, camera, cuts
any_suit = np.any([suit(f) for f in F[::3]], axis=0); ys, xs = np.nonzero(cv2.morphologyEx(any_suit.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
box = [int(max(0, xs.min() - 0.06 * ww)), int(max(0, ys.min() - 0.03 * hh)), int(min(ww, xs.max() + 0.06 * ww)), int(min(hh, ys.max() + 0.03 * hh))]; R["animal_box"] = box
if A.plate:
    p = cv2.resize(cv2.imread(A.plate), (ww, hh), interpolation=cv2.INTER_AREA); a, b = suit(p), suit(F[0]); R["first_frame_iou"] = round(float((a & b).sum() / max(1, (a | b).sum())), 3)
    if R["first_frame_iou"] < 0.8: bad("frame 1 is not the print (IoU %.2f, 0.8 or more expected)" % R["first_frame_iou"])
G = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in F]; top = max(24, min(box[1], int(0.30 * hh)))
win = cv2.createHanningWindow((ww, top), cv2.CV_32F); sh = np.array([(0, 0)] + [cv2.phaseCorrelate(G[i - 1][:top], G[i][:top], win)[0] for i in range(1, N)]); jump = np.hypot(*sh.T)
wall = np.array([0.0] + [float(np.abs(G[i][:top] - G[i - 1][:top]).mean()) for i in range(1, N)]); textured = float(G[0][:top].std()) > 4
R["camera_slide_px"] = round(float(np.hypot(*np.cumsum(sh, axis=0).T).max()), 2) if textured else None
scroll = np.median(sh[1:], axis=0); steady = float(np.hypot(*scroll)) if textured else 0.0; odd = np.hypot(*(sh - scroll).T)      # a wall that scrolls evenly is not a cut
cuts = [int(i + 1) for i in range(1, N) if (textured and steady < 1 and jump[i] > 3) or (steady >= 1 and odd[i] > max(8, 1.5 * steady)) or (steady < 1 and wall[i] > max(6.0, 8 * np.median(wall[1:])))]; R["cuts"] = cuts
if cuts: bad("cut or change of view at frames %s" % cuts[:12])
if steady >= 1: bad("the wall scrolls %.1f px per frame: the angles are still good, the ground speed is not" % steady)
elif textured and R["camera_slide_px"] > 3: bad("the camera moves %.1f px" % R["camera_slide_px"])
if not textured: R["note"] = "plain wall: the camera slide was not measured"

# ------------------------------------------------ double step
x0, y0, x1, y1 = box; D = np.array([0.0] + [float(np.abs(G[i][y0:y1, x0:x1] - G[i - 1][y0:y1, x0:x1]).mean()) for i in range(1, N)])
start = next((i for i in range(1, N) if D[i] > 0.4 * np.median(D[1:])), 1); R["still_start_until"] = int(start); d = D[max(start, 6):] - D[max(start, 6):].mean()
ac = {k: round(float((d[k:] * d[:-k]).sum() / (d * d).sum()), 2) for k in range(2, 8)}; R["change_autocorrelation"] = ac
pk = [k for k in range(3, 7) if ac[k] >= 0.3 and ac[k] > ac[k - 1] and ac[k] > ac[k + 1]]
R["double_step"] = {"every": pk[0], "strength": ac[pk[0]], "sure": ac[pk[0]] >= 0.5} if pk else None
R["near_repeated_frames"] = [int(i + 1) for i in range(max(start, 6), N) if D[i] < 0.35 * np.median(D[1:])]

# ------------------------------------------------ contacts, by the lowest pixels of the color of each leg
low = int(y0 + 0.45 * (y1 - y0)); ev, contact = {}, {}
for k in LEGS:
    xy = np.full((N, 3), np.nan)
    for i, f in enumerate(F):
        yy, xx = np.nonzero(leg(f[low:], k))
        if len(yy) > 30: b_ = np.percentile(yy, 99.5); s = yy >= b_ - 6; xy[i] = xx[s].mean(), b_ + low, len(yy)
    m = np.array([np.nanmedian(xy[max(0, i - 1):i + 2, 1]) if np.isfinite(xy[max(0, i - 1):i + 2, 1]).any() else np.nan for i in range(N)])
    if np.isfinite(m).sum() < 0.5 * N: bad("%s: its color is seen in %d of %d frames" % (k, np.isfinite(m).sum(), N)); continue
    v = m[np.isfinite(m)]; floor = float(np.median(v[v >= np.percentile(v, 60)])); c = np.where(np.isfinite(m), m >= floor - max(2.5, 0.0045 * hh), False)
    for i in range(1, N - 1):                          # a single odd frame is noise
        if c[i] != c[i - 1] and c[i] != c[i + 1]: c[i] = c[i - 1]
    contact[k] = c; ev[k] = {"floor_y": round(floor, 1), "touch": [i + 1 for i in range(max(start, 2), N) if c[i] and not c[i - 1]], "lift": [i + 1 for i in range(max(start, 2), N) if not c[i] and c[i - 1]],
                             "x": [None if not np.isfinite(q) else round(float(q), 1) for q in xy[:, 0]]}
sole = float(np.median([np.percentile(np.nonzero(suit(f[low:y1]))[0], 99.5) + low for f in F[::4]])); high = [k for k, e in ev.items() if e["floor_y"] < sole - 0.03 * hh]
if high: bad("the toes of %s are not in the color of the leg: their touches are of the leg above, read them on legs.jpg" % ", ".join(high))
step = [b - a for e in ev.values() for a, b in zip(e["touch"], e["touch"][1:]) if b - a >= 6]
P0 = float(np.median(step)) if step else None

# ------------------------------------------------ period and best stride: in color, so that half a cycle does not pass for a whole one
S = [cv2.GaussianBlur(cv2.cvtColor(f[low:y1, x0:x1], cv2.COLOR_BGR2LAB), (5, 5), 0)[::2, ::2].astype(np.float32) for f in F]
lag = {k: float(np.mean([np.abs(S[i + k] - S[i]).mean() for i in range(start, N - k, 2)])) for k in range(8, min(int(0.6 * N), 80))}
if P0: near = {k: v for k, v in lag.items() if 0.75 * P0 <= k <= 1.25 * P0} or lag
else: near = lag; bad("no paw touches twice: the period comes from the image only, check that it is a whole cycle")
P = min(near, key=near.get); R["period"] = {"frames": P, "seconds": round(P / fps, 3), "from_touches": P0}
half = [k for k in lag if abs(k - P / 2) <= 2]; R["period"]["difference"] = round(lag[P], 2); R["period"]["difference_at_half"] = round(min(lag[k] for k in half), 2) if half else None
seam = {(p, i): float(np.abs(S[i + p] - S[i]).mean()) for p in (P - 1, P, P + 1) for i in range(max(start + 4, 6), N - p) if not any(i < c_ <= i + p + 1 for c_ in cuts)}
if seam:
    (bp, bi), sv = min(seam.items(), key=lambda q: q[1]); R["stride"] = {"first": bi + 1, "frames": bp, "last": bi + bp, "seam": round(sv, 2)}
else: bad("no whole stride between the cuts"); bi, bp = start, P

# ------------------------------------------------ footfalls
for k, e in ev.items():
    s = [b - a for a in e["touch"] for b in [next((q for q in e["lift"] if q > a), None)] if b]; e["duty"] = round(float(np.median(s)) / P, 2) if s else None
ref = next((k for k in ("L_hind", *ev) if k in ev and ev[k]["touch"]), None)
if ref:
    phase = lambda k: [((t - max([q for q in ev[ref]["touch"] if q <= t], default=ev[ref]["touch"][0])) / P) % 1.0 for t in ev[k]["touch"]]
    for k in ev:
        z = np.exp(2j * np.pi * np.array(phase(k))) if ev[k]["touch"] else []
        ev[k]["phase"] = round(float(np.angle(np.mean(z)) / (2 * np.pi)) % 1.0, 2) if len(z) else None
    ph = {k: e.get("phase") for k, e in ev.items()}
    if all(ph.get(k) is not None for k in ("L_hind", "L_front", "R_hind", "R_front")):
        near_ = lambda a, b: min(abs(a - b) % 1, 1 - abs(a - b) % 1); fr = near_(ph["L_front"], ph["L_hind"]); lag_f = (ph["L_front"] - ph["L_hind"]) % 1
        R["gait"] = "hind legs together: gallop or bound" if near_(ph["R_hind"], ph["L_hind"]) < 0.3 else "same-side pairs (pace)" if fr < 0.12 else "diagonal pairs (trot)" if abs(fr - 0.5) < 0.12 else "lateral sequence walk" if lag_f < 0.5 else "diagonal sequence walk"
sp = [np.polyfit(np.arange(len(q)), q, 1)[0] for k in ev if k[0] == "L" for a in ev[k]["touch"] for b in [next((q for q in ev[k]["lift"] if q > a), None)] if b and b - a > 5 for q in [[v for v in ev[k]["x"][a + 1:b - 3] if v is not None]] if len(q) > 3]
R["paw_backward_px_per_frame"] = round(float(np.median(np.abs(sp))), 2) if sp else None
R["legs"] = {k: {a: b for a, b in e.items() if a != "x"} for k, e in ev.items()}; json.dump({**R, "paw_x": {k: e["x"] for k, e in ev.items()}}, open(os.path.join(A.out, "video_check.json"), "w"), indent=1)


# ------------------------------------------------ pictures
def tag(im, t, s=0.6): cv2.putText(im, t, (6, int(26 * s / 0.6)), 0, s, (0, 0, 0), 4); cv2.putText(im, t, (6, int(26 * s / 0.6)), 0, s, (255, 255, 255), 1); return im


def grid(ims, cols, name):
    ims = ims + [np.zeros_like(ims[0])] * (-len(ims) % cols); cv2.imwrite(os.path.join(A.out, name), np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]), [1, 88])


small = lambda f, w: cv2.resize(f, (w, int(f.shape[0] * w / f.shape[1])), interpolation=cv2.INTER_AREA)
grid([tag(small(F[i], 400), str(i + 1)) for i in range(0, N, max(1, round(N / 30)))], 5, "sheet.jpg")
grid([tag(small(F[i][low:y1, x0:x1], 480), "%d %s" % (i + 1, " ".join(k for k in ev if contact[k][i])), 0.45) for i in range(bi, min(N, bi + bp + 1))], 4, "legs.jpg")
for t in [int(q) for q in A.crops.split(",")] if A.crops else []:
    f = F[t - 1]; rows = []
    for k in LEGS:
        yy, xx = np.nonzero(leg(f[low:], k))
        if len(yy) < 30: continue
        b_ = np.percentile(yy, 99) + low; c_ = xx[yy + low > b_ - 0.06 * hh].mean(); h_ = int(0.20 * hh); u = int(min(max(0, c_ - h_), ww - 2 * h_)); w_ = int(min(max(0, b_ - 1.6 * h_), hh - 2 * h_))
        im = cv2.resize(f[w_:w_ + 2 * h_, u:u + 2 * h_], None, fx=A.scale, fy=A.scale, interpolation=cv2.INTER_CUBIC)
        for q in range(-(-u // 10) * 10, u + 2 * h_, 10): cv2.line(im, ((q - u) * A.scale, 0), ((q - u) * A.scale, 10 if q % 50 else im.shape[0]), (255, 255, 255), 1); (q % 50 == 0) and cv2.putText(im, str(q), ((q - u) * A.scale + 3, im.shape[0] - 6), 0, 0.45, (255, 255, 255), 1)
        for q in range(-(-w_ // 10) * 10, w_ + 2 * h_, 10): cv2.line(im, (0, (q - w_) * A.scale), (10 if q % 50 else im.shape[1], (q - w_) * A.scale), (255, 255, 255), 1); (q % 50 == 0) and cv2.putText(im, str(q), (12, (q - w_) * A.scale - 4), 0, 0.45, (255, 255, 255), 1)
        rows.append(tag(im, "%s f%d" % (k, t)))
    if rows: grid(rows, 2, "paws_%03d.jpg" % t)

print("%s: %d frames, %.0f fps, %dx%d%s" % (R["video"], N, fps, ww, hh, ", frame 1 against the print %.2f" % R["first_frame_iou"] if A.plate else ""))
print("problems:", "; ".join(R["problems"]) or "none"); print("double step:", R["double_step"] or "none", "| period %d frames (touches %s, half cycle differs %s against %s)" % (P, P0, R["period"]["difference_at_half"], R["period"]["difference"]))
print("stride to mark:", R.get("stride")); print("gait:", R.get("gait"), "|", "; ".join("%s phase %s duty %s" % (k, e.get("phase"), e.get("duty")) for k, e in ev.items()))
print("look at sheet.jpg and legs.jpg (far leg in place of the near one?)")
