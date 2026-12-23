"""One check for a step cycle: the table that holds the clip, and the numbers that are only reported.

    hython clip_check.py <clip.json> <keys.json> <out dir> [--sub 4]      rule: references/method/blocking.md, E5

keys.json comes from step_keys.py or from clip_record.py --read (the keys of the scene). Without --sub it judges the key
poses (blocking); with --sub 4 it also judges the curve every 1/4 frame (polish). Exit 1 when anything FAILS.
"""
import argparse
import json
import math
import os
import sys
import time

import hou
import numpy as np

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("clip"); ap.add_argument("keys"); ap.add_argument("out"); ap.add_argument("--sub", type=int, default=0); a = ap.parse_args()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import blocking_lib as BL    # noqa: E402
K = json.load(open(a.clip, encoding="utf-8")); Q = json.load(open(a.keys)); base = os.path.dirname(os.path.abspath(a.clip))
path = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
R.load(path(K["paw_test"])); pos, H, PAWS, PP = R.pos, R.H, R.PAWS, R.PP
CYC, ref = K["cycle"], K["reference"]; VC, V0 = ref["cycle"], ref["first"]; NEAR = ref.get("near", "L"); FACE = -1.0 if ref.get("facing", "left") == "left" else 1.0
SLIP = K.get("slip_mm", 0.0045 * H * 1000); POP = K.get("rot_speed_pop", 21.0 * 30.0 / K["fps"])
FR = [f for f in Q["frames"] if f < 1 + CYC]; KEYS = {n: dict((f, v) for f, v in ks) for n, ks in Q["keys"].items()}
FAIL, NOTE = [], []


def pose(f):                                                            # parms at a key, or on the curve
    d = {}
    for n, ks in KEYS.items():
        fs = [x for x in sorted(ks) if x < 1 + CYC]; g = (f - 1) % CYC + 1
        v = ks[g] if g in ks else BL.channel_at(Q["keys"][n], Q.get("slopes", {}).get(n), g, CYC)
        d.setdefault(n[:-1], np.zeros(3))["xyz".index(n[-1])] = v
    return d


def state(f):
    d = pose(f); W = R.evaluate(d); s = {n: {w: R.pivot(n, w) for w in ("heel", "ball", "tip")} for n in PAWS}; return d, W, s


def phase(name, f):                                                     # from step_keys, or from the events
    i = Q.get("info", {}).get(str(f), {}).get("paws", {}).get(name)
    if i: return i["phase"], i.get("pivot")
    kind = PAWS[name]["kind"]; e = K["events"][kind]; v = (K["key_video"][str(f)] - V0 if str(f) in K.get("key_video", {}) else (f - 1) * VC / CYC) + (0 if name[0] == NEAR else VC / 2) + V0; t = (v - e["touch"] + 0.75) % VC - 0.75
    lift, hu, to = [(e[k] - e["touch"]) % VC for k in ("lift", "heel_up", "tip_off")]
    if t < lift: return ("touch" if t < 1.5 else "settle" if t < 0.3 * hu else "stance" if t < hu else "heel_up" if t < to else "tip_off"), ("heel" if t < hu else "ball" if t < to else "tip")
    return ("landing" if (t - lift) / (VC - lift) > 0.8 else "mid_swing"), None


ST = {}; SHAPE = {n: {} for n in PAWS}; MESH = {}
for f in FR:
    d, W, piv = state(f); got, cut = R.clip(d); ST[f] = (d, W, piv)
    for n, s in PAWS.items():
        ph, which = phase(n, f); W = R.evaluate(d)
        m, _, Pm = R.measure(n, ph, d, {k: v for k, v in cut.items() if k[:-1] in s["controls"].values()}, None, W=W); MESH[(f, n)] = Pm[s["sole"]]
        t = m["turns"]
        for g, item, ok, txt in PP.judge(ph, s["kind"], m, R.LIMITS):
            if not ok: FAIL.append((f, n, ph, item, txt))
        if s["kind"] == "front" and ph not in ("mid_swing", "landing") and PP.z_shape(t, m["rest_turns"], ph, s["hoofed"]):
            FAIL.append((f, n, ph, "no Z", "wrist %+.0f, toes %+.0f" % t))
        if m["table_notes"]: NOTE.append((f, n, ph, "; ".join(m["table_notes"])))
        SHAPE[n][f] = (ph, m["curl"], t)
    paw_joints = {j for s in PAWS.values() for j in s.get("chain", s["joints"])}
    for l in R.CP.check({k: hou.Matrix4(v.tolist()) for k, v in W.items()}, R.W0h, R.tab) if R.tab else []:
        if not l["ok"] and l["item"].split(" ")[0] not in paw_joints: FAIL.append((f, "body", "", "range table", "%s %.0f, limit %s" % (l["item"], l["value"], list(l["span"]))))
    legs = {k[:-1] for k in cut} - {c for s in PAWS.values() for c in s["controls"].values()}
    if legs: FAIL.append((f, "body", "", "locks", ", ".join(sorted(legs))))

