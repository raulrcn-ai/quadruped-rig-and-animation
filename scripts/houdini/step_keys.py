"""Builds the keys of a step cycle (walk, trot...) in place, from the marks of a reference and the phases of each paw.

    hython step_keys.py <clip.json> <keys.json>            rule: references/method/blocking.md, E4
    hython step_keys.py <clip.json> <keys_out.json> --tail-only <keys.json>     redo the chains, keep every other channel

About 20 s for 12 keys. The scene is opened in memory and never saved; record with clip_record.py after clip_check.py.
What it does, per key: trunk to the marked heights + body sway -> planted paws (the pivot of the phase on the treadmill
line, metapodial at the marked angle, height by the skin) -> paws in the air (wrist or hock on the marked path, metapodial
and toes at the marked angles) -> head, tail, ears. The far side is the near side half a cycle later, mirrored.

clip.json (example: examples/houdini/h22/clip_walk.json)
  paw_test, paw_test_result   the character's paw_test.json, and the paw_test.json written by the test on this rig
  fps, cycle, keys            frames of the cycle in the clip, and the key frames (1..cycle)
  speed                       treadmill, metres per frame
  elbow_work                  optional, degrees (155): above it the scapula slides instead of the elbow opening more
  reference: marks, rest_px (joints of the rig at rest in the same picture), first, cycle (frames of the stride in the
             video), facing ("left" or "right" on screen), near ("L" or "R": the side the camera sees)
  events: {"front": {touch, heel_up, tip_off, lift}, "hind": {...}}    near side, in video frames
  fits, surge, sway, chains   the body: see the example. Every value is a change from the mean of the stride
  chains[].from_rest (optional): true when the carriage of the tail in the gait is not the one of the rest picture (rest_px needs its joints)
  chains[].wave (optional): {"up_deg": [base, tip], "side_deg": [base, tip], "lag": 1.57, "side": "{}_ry"}   the tail follows the
             root (bounce and sway of the croup) with a delay to the tip; from the marks it keeps only the mean carriage. Use it
             whenever the tail of the reference is stiff, which is what the video generators give. Amplitudes ESTIMATED
  key_video (optional): {"<key>": video frame} when a key should read another frame than the nearest one
  lean (optional): {"front": {"<key>": deg}, "hind": {...}}   lean of the metapodial over flat toes from touch to stance, near
             side, when the marks show more than the built-in 8 / 5 / 4 deg; lean_toes: toe turn per degree of heel (1.0-1.2)
  root_release (optional, 0-1): fraction of the swing in which the scapula comes back; without it, it returns in one key
  base_height_mm (optional): the trunk rides this much above (+) or below (-) its rest height, mean of the stride;
             a number, or one per joint of "heights" ({"chest": -10, "pelvis": -40})
  paw_yaw: {"front": deg, "hind": deg}   twist of the paw in mid-swing (a side view does not show it: ESTIMATED)
"""
import json
import math
import os
import sys
import time

import hou
import numpy as np

T0 = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import blocking_lib as BL    # noqa: E402

cfg = sys.argv[1]; K = json.load(open(cfg, encoding="utf-8")); base = os.path.dirname(os.path.abspath(cfg))
path = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
R.load(path(K["paw_test"])); pos, H, PAWS = R.pos, R.H, R.PAWS
ref = K["reference"]; M = json.load(open(path(ref["marks"]))); M = {int(k): v for k, v in M.items()}
RP = json.load(open(path(ref["rest_px"]))); RP = RP.get("rest_px_video", RP)
CYC, VC, V0 = K["cycle"], ref["cycle"], ref["first"]; NEAR = ref.get("near", "L"); FAR = "R" if NEAR == "L" else "L"
FACE = -1.0 if ref.get("facing", "left") == "left" else 1.0            # screen x of "forward"
TEST = json.load(open(path(K["paw_test_result"])))["results"]
V = {}                                                                 # values of the key being built, control -> xyz


def vtime(c, half=0.0): return (c - 1) * VC / CYC + half * VC          # exact time in the stride, video frames


def vframe(c, half=0.0):                                               # marked video frame nearest to clip frame c
    if str(c) in K.get("key_video", {}): return V0 + int(K["key_video"][str(c)] - V0 + half * VC) % VC
    return V0 + int(round(vtime(c, half))) % VC


