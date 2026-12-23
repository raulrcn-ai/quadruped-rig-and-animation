"""Preview of a step cycle straight from its keys, before or after recording: movie (side + 3/4) and paw sheet.

    hython clip_review.py <clip.json> <keys.json> <out dir> [--curve]       then
    python -I clip_review_sheet.py <clip.json> <out dir> [--labels pt]

--curve plays the interpolated curve; without it each key holds until the next (blocking). One OpenGL render for everything.
The images come from the evaluated rig and skin (rig_eval.py); clip_record.py proves that the scene gives the same pose.
"""
import argparse
import json
import os
import sys
import time

import hou
import numpy as np

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("clip"); ap.add_argument("keys"); ap.add_argument("out"); ap.add_argument("--curve", action="store_true"); a = ap.parse_args()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import review_shots as RS    # noqa: E402
import blocking_lib as BL    # noqa: E402
K = json.load(open(a.clip, encoding="utf-8")); Q = json.load(open(a.keys)); base = os.path.dirname(os.path.abspath(a.clip))
R.load(os.path.join(base, K["paw_test"])); H, CYC = R.H, K["cycle"]; FR = [f for f in Q["frames"] if f < 1 + CYC]; info = Q.get("info", {})
KEYS = {n: dict((f, v) for f, v in ks) for n, ks in Q["keys"].items()}


def pose(f):
    d = {}; hold = max(x for x in FR if x <= f)
    for n, ks in KEYS.items():
        v = BL.channel_at(Q["keys"][n], Q.get("slopes", {}).get(n), f, CYC) if a.curve and f not in ks else ks[hold]
        d.setdefault(n[:-1], np.zeros(3))["xyz".index(n[-1])] = v
    return d


SK = {f: R.skin(R.evaluate(pose(f)))[0] for f in range(1, CYC + 1)}      # the frame holds the animated skin: a raised tail is longer than at rest
lo, hi = np.min([p.min(0) for p in SK.values()], 0), np.max([p.max(0) for p in SK.values()], 0); mid = [0.0, float((lo[1] + hi[1]) / 2), float((lo[2] + hi[2]) / 2)]; wide = 1.3 * float(hi[2] - lo[2])
poses, shots = [], []
for i, f in enumerate(range(1, CYC + 1)):
    d = pose(f); W = R.evaluate(d); poses.append(SK[f]); key = max(x for x in FR if x <= f)
    for v, az, el in (("side", 90, 3), ("three_quarter", 40, 15)): shots.append(dict(kind="movie", view=v, pose=i, time=f - 1 if a.curve else key - 1, clip_frame=f, target=mid, width=wide * (1.0 if v == "side" else 1.22), az=az, el=el))
    if f not in (Q.get("review_frames") or FR): continue
    for n, s in R.PAWS.items():
        J = [[float(x) for x in R.pos(W, j)] for j in s["joints"]]
        for ang, az in (("side", 90), ("front", 20)):
            shots.append(dict(kind="paw", view=ang, pose=i, time=f - 1, clip_frame=f, paw=n, phase=info.get(str(f), {}).get("paws", {}).get(n, {}).get("phase"), video=info.get(str(f), {}).get("paws", {}).get(n, {}).get("video"),
                              joints=J, near_cut=0.36 * H, target=[(J[1][k] + J[3][k]) / 2 for k in range(3)], width=R.C.get("view_width", 0.5 * H) * 1.5, az=az * s["sg"], el=6))
RS.render(R, a.out, poses, shots, res=(720, 480), speed=K["speed"], cycle=CYC)
json.dump({"shots": shots, "curve": a.curve, "H": H}, open(os.path.join(a.out, "shots.json"), "w"))
print("%d images, %.0f s" % (len(shots), time.time() - T0)); sys.stdout.flush(); hou.exit(0, suppress_save_prompt=True)