# slide of the pivot that holds the paw, and of the skin on the floor, against the treadmill
WORST = {}
for n, s in PAWS.items():
    for f, g in zip(FR, FR[1:] + [FR[0]]):
        (p0, w0), (p1, w1) = phase(n, f), phase(n, g); dt = (g - f) % CYC
        if not (w0 and w1): continue
        d = ST[g][2][n][w1] - ST[f][2][n][w1]; slip = math.hypot(d[0], d[2] + K["speed"] * dt) * 1000 / dt
        A, B = MESH[(f, n)], MESH[(g, n)]; on = (A[:, 1] < R.GAP) & (B[:, 1] < R.GAP); e = (B - A)[on]
        skin = float(np.percentile(np.hypot(e[:, 0], e[:, 2] + K["speed"] * dt), 95)) * 1000 / dt if on.any() else 0.0
        WORST[n] = max(WORST.get(n, (0, 0)), (max(slip, skin), g))
        if max(slip, skin) > SLIP: FAIL.append((g, n, p1, "slide", "pivot %s %.1f, skin %.1f mm per frame, limit %.1f" % (w1, slip, skin, SLIP)))
# the paw changes shape in the air, and every paw control moves
for n, s in PAWS.items():
    q = SHAPE[n]; air = [v[1] for v in q.values() if v[0] in ("mid_swing", "landing", "tip_off", "touch")]; need = 15.0 if s["kind"] == "front" else 12.5
    if max(air) - min(air) < need: FAIL.append(("all", n, "swing", "changes shape", "toe base moves %.0f deg, at least %.1f" % (max(air) - min(air), need)))
    for k, c in s["controls"].items():
        if k == "root": continue
        amp = max((max(KEYS[c + x].values()) - min(KEYS[c + x].values())) * (1000 if k == "paw_t" else 1) if c + x in KEYS else 0.0 for x in "xyz")
        if amp < 0.5: FAIL.append(("all", n, "", "control moves", "%s (%s) stays still" % (k, c)))
# the marks: near side, high-certainty segments, angle as a change from the rest picture
M = json.load(open(path(ref["marks"]))); RP = json.load(open(path(ref["rest_px"]))); RP = RP.get("rest_px_video", RP); nm = 0; off = []
scr = lambda p, q: math.degrees(math.atan2(-(q[1] - p[1]), FACE * (q[0] - p[0])))
for f in FR:
    v0 = str(K.get("key_video", {}).get(str(f)) or V0 + int(round((f - 1) * VC / CYC)) % VC); W = ST[f][1]
    for kind in K["events"]:
        js = PAWS[NEAR + "_" + kind]["joints"]
        v = str(Q.get("info", {}).get(str(f), {}).get("paws", {}).get(NEAR + "_" + kind, {}).get("video") or v0)
        for p, q in zip(js, js[1:]):
            mp, mq = M[v][NEAR + "_" + kind + "." + p[2:]], M[v][NEAR + "_" + kind + "." + q[2:]]
            if mp[2] != "high" or mq[2] != "high": continue
            e = PP.wrap((PP.sagittal(pos(W, p), pos(W, q)) - PP.sagittal(pos(R.W0, p), pos(R.W0, q))) - (scr(mp, mq) - scr(RP[p], RP[q]))); nm += 1; off.append(abs(e))
            ph = phase(NEAR + "_" + kind, f)[0]; flat = PAWS[NEAR + "_" + kind]["hoofed"] and not PAWS[NEAR + "_" + kind]["coffin"] and q == js[3] and ph in ("touch", "settle", "stance", "heel_up")
            if abs(e) > K.get("marks_deg", 12.0) and flat: NOTE.append((f, NEAR + "_" + kind, ph, "%s to %s %+.0f deg off (the hoof stays flat: the rig has no coffin joint)" % (p, q, e)))
            elif abs(e) > K.get("marks_deg", 12.0): FAIL.append((f, NEAR + "_" + kind, ph, "follows the marks", "%s to %s %+.0f deg off (video f%s)" % (p, q, e, v)))
