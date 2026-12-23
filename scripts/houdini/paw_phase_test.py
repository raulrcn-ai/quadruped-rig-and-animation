"""Paw test on the rig, before any animation (Houdini 22, APEX rig). Rule: `references/method/paw-test.md`.

Poses every paw in the 7 phases of a step, measures joints, rig, contact and skin, and renders the close-ups.

    hython paw_phase_test.py <config.json> <out dir> [--hip other.hip] [--contract other.json] [--no-render]
    python -I paw_phase_sheet.py <out dir>          the sheet (JPEG) and the step (MP4) for the user

Exit 1 when any paw fails. The scene is opened in memory and never saved. The config (`paw_test.json`, one per
character) is described in `references/method/paw-test.md`. Controls missing from the rig are reported, never skipped.
"""
import argparse
import json
import os
import sys
import time

import hou
import numpy as np

T0 = time.time()
ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("out")
ap.add_argument("--hip"); ap.add_argument("--contract"); ap.add_argument("--no-render", action="store_true")
a = ap.parse_args()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import review_shots as RS    # noqa: E402
R.load(a.config, a.hip, a.contract)
globals().update({k: v for k, v in vars(R).items() if not k.startswith("__")})
os.makedirs(a.out, exist_ok=True)


def request(name, ph, extra=None, override=None):
    s = PAWS[name]; c = s["controls"]; sg = s["sg"]
    p = dict((PP.HOOFED if s["hoofed"] else PP.DIGITIGRADE)[s["kind"]][ph]); p.update(PP.PLANTIGRADE.get(s["kind"], {}).get(ph, {}) if s["kind"] in C.get("plantigrade", []) else {}); p.update(C.get("poses", {}).get(s["kind"], {}).get(ph, {})); p.update(override or {})
    d = {}

    def put(key, v):
        if key in c: d[c[key]] = np.array(v, float)
        elif any(abs(x) > 0 for x in v): d["MISSING " + key] = np.array(v, float)
    e = extra or {}
    put("paw_t", (0, p.get("lift", 0) * H + e.get("ty", 0), p.get("z", 0) * H))
    put("paw_r", (p.get("paw", 0), sg * e.get("paw_y", 0), sg * e.get("paw_z", 0)))
    put("heel", (p.get("heel", 0), 0, 0)); put("ball", (p.get("ball", 0), 0, 0)); put("tip", (p.get("tip", 0), 0, 0))
    sink = p.get("sink", 0) if "hoof" in c else 0
    if "hoof" in c: put("hoof", (0, 0, sink))
    toes = e.get("toes", p.get("toes", 0) - sink + p.get("curl", 0) * s["swing_curl"])
    put("toes", (toes, sg * e.get("toes_y", 0), sg * e.get("toes_z", 0)))
    if "root" in c and p.get("z", 0) < 0: put("root", (0, 0, max(-0.09 * H, 0.27 * p["z"] * H)))   # the scapula follows the paw
    return d, p


def solve(name, ph, override=None):
    """One paw in one phase: toe curl to its target, sideways toe drift taken out, paw height set by the skin."""
    s = PAWS[name]; e = {}; js = s["joints"]
    _, p = request(name, ph, None, override); target = p["curl"] * s["swing_curl"] if p.get("curl") else None
    side_rows = lambda W: np.array([l["value"] for l in rows(W, [js[1], js[2]]) if "deviation" in l["item"] or "twist" in l["item"]] or [0.0])
    run = lambda x: evaluate({**ZERO, **BODY, **{k: v for k, v in clip(request(name, ph, x, override)[0])[0].items() if "MISSING" not in k}})
    if target and "toes" in s["controls"]:    # curl to its target with the least sideways bend of wrist and toes
        lk = LOCK.get(s["controls"]["toes"], [[-99] * 3, [99] * 3]); keys = ("toes", "toes_y", "toes_z", "paw_y", "paw_z")
        hi = np.array([lk[1][0], lk[1][1], lk[1][2], 15, 15], float); lo = np.array([lk[0][0], -lk[1][1], -lk[1][2], -15, -15], float)

        def err(x):
            W = run(dict(zip(keys, map(float, x)))); return np.r_[3.0 * (curl(W, js) - target), side_rows(W), 0.05 * x[1:]]
        x = np.clip(np.array([target, 0, 0, 0, 0], float), lo, hi); r = err(x); lam = 0.1
        for it in range(14):                  # damped least squares, only steps that lower the error
            J = np.stack([(err(x + 1.5 * np.eye(5)[k]) - r) / 1.5 for k in range(5)], 1)
            free = ~(((x >= hi - 1e-6) & (J.T @ r < 0)) | ((x <= lo + 1e-6) & (J.T @ r > 0))); Jf = J[:, free]
            dx = np.zeros(5); dx[free] = np.linalg.solve(Jf.T @ Jf + lam * np.eye(int(free.sum())), -Jf.T @ r)
            xn = np.clip(x + dx, lo, hi); rn = err(xn)
            if rn @ rn < r @ r: x, r, lam = xn, rn, lam * 0.3
            else: lam *= 8
        e.update(zip(keys, map(float, x)))
        if target - curl(run(e), js) > 1.0: e["toes"] = max(target, e["toes"])      # short of it: show the value asked and the lock
    if PP.CONTACT[ph]:                        # contact phases: the skin decides the height of the paw
        for it in range(4):
            d, _ = request(name, ph, e, override); W = run(e); Pm, _ = skin(W)
            e["ty"] = e.get("ty", 0) - (min(lowest(Pm, s).values()) if not s["hoofed"] else float(Pm[s["sole"], 1].min() - P0[s["sole"], 1].min()))
    else:                                     # in the air: the lift of the table is a start; a longer paw needs more to clear the floor
        for it in range(2):
            d, _ = request(name, ph, e, override); Pm = skin(run(e))[0]; low = min(lowest(Pm, s).values()) if not s["hoofed"] else float(Pm[s["sole"], 1].min() - P0[s["sole"], 1].min())
            if low < 0: e["ty"] = e.get("ty", 0) - low + 0.0025 * H
    d, _ = request(name, ph, e, override); got, cut = clip(d)
    cut.update({k + ": no such control": (float(np.abs(v).max()), 0.0) for k, v in got.items() if "MISSING" in k})
    got = {k: v for k, v in got.items() if "MISSING" not in k}
    return got, cut, target