def mark(f, name): return np.array(M[f][name][:2], float)
def sure(f, *names): return all(M[f][n][2] == "high" for n in names)
def screen(a, b): return math.degrees(math.atan2(-(b[1] - a[1]), FACE * (b[0] - a[0])))     # 0 = forward, -90 = down
def sag(W, a, b): return R.PP.sagittal(pos(W, a), pos(W, b))
wrap = R.PP.wrap
STRIDE = range(V0, V0 + VC)


def put(ch, v, dst=None):                                              # "C_cog_ctrl_ty" -> component of a vector control
    d = V if dst is None else dst; d.setdefault(ch[:-1], np.zeros(3)); d[ch[:-1]] = d[ch[:-1]].copy(); d[ch[:-1]]["xyz".index(ch[-1])] = v


def run(extra=None): return R.evaluate({**V, **(extra or {})})


for j in sorted(M[V0]):                                                # a body mark that hops drags the whole trunk or tail with it
    if j.split(".")[0] not in ("spine", "tail", "head"): continue
    d = {v: float(np.linalg.norm(mark(v + 1, j) - mark(v, j))) for v in STRIDE if v + 1 in M}; hop = [v + 1 for v, x in d.items() if x > max(6.0, 4 * np.median(list(d.values())))]
    if hop: print("WARNING mark %s hops at video frames %s: look at the picture, correct a copy of the marks" % (j, hop))


# ---------------------------------------------------------------- phases of a paw along the stride
def phase(kind, v):
    """(phase name, fraction of the swing) of the near paw at the video time v (exact, not rounded: the treadmill is)."""
    e = K["events"][kind]; t = (v - e["touch"] + 0.75) % VC - 0.75; lift = (e["lift"] - e["touch"]) % VC
    hu, to = (e["heel_up"] - e["touch"]) % VC, (e["tip_off"] - e["touch"]) % VC
    if t < lift:
        return ("touch" if t < 1.5 else "settle" if t < 0.3 * hu else "stance" if t < hu else "heel_up" if t < to else "tip_off"), 0.0
    s = (t - lift) / (VC - lift); return ("landing" if s > 0.8 else "mid_swing"), s


def leg_names(kind):                                                   # marks and rest names of the near leg
    js = PAWS[NEAR + "_" + kind]["joints"]; return [j[2:] for j in js], NEAR + "_" + kind + "."


def paw_mark(kind, v):
    """What the marks say of the near paw: metapodial and toe angles (change from rest), wrist or hock from the leg root."""
    (up, mid, ball, toe), p = leg_names(kind); b = PAWS[NEAR + "_" + kind]["chain"][0]; r = lambda j: np.array(RP[NEAR + "_" + j], float)
    root = b[2:]; m = lambda j: mark(v, p + j)
    meta = wrap(screen(m(mid), m(ball)) - screen(r(mid), r(ball))); toes = wrap(screen(m(ball), m(toe)) - screen(r(ball), r(toe)))
    d = ((m(mid) - m(root)) - (r(mid) - r(root))) * [FACE, -1.0]                                 # px, forward and up
    scale = np.linalg.norm(pos(R.W0, NEAR + "_" + mid)[1:] - pos(R.W0, NEAR + "_" + root)[1:]) / np.linalg.norm(r(mid) - r(root))
    return meta, toes, d * scale, sure(v, p + mid, p + ball), sure(v, p + ball, p + toe)


MARK = {k: {v: paw_mark(k, v) for v in STRIDE} for k in K["events"]}
TRACK = {}                                                             # z of the flat paw at video time t after the touch
for kind, e in K["events"].items():
    n = int((e["heel_up"] - e["touch"]) % VC); step = K["speed"] * CYC / VC; zs = []
    for t in range(1, n):
        v = V0 + (int(e["touch"]) + t - V0) % VC; zs.append(MARK[kind][v][2][0] + step * t)
    TRACK[kind] = (float(np.median(zs)), step)
    print("%s: touches %.1f mm ahead of its rest place, scatter of the marks %.1f mm" % (kind, TRACK[kind][0] * 1000, 1000 * np.std(zs)))

# ---------------------------------------------------------------- body: change from the mean of the stride, both halves averaged
def mean_ref(fn): return float(np.mean([fn(v) for v in STRIDE]))
def halves(fn, c): return 0.5 * (fn(vframe(c)) + fn(vframe(c, 0.5)))
PXM = np.linalg.norm(pos(R.W0, PAWS[NEAR + "_front"]["chain"][0]) - pos(R.W0, PAWS[NEAR + "_hind"]["chain"][0])) / np.linalg.norm(
    np.array(RP[PAWS[NEAR + "_front"]["chain"][0]], float) - np.array(RP[PAWS[NEAR + "_hind"]["chain"][0]], float))   # metres per px on the body