# jumps, and the curve between the keys
SUB = [1 + i / max(a.sub, 1) for i in range(CYC * max(a.sub, 1) + 1)] if a.sub else sorted(FR) + [1 + CYC]
prev, wj = None, (0, "", 0); PAR = {}
for pr in R.part["Base.skel"].getEmbeddedGeometry().prims():
    q = [v.point().attribValue("name") for v in pr.vertices()]; PAR.update({y: x for x, y in zip(q, q[1:])})


def local(W, j):                                                        # rotation against the parent joint
    n = lambda m: m[:3, :3] / np.linalg.norm(m[:3, :3], axis=1, keepdims=True); return n(W[j]) @ n(W[PAR[j]]).T if j in PAR else n(W[j])
for f in SUB:
    d, W, piv = state(f)
    if prev:
        pf, pW, pp = prev
        for j in R.JOINTS:
            A, B = local(pW, j), local(W, j)
            wj = max(wj, (math.degrees(math.acos(np.clip((np.trace(A.T @ B) - 1) / 2, -1, 1))) / (f - pf), j, f))
    if a.sub and abs(f - round(f)) > 1e-6:
        g = (f - 1) % CYC + 1; k0 = max(x for x in FR if x <= g); k1 = min([x for x in FR if x > g] or [FR[0] + CYC]); k1 = (k1 - 1) % CYC + 1
        for n, s in PAWS.items():
            (p0, w0), (p1, w1) = phase(n, k0), phase(n, k1); con = bool(w0 and w1); W = R.evaluate(d); m, _, Pm = R.measure(n, "stance" if con else "mid_swing", d, {}, None, W=W)
            if m["lowest_mm"] < -R.GAP * 1000: FAIL.append((round(f, 2), n, "between keys", "not through the floor", "%.1f mm" % m["lowest_mm"]))
            if con and m["lowest_mm"] > R.GAP * 1000: FAIL.append((round(f, 2), n, "between keys", "leaves the floor", "%.1f mm" % m["lowest_mm"]))
            if con and pp:
                e = piv[n][w1] - pp[n][w1]; sl = math.hypot(e[0], e[2] + K["speed"] * (f - pf)) * 1000 / (f - pf)
                if sl > SLIP: FAIL.append((round(f, 2), n, "between keys", "slide", "%s %.1f mm per frame" % (w1, sl)))
            t = m["turns"]
            if s["kind"] == "front" and PP.z_shape(t, m["rest_turns"], "stance" if con else "mid_swing", s["hoofed"]): FAIL.append((round(f, 2), n, "between keys", "no Z", "wrist %+.0f, toes %+.0f" % t))
    prev = (f, W, piv)
pop = "fastest joint %s %.0f deg per frame at %g (pop from %.0f)" % (wj[1], wj[0], wj[2], POP)
if a.sub and wj[0] > POP: FAIL.append((wj[2], wj[1], "", "jump", pop))
flip = [n for n, ks in KEYS.items() if n[-3:-1] == "_r" and max(abs(ks[y] - ks[x]) for x, y in zip(sorted(ks), sorted(ks)[1:])) > 170]
if flip: FAIL.append(("all", "", "", "jump", "Euler flip: " + ", ".join(flip)))
if [n for n, ks in KEYS.items() if 1 + CYC in ks and abs(ks[1 + CYC] - ks[FR[0]]) > 1e-4]: FAIL.append((1 + CYC, "", "", "loop", "the closing key is not the first key"))