RES, POSE = {}, {}
for name in PAWS:
    for k in PAWS[name]["controls"].values(): ZERO[k] = np.zeros(3)
for name, s in PAWS.items():
    for ph in PP.PHASES:
        got, cut, target = solve(name, ph); m, W, Pm = measure(name, ph, got, cut, target)
        POSE[(name, ph)] = got
        RES["%s %s" % (name, ph)] = {"measures": m, "request": {k: [round(float(x), 4) for x in v] for k, v in got.items()},
                                     "checks": PP.judge(ph, s["kind"], m, LIMITS)}
fails = {k: [(c[0], c[1], c[3]) for c in v["checks"] if not c[2]] for k, v in RES.items()}
fails = {k: v for k, v in fails.items() if v}
json.dump({"hip": hip, "limits": LIMITS, "rest_joints_outside": REST_OUT, "results": RES, "fails": fails},
          open(os.path.join(a.out, "paw_test.json"), "w"), indent=1, default=float)
for k, v in RES.items():
    if v["measures"]["sole_fold_faces"]: print("note %-24s" % k, "%d faces folded in the sole crease" % v["measures"]["sole_fold_faces"])
    if v["measures"]["table_notes"]: print("note %-24s" % k, "; ".join(v["measures"]["table_notes"]))
for k, v in fails.items(): print("FAIL %-24s" % k, " | ".join("%s: %s (%s)" % f for f in v))
print("paw test: %d of %d poses pass; joints out of the skin at rest: %s; %.0f s" % (len(RES) - len(fails), len(RES), {k: v for k, v in REST_OUT.items() if v} or "none", time.time() - T0))

# ---------------------------------------------------------------- close-ups: one OpenGL render, one camera cut per frame
if not a.no_render:
    STEP = 4                                  # frames between phases in the step movie
    poses, shots, n = [], [], len(PP.PHASES)

    def lerp(name, x):
        i = int(x) % n; f = x - int(x); f = f * f * (3 - 2 * f) if not (PP.CONTACT[PP.PHASES[i]] and PP.CONTACT[PP.PHASES[(i + 1) % n]]) else f
        A, B = POSE[(name, PP.PHASES[i])], POSE[(name, PP.PHASES[(i + 1) % n])]
        return {k: A.get(k, np.zeros(3)) * (1 - f) + B.get(k, np.zeros(3)) * f for k in set(A) | set(B)}
    for i in range(n * STEP):
        d = {}
        for name in PAWS: d.update(lerp(name, i / STEP))
        W = evaluate({**ZERO, **BODY, **d}); poses.append(skin(W)[0])
        for name, s in PAWS.items():
            if i % STEP and s["side"] != "L": continue
            J = [[float(x) for x in pos(W, j)] for j in s["joints"]]
            target = [(J[1][k] + J[3][k]) / 2 for k in range(3)]
            if s["coffin"]: J.insert(3, [float(x) for x in pos(W, s["coffin"])])
            for ang, az in (("side", 90), ("front", 20)):
                shots.append(dict(pose=i, paw=name, angle=ang, phase=PP.PHASES[i // STEP] if i % STEP == 0 else None, joints=J, near_cut=0.36 * H,
                                  target=target, width=C.get("view_width", 0.5 * H), az=az * s["sg"], el=6))
    RS.render(R, a.out, poses, shots)
    json.dump({"shots": shots, "step": STEP, "phases": PP.PHASES}, open(os.path.join(a.out, "shots.json"), "w"))
    print("%d close-ups; %.0f s" % (len(shots), time.time() - T0))
sys.stdout.flush()
hou.exit(1 if fails else 0, suppress_save_prompt=True)