print("body scale %.3f mm per px" % (PXM * 1000))


BASEH = K.get("base_height_mm", 0.0)


def fit(spec, c, half=0.0, both=True):
    chans = [(k.split("+"), lim) for k, lim in spec["channels"].items()]; goals = []
    avg = (lambda fn: halves(fn, c)) if both else (lambda fn: fn(vframe(c, half)))
    for j, mk in spec.get("heights", {}).items():
        if "*" in mk:                                                  # "0.75*chest": follows another joint
            g, o = mk.split("*"); goals.append(("h", j, float(g) * (pos(run(), o)[1] - pos(R.W0, o)[1]) * 1000)); continue
        fn = lambda v, mk=mk: -mark(v, mk)[1] * PXM * 1000; goals.append(("h", j, avg(fn) - mean_ref(fn) + (BASEH.get(j, 0.0) if isinstance(BASEH, dict) else BASEH)))
    for seg, mk in spec.get("angles", {}).items():
        a, b = mk.split(">"); v0 = V0; u = lambda v: wrap(screen(mark(v, a), mark(v, b)) - screen(mark(v0, a), mark(v0, b)))
        goals.append(("a", seg.split(">"), avg(u) - mean_ref(u)))

    def ev(x):
        d = {}
        for (names, _), val in zip(chans, x):
            for n in names: put(n, val / (1000.0 if "_t" in n[-3:] else 1.0), d) if n[:-1] in d else (d.__setitem__(n[:-1], V.get(n[:-1], np.zeros(3)).copy()), put(n, val / (1000.0 if "_t" in n[-3:] else 1.0), d))
        W = run(d); ev.d = d
        return [(pos(W, g[1])[1] - pos(R.W0, g[1])[1]) * 1000 if g[0] == "h" else wrap(sag(W, *g[1]) - sag(R.W0, *g[1])) for g in goals]
    x, left, ok = BL.solve(ev, [0.0] * len(chans), [g[2] for g in goals], limits=[lim for _, lim in chans], probe=0.5, tol=0.05)
    ev(x); V.update(ev.d); return left


def sign(ch, joint, axis, amount):                                     # which way a channel moves a joint, measured
    V.clear(); put(ch, amount); s = pos(run(), joint)[axis] - pos(R.W0, joint)[axis]; V.clear(); return 1.0 if s > 0 else -1.0


SW = K.get("sway", {}); SG = {}
for part, s in SW.items():
    if part in ("pelvis", "chest"):
        j = PAWS["L_hind" if part == "pelvis" else "L_front"]["chain"][0]
        SG[part] = (sign(s["roll"], j, 1, 5.0), sign(s["yaw"], j, 2, 5.0), sign(s["pitch"], s["pitch_joint"], 1, 5.0) if s.get("pitch") else 0)


def adv(kind, side, c):                                                # how far forward a paw is, for the yaw
    half = 0.0 if side == NEAR else 0.5; v = vframe(c, half); x = V0 + vtime(c, half); ph, _ = phase(kind, x); t = (x - K["events"][kind]["touch"] + 0.75) % VC - 0.75
    return MARK[kind][v][2][0] if ph in ("mid_swing", "landing") else TRACK[kind][0] - TRACK[kind][1] * t


YAWMAX = {k: max(abs(adv(k, "L", c) - adv(k, "R", c)) for c in K["keys"]) or 1.0 for k in K["events"]}


def sway(c):
    """Roll, yaw, pitch and side shift by the phase of the legs (references/method/quadrupeds.md, "Body sway in the walk")."""
    for part, s in SW.items():
        if part not in SG: continue
        kind = "hind" if part == "pelvis" else "front"; tL = K["events"][kind]["touch"] - (0 if NEAR == "L" else VC / 2)
        ph = ((V0 + (c - 1) * VC / CYC - tL) / VC) % 1.0; r, y, pt = SG[part]
        put(s["roll"], r * s["roll_deg"] * math.sin(2 * math.pi * (ph - 0.29)))
        put(s["yaw"], y * s["yaw_deg"] * (adv(kind, "L", c) - adv(kind, "R", c)) / YAWMAX[kind])
        if pt: put(s["pitch"], pt * s["pitch_deg"] * math.cos(4 * math.pi * ph))
        if part == "pelvis" and SW.get("side"): put(SW["side"]["channel"], SW["side"]["mm"] / 1000 * math.sin(2 * math.pi * (ph - 0.29)))
    for f in SW.get("follow", []): put(f["channel"], f["gain"] * V.get(f["of"][:-1], np.zeros(3))["xyz".index(f["of"][-1])])