TAIL = [j for ch in K.get("chains", []) for j in ch["joints"]] or sorted(j for j in R.JOINTS if j.startswith("tail") and j[4:].isdigit()) + (["tail_end"] if "tail_end" in R.JOINTS else [])
tail = ""
if len(TAIL) > 2:                                                       # a tail that rides along like a stick; the marks of a stiff reference pass everything else
    seg = lambda W, p, q: (pos(W, q) - pos(W, p)) / np.linalg.norm(pos(W, q) - pos(W, p)); up = lambda v: math.degrees(math.asin(np.clip(v[1], -1, 1)))
    ptp = lambda y: float(max(y) - min(y)); side = lambda v: math.degrees(math.asin(np.clip(v[0], -1, 1)))
    ln = [seg(ST[f][1], TAIL[0], TAIL[-1]) for f in FR]; b0 = [seg(ST[f][1], TAIL[0], TAIL[1]) for f in FR]; b1 = [seg(ST[f][1], TAIL[-2], TAIL[-1]) for f in FR]
    sw, bo = ptp([side(v) for v in ln]), ptp([up(v) for v in ln]); bend = max(ptp([g(y) - g(x) for x, y in zip(b0, b1)]) for g in (side, up))
    tail = "tail, base to tip: swings %.0f deg to the sides, %.0f up and down (at least %.0f in one); its bend changes %.0f deg (at least %.0f)" % (sw, bo, K.get("tail_deg", 12.0), bend, K.get("tail_bend_deg", 8.0))
    if K.get("tail_still"): tail += "; still on purpose: %s" % K["tail_still"]
    else:
        if max(sw, bo) < K.get("tail_deg", 12.0): FAIL.append(("all", "tail", "", "tail moves", "%.0f deg to the sides, %.0f up and down, at least %.0f in one" % (sw, bo, K.get("tail_deg", 12.0))))
        if bend < K.get("tail_bend_deg", 8.0): FAIL.append(("all", "tail", "", "tail is not a stick", "its bend changes %.0f deg, at least %.0f" % (bend, K.get("tail_bend_deg", 8.0))))
for n, ks in KEYS.items():                                              # a body channel that goes and comes back at once
    if n[-3:-1] != "_r" or any(n[:-1] in s["controls"].values() for s in PAWS.values()): continue
    kf = [f for f in sorted(ks) if f < 1 + CYC]; y = [ks[f] for f in kf]; span = max(y) - min(y)
    for i, f in enumerate(kf):
        a_, b_ = y[i] - y[i - 1], y[(i + 1) % len(kf)] - y[i]
        if span > 3 and a_ * b_ < 0 and min(abs(a_), abs(b_)) > 0.6 * span: NOTE.append((f, "body", "", "zigzag in %s: %+.1f then %+.1f deg, look at it" % (n, a_, b_)))
REP = {}
for j in K.get("report", []): y = [pos(ST[f][1], j) * 1000 for f in FR]; REP[j] = [round(float(np.ptp([q[i] for q in y])), 1) for i in range(3)]
os.makedirs(a.out, exist_ok=True); lines = ["FAIL key %-5s %-8s %-10s %-22s %s" % x for x in FAIL] + ["note key %-5s %-8s %-10s %s" % x for x in NOTE]
lines += ["", "marks: %d high-certainty segments, median %.1f, worst %.1f deg" % (nm, np.median(off) if off else 0, max(off or [0])), "slide per paw, worst (mm per frame, at key): " + ", ".join("%s %.1f at %s" % (n, v[0], v[1]) for n, v in WORST.items()),
          "toe base in the air, min to max: " + ", ".join("%s %.0f to %.0f" % (n, min(v[1] for v in q.values()), max(v[1] for v in q.values())) for n, q in SHAPE.items()), pop,
          "travel of the body, mm (side, up, forward): " + ", ".join("%s %s" % kv for kv in REP.items())] + ([tail] if tail else [])
lines += ["%s: %d FAIL in %d keys%s; %.0f s" % ("CLIP PASSES" if not FAIL else "CLIP FAILS", len(FAIL), len(FR), ", curve every 1/%d frame" % a.sub if a.sub else "", time.time() - T0)]
open(os.path.join(a.out, "clip_check.txt"), "w", encoding="utf-8").write("\n".join(lines)); json.dump({"fails": FAIL, "phases": {n: {str(f): v[0] for f, v in q.items()} for n, q in SHAPE.items()}}, open(os.path.join(a.out, "clip_check.json"), "w"), default=float)
print("\n".join(lines)); sys.stdout.flush(); hou.exit(1 if FAIL else 0, suppress_save_prompt=True)