# ---------------------------------------------------------------- paws
def mir(v, sg): return np.array([v[0], sg * v[1], sg * v[2]], float)


def t0(kind, tm): return (tm - K["events"][kind]["touch"] + 0.75) % VC - 0.75


def paw(side, kind, c):
    name = side + "_" + kind; s = PAWS[name]; ctl = s["controls"]; sg = s["sg"]; js = s["joints"]
    half = 0.0 if side == NEAR else 0.5; v = vframe(c, half); tm = V0 + vtime(c, half); ph, sw = phase(kind, tm)
    if ph == "touch" and not (s["hoofed"] and t0(kind, tm) >= 0): v = V0 + int(K["events"][kind]["touch"] - V0) % VC          # a key just before the touch reads the touch
    meta, toe, wr, ok_m, ok_t = MARK[kind][v]
    rest = R.PP.paw_angles([pos(R.W0, j) for j in js]); info = {"video": v, "phase": ph, "sure": [ok_m, ok_t]}
    x = {k: np.zeros(3) for k in ctl}; e = K["events"][kind]; t = (tm - e["touch"] + 0.75) % VC - 0.75
    req = TEST[name + " mid_swing"]["request"]; tz = req.get(ctl["toes"], [0, 0, 0]); pz = req.get(ctl["paw_r"], [0, 0, 0])
    parms = lambda: {ctl[k]: x[k] for k in ctl}
    seg = lambda W: (wrap(sag(W, js[1], js[2]) - sag(R.W0, js[1], js[2])), R.curl(W, js))

    def heights():
        W = run(parms()); Pm = R.skin(W)[0]; h = R.lowest(Pm, s)
        return W, Pm, h, float(Pm[s["sole"], 1].min() - R.P0[s["sole"], 1].min())
    if ph not in ("mid_swing", "landing"):
        z = TRACK[kind][0] - TRACK[kind][1] * t; which = {"heel_up": "ball", "tip_off": "tip"}.get(ph, "heel")
        if "root" in ctl and z < 0: x["root"][2] = max(-0.09 * H, 0.27 * z)            # the scapula follows the paw back
        x["paw_t"][2] = z; R.evaluate({}); goal = R.pivot(name, which) + [0, 0, z]
        if s["coffin"]:                                                                  # hoof with its own joint: it stays flat, the pastern gives the height of the fetlock the marks ask for
            out = [(e[k] - e["touch"]) % VC for k in ("tip_off", "lift")]; hp = min(toe, 0.0) * (0.6 + 0.4 * min(1.0, max(0.0, (t - out[0]) / max(1, out[1] - out[0])))) if ph == "tip_off" else 0.0
            lk = R.LOCK.get(ctl["hoof"], [[-90] * 3, [90] * 3]); c_ = float(np.clip(R.pastern(name, toe, hp) - hp, lk[0][2], lk[1][2])); x["hoof"][2] = c_
            x["tip"][0] = min(max(-meta, 0.0), -hp); x["heel"][0] = -max(meta, 0.0); x["ball"][0] = max(0.0, -meta - x["tip"][0]); x["toes"][0] = -(hp + c_) - x["heel"][0] - x["tip"][0]
            info["fetlock_sink_deg"] = round(hp + c_, 1)
        elif s["hoofed"]:                                                                # a hoof: flat and still, the metapodial turns over it; then it rolls over the toe
            if ph == "tip_off": roll = float(np.clip(-toe, 0, 60)); x["tip"][0] = min(max(-meta, 0.0), roll); x["ball"][0] = max(0.0, -meta - x["tip"][0]); x["toes"][0] = roll - x["tip"][0]
            elif meta > 0: x["heel"][0] = -meta; x["toes"][0] = meta
            else: x["ball"][0] = -meta
        elif ph == "heel_up": x["ball"][0] = np.clip(-meta if meta < 0 else 0, 0, 60)     # the metapodial stands up over planted toes
        if ph == "tip_off" and not s["hoofed"]:                                                              # the toes roll over the tips, the rest at the ball
            up = np.clip(-toe if ok_t else 0.5 * -meta, 0, 45); x["tip"][0] = up; rel = -meta - up
            if rel < 0 and ok_t:                                       # toes folded more than the metapodial: the tip roll carries the metapodial
                ex = up + min(meta, 0.0); up = x["tip"][0] = up - 0.67 * ex; rel = -0.33 * ex            # a third of the fold each (measured: more toe curl drags the claws > slip)
            x["ball" if rel >= 0 else "toes"][0] = min(abs(rel), 60 if rel >= 0 else 20)
        big = {"touch": 8, "settle": 5, "stance": 4}.get(ph, 0); want = float(np.clip(-meta, -big, big)) if big and t < 0.6 * ((e["heel_up"] - e["touch"]) % VC) else 0.0        # a paw may land a little toes-first

        if s["hoofed"]: want = 0.0
        if K.get("lean") and which == "heel":                                                             # lean of the metapodial over flat toes, per key of the near side
            want = -float(K["lean"][kind].get(str(int(c if side == NEAR else (c - 1 + CYC // 2) % CYC + 1)), 0))

        def place():
            for _ in range(3):
                run(parms()); d = goal - R.pivot(name, which); x["paw_t"] = x["paw_t"] + d
                if np.linalg.norm(d) < 1e-6: break
        hl = R.LOCK.get(ctl["heel"])
        if hl: want = float(np.clip(want, hl[0][0], hl[1][0]))
        ratio = K.get("lean_toes", 1.0) if want < 0 else 1.0; depth = 0.9 if want < 0 and K.get("lean") else 0.3
        for share in ((1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.25, 0.0) if want else (0.0,)):
            if want: x["heel"][0] = want * share; x["toes"][0] = max(0.0, -want * share) * ratio
            place(); W, Pm, h, low = heights(); g = R.GAP
            if which == "heel" and (ph != "touch" or want < 0): up = -(max(h.values()) + min(h.values())) / 2; up = max(up, -(depth if share else 0.3) * g - low); fits = max(abs(q + up) for q in h.values()) <= g
            elif which == "tip": up = -low if low < 3 * g else 0.0; fits = True                        # the claws are what still touches
            else: up = max(-min(h.values()) if which == "heel" else 0.0, -0.3 * g - low); fits = low + up >= -g
            if fits: break
        x["paw_t"][1] += up
        if "root" in ctl:                      # leg too straight: the scapula slides after the paw, up to 0.09 H
            work = K.get("elbow_work", 155.0); A = lambda W: [pos(W, j) for j in s["chain"][:3]]
            def ang(W): p, q, r = A(W); return math.degrees(math.acos(np.clip((p - q) @ (r - q) / np.linalg.norm(p - q) / np.linalg.norm(r - q), -1, 1)))
            way = -1.0 if z < 0 else 1.0
            while ang(run(parms())) > work and abs(x["root"][2]) < 0.09 * H - 1e-6: x["root"][2] = way * min(0.09 * H, abs(x["root"][2]) + 0.002)
            info["elbow"] = round(ang(run(parms())), 1)
        info.update(pivot=which, ground_mm=round((low + up) * 1000, 2))
    else:
        b = s["chain"][0]; Wb = run(); goal = (pos(Wb, b) - pos(R.W0, b) + pos(R.W0, js[1]))[1:] + [wr[1], wr[0]]   # (y, z) of the wrist or hock
        if "root" in ctl and K.get("root_release"):                                                    # the scapula comes back during the swing, not in one frame
            r0 = max(-0.09 * H, 0.27 * (TRACK[kind][0] - TRACK[kind][1] * ((e["lift"] - e["touch"]) % VC))); q0 = min(1.0, sw / K["root_release"]); x["root"][2] = r0 * (1 - q0 * q0 * (3 - 2 * q0))
        full = s["swing_curl"]
        curl = float(np.clip(wrap(meta - toe) if ok_t and ok_m else full * R.PP.swing_curl(kind, sw), 0, full * 1.05))
        yaw = sg * K.get("paw_yaw", {}).get(kind, 0.0) * math.sin(math.pi * sw)

        def ev(q):
            share = q[3] / max(full, 1.0)
            x["paw_t"] = np.array([0, q[0] / 1000, q[1] / 1000]); x["paw_r"] = np.array([q[2], pz[1] * share + yaw, pz[2] * share]); x["toes"] = np.array([q[3], tz[1] * share, tz[2] * share])
            W = run(parms()); m, cu = seg(W); p = pos(W, js[1]); return [p[1] * 1000, p[2] * 1000, m, cu]
        lk = R.LOCK.get(ctl["toes"], [[-90] * 3, [90] * 3])
        def elbow(): p, q_, r = [pos(run(parms()), j) for j in s["chain"][:3]]; return math.degrees(math.acos(np.clip((p - q_) @ (r - q_) / np.linalg.norm(p - q_) / np.linalg.norm(r - q_), -1, 1)))
        while True:                                                    # the scapula gives way while the leg is pulled straight behind the body
            goals = [goal[0] * 1000, goal[1] * 1000, meta, curl]; best = None
            for turn in (0.0, -meta, 0.5 * -meta, -meta + 25, -meta - 25):                    # several starts: with the leg almost straight the solver can stop short
                y0 = ev([30, wr[0] * 1000, turn, curl])
                s_ = BL.solve(ev, [30 + goals[0] - y0[0], wr[0] * 1000 + goals[1] - y0[1], turn, curl], goals, limits=[(-60, 0.4 * H * 1000), (-0.7 * H * 1000, 0.7 * H * 1000), (-80, 100), (lk[0][0], lk[1][0])], probe=0.5, tol=0.05, weights=[1, 1, 1, 1])
                if best is None or s_[1] < best[1]: best = s_
                if best[1] < 0.5: break
            q, left, ok = best
            ev(q)
            if "root" not in ctl or not K.get("root_release") or sw > 0.5 or (left < 0.5 and elbow() <= (165.0 if abs(x["root"][2]) < 0.09 * H - 1e-6 else 171.0)): break
            if abs(x["root"][2]) < 0.09 * H - 1e-6: x["root"][2] = max(-0.09 * H, x["root"][2] - 0.01 * H); continue
            up_ = pos(run(parms()), b)[1:] - goal; goal = goal + up_ / np.linalg.norm(up_) * 0.002 * H; info["shortened_mm"] = round(info.get("shortened_mm", 0) + 2.0 * H, 1)      # still straight: the wrist comes toward the shoulder
            if info["shortened_mm"] > 40 * H: break
        ev(q); W, Pm, h, low = heights(); clear = 0.01 * H * math.sin(math.pi * min(1.0, max(0.12, sw)))    # never scrapes
        if low < clear: x["paw_t"][1] += clear - low
        info.update(swing=round(sw, 2), curl=round(curl, 1), left=round(left, 2), ground_mm=round(max(low, clear) * 1000, 2))
    got, cut = R.clip(parms()); V.update(got); info["clipped"] = {k: [round(q, 1) for q in v2] for k, v2 in cut.items()}
    return info


OUT, INFO = {}, {}
OLD = json.load(open(sys.argv[sys.argv.index("--tail-only") + 1])) if "--tail-only" in sys.argv else None


def chains(c):                                                         # tail: smooth marked line (harmonics 0-2), base to tip
    for ch in K.get("chains", []):
        A = lambda v: [f(2 * math.pi * h * (v - V0) / VC) for h in (1, 2) for f in (math.cos, math.sin)]
        for i, (a, b) in enumerate(zip(ch["joints"], ch["joints"][1:])):
            ma, mb = ch["marks"][i], ch["marks"][i + 1]; y = np.array([wrap(screen(mark(v, ma), mark(v, mb)) - screen(mark(V0, ma), mark(V0, mb))) for v in STRIDE])
            co = np.linalg.lstsq(np.array([[1.0] + A(v) for v in STRIDE]), y, rcond=None)[0]; vc = V0 + (c - 1) * VC / CYC
            goal = (0.0 if ch.get("wave") else float(np.dot(co[1:], A(vc)))) + (wrap(co[0] + screen(mark(V0, ma), mark(V0, mb)) - screen(RP[a], RP[b])) if ch.get("from_rest") else 0.0); chn = ch["channel"].format(a)

            def ev(q): put(chn, q[0]); return [wrap(sag(run(), a, b) - sag(R.W0, a, b))]
            q, _, _ = BL.solve(ev, [0.0], [goal], limits=[ch["limits"]], probe=0.5, tol=0.05); put(chn, q[0])


for c in K["keys"]:
    if OLD:
        V.clear(); INFO[c] = OLD["info"][str(c)]
        for k, ks in OLD["keys"].items(): put(k, dict(map(tuple, ks))[c])
        for ch in K.get("chains", []):
            for j in ch["joints"][:-1]: V.pop(ch["channel"].format(j)[:-1], None)
        chains(c); got, cut = R.clip(V); OUT[c] = {k: v.copy() for k, v in got.items()}; continue
    V.clear(); sway(c)
    if K.get("surge"):
        fn = lambda v: FACE * np.mean([mark(v, m)[0] for m in K["surge"]["marks"]]) * PXM; put(K["surge"]["channel"], halves(fn, c) - mean_ref(fn))
    left = [round(fit(s, c), 2) for s in K.get("fits", []) if not s.get("side")]
    INFO[c] = {"fits_left": left, "paws": {}}
    for kind in K["events"]:
        for side in "LR": INFO[c]["paws"][side + "_" + kind] = paw(side, kind, c)
    for s in K.get("fits", []):
        if s.get("side"): fit(s, c, 0.0 if s["side"] == NEAR else 0.5, both=False)
    chains(c)
    got, cut = R.clip(V); OUT[c] = {k: v.copy() for k, v in got.items()}
    INFO[c]["clipped_body"] = {k: v2 for k, v2 in cut.items() if not any(k[:-1] in p["controls"].values() for p in PAWS.values())}
for ch in K.get("chains", []):                                         # the tail is pulled by its root, known only now
    if not ch.get("wave"): continue
    w = ch["wave"]; js = ch["joints"]; n = len(js) - 1; side = w.get("side", "{}_ry"); W = {c: R.evaluate(OUT[c]) for c in K["keys"]}
    def turn(chn, axis):                                                # sign of a channel: +1 when it takes the tip up / to +x
        c0 = K["keys"][0]; d = {k: v.copy() for k, v in OUT[c0].items()}; put(chn, d.get(chn[:-1], np.zeros(3))["xyz".index(chn[-1])] + 1.0, d); return 1.0 if pos(R.evaluate(d), js[-1])[axis] > pos(W[c0], js[-1])[axis] else -1.0
    for key, chn, axis in (("up_deg", ch["channel"], 1), ("side_deg", side, 0)):
        root = BL.drive(K["keys"], [pos(W[c], js[0])[axis] for c in K["keys"]], CYC); sg = turn(chn.format(js[0]), axis)
        print("tail %s: the root moves %.0f mm, %d per stride; segments %s deg" % (key, 2000 * root[2], root[0], w[key]))
        for c in K["keys"]:
            y = BL.tail_wave(n, c, CYC, root, w[key], w.get("lag", math.pi / 2))
            for i, j in enumerate(js[:-1]):
                name = chn.format(j); put(name, OUT[c].get(name[:-1], np.zeros(3))["xyz".index(name[-1])] + sg * (y[i] - (y[i - 1] if i else 0.0)), OUT[c])
    for c in K["keys"]:
        OUT[c], cut = R.clip(OUT[c]); cut = {k: v for k, v in cut.items() if any(k.startswith(j) for j in js)}
        if cut: print("WARNING tail against its limits at key %d: %s" % (c, sorted(cut)))
keys = {}
frames = K["keys"] + [K["keys"][0] + CYC]
for k in sorted({k for d in OUT.values() for k in d}):
    for i, a in enumerate("xyz"): keys[k + a] = [[f, round(float(OUT[(f - 1) % CYC + 1].get(k, np.zeros(3))[i]), 6)] for f in frames]
json.dump({"clip": os.path.abspath(cfg), "frames": frames, "cycle": CYC, "speed": K["speed"], "keys": keys, "info": {str(c): i for c, i in INFO.items()}}, open(sys.argv[2], "w"), indent=1, default=float)
for c, i in INFO.items() if not OLD else (): print("key %2d fits left %s | %s" % (c, i["fits_left"], "  ".join("%s f%d %s%s" % (n, p["video"], p["phase"], " CLIPPED %s" % p["clipped"] if p["clipped"] else "") for n, p in i["paws"].items())))
print("keys: %d frames, %d channels -> %s; %.0f s" % (len(frames), len(keys), sys.argv[2], time.time() - T0)); sys.stdout.flush()
hou.exit(0, suppress_save_prompt=True)
