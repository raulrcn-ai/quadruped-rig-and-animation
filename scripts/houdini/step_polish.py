"""Polish of a step cycle on hooves: blocking keys -> keys with their own slopes, solved against the floor.

    hython step_polish.py <clip.json> <blocking keys.json> <keys_out.json>      rule: references/method/polish.md

Trunk, head and tail keep the values of the blocking; each key gets the slope of a smooth periodic line through them. Each leg
follows a continuous target (hoof tip, metapodial angle, hoof angle, scapula): in the stance the tip stays on the treadmill
line, in the swing it follows the marks, joined to the line at both ends. The channels are solved at each key and at
+-DT around it, so the slope of the key is the slope of the solved motion. Keys: every stance frame, swing keys of the blocking.

clip.json, "polish": {"touch": {"front": 2, "hind": 10}, "lift": {"front": 8, "hind": 17},   first and last frame on the floor, near side
                      "swing": {"front": [...], "hind": [...]},                              key frames in the air, near side
                      "early_roll": {"front": 6},   optional: degrees of roll just before the last stance frame, when the leg gets there straight
                      "root_forward": 0.035,        optional (in H): the scapula goes forward for the touch, so the elbow does not lock straight
                      "shift": {"C_cog_ctrl_ty": -0.015},   optional: constant added to a body channel
                      "touch_speed": 0.016}         optional: metres per frame the hoof still falls when it meets the floor
"""
import json, math, os, sys, time

import hou
import numpy as np

T0 = time.time(); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import blocking_lib as BL    # noqa: E402
K = json.load(open(sys.argv[1], encoding="utf-8")); base = os.path.dirname(os.path.abspath(sys.argv[1])); Q = json.load(open(sys.argv[2]))
path = lambda p: p if os.path.isabs(p) else os.path.join(base, p); R.load(path(K["paw_test"])); pos, H, PAWS, wrap = R.pos, R.H, R.PAWS, R.PP.wrap
P, ref, CYC, DT = K["polish"], K["reference"], K["cycle"], 0.1; NEAR = ref.get("near", "L"); FACE = -1.0 if ref.get("facing", "left") == "left" else 1.0
VC, V0 = ref["cycle"], ref["first"]; M = {int(k): v for k, v in json.load(open(path(ref["marks"]))).items()}; RP = json.load(open(path(ref["rest_px"]))); RP = RP.get("rest_px_video", RP)
TEST = json.load(open(path(K["paw_test_result"])))["results"]
screen = lambda a, b: math.degrees(math.atan2(-(b[1] - a[1]), FACE * (b[0] - a[0]))); sag = lambda W, a, b: R.PP.sagittal(pos(W, a), pos(W, b))


def trig(y):                                                           # periodic line through VC equal samples, as a function of the clip frame
    c = np.fft.rfft(np.array(y, float)) / len(y); n = len(y)
    def f(t):
        a = 2 * math.pi * (t - 1) / CYC; s = c[0].real
        for h in range(1, len(c)): s += (1 if 2 * h == n else 2) * (c[h] * np.exp(1j * h * a)).real
        return float(s)
    return f


# ---------------------------------------------------------------- trunk, head, tail: values of the blocking, slopes of a smooth periodic line
LEG = {c for s in PAWS.values() for c in s["controls"].values()}; BODY = {}
for ch, ks in Q["keys"].items():
    if ch[:-1] in LEG: continue
    fs = np.array([f for f, _ in ks[:-1]], float); vs = np.array([v for _, v in ks[:-1]], float)
    if np.ptp(vs) < 1e-7: BODY[ch] = (list(fs), list(vs), [0.0] * len(fs)); continue
    a = 2 * np.pi * (fs - 1) / CYC; A = np.stack([np.ones_like(a)] + [g(h * a) for h in (1, 2, 3) for g in (np.cos, np.sin)], 1); co = np.linalg.lstsq(A, vs, rcond=None)[0]
    left = np.abs(A @ co - vs).max() / np.ptp(vs); vs2 = A @ co if left < 0.12 else vs
    if left >= 0.12: print("note: %s is not a smooth periodic line (%.0f%% off): slopes of the monotone curve" % (ch, 100 * left))
    D = np.stack([np.zeros_like(a)] + [x for h in (1, 2, 3) for x in (-h * np.sin(h * a), h * np.cos(h * a))], 1) * 2 * np.pi / CYC
    BODY[ch] = (list(fs), list(vs2), list(D @ co) if left < 0.12 else BL.slopes(list(fs), list(vs), period=CYC))
for ch, x in P.get("shift", {}).items(): BODY[ch] = (BODY[ch][0], [v + x for v in BODY[ch][1]], BODY[ch][2])


def body(t):
    d = {}
    for ch, (fs, vs, sl) in BODY.items(): d.setdefault(ch[:-1], np.zeros(3))["xyz".index(ch[-1])] = BL.curve(fs, vs, t, sl, sl, period=CYC)
    return d


# ---------------------------------------------------------------- target of the near leg along the stride
SIG = {}
for kind in ("front", "hind"):
    s = PAWS[NEAR + "_" + kind]; js = [j[2:] for j in s["joints"]]; rt = s["chain"][0][2:]; p = NEAR + "_" + kind + "."; r = lambda j: np.array(RP[NEAR + "_" + j], float); mk = lambda v, j: np.array(M[v][p + j][:2], float)
    sc = np.linalg.norm(pos(R.W0, s["joints"][1])[1:] - pos(R.W0, s["chain"][0])[1:]) / np.linalg.norm(r(js[1]) - r(rt)); V = range(V0, V0 + VC)
    m = trig(np.degrees(np.unwrap(np.radians([wrap(screen(mk(v, js[1]), mk(v, js[2])) - screen(r(js[1]), r(js[2]))) for v in V]))))
    h = trig([wrap(screen(mk(v, js[2]), mk(v, js[3])) - screen(r(js[2]), r(js[3]))) for v in V])
    d = np.array([((mk(v, js[1]) - mk(v, rt)) - (r(js[1]) - r(rt))) * [FACE, -1.0] * sc for v in V]); fz, fy = trig(d[:, 0]), trig(d[:, 1])
    t0, t1 = P["touch"][kind], P["lift"][kind]; z0 = float(np.median([fz(t0 + x) + K["speed"] * x for x in np.linspace(0.5, 0.7 * (t1 - t0), 12)]))
    SIG[kind] = dict(m=m, h=h, fz=fz, fy=fy, t0=t0, t1=t1, z0=z0)
sp = lambda x, k=4.0: 0.5 * (x + math.sqrt(x * x + k * k)); smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
turn = lambda v, deg: np.array([v[0] * math.cos(math.radians(deg)) + v[1] * math.sin(math.radians(deg)), v[1] * math.cos(math.radians(deg)) - v[0] * math.sin(math.radians(deg))])   # (y, z), + = toward the front


def hoof_line(name, c):
    """How much the line fetlock > tip turns when the coffin joint bends c degrees over a still hoof."""
    b, k, _, j = R.hoof_rest(name); v, w = turn(k - b, c) + j - k, j - b
    return wrap(math.degrees(math.atan2(v[0], v[1]) - math.atan2(w[0], w[1])))


def target(name, t):
    """Hoof tip (x, y, z), metapodial, pastern (h) and hoof angle, scapula, roll split, fraction of the swing."""
    s = PAWS[name]; g = SIG[s["kind"]]; u = (t - (0 if name[0] == NEAR else CYC / 2) - g["t0"] + 1e-6) % CYC; near = g["t0"] + u - 1e-6; st = g["t1"] - g["t0"]
    js = s["joints"]; R.evaluate({}); tip0 = R.pivot(name, "tip"); ball0, wr0 = pos(R.W0, js[2]), pos(R.W0, js[1]); full = s["swing_curl"]
    m = g["m"](near); hm = max(g["h"](near), m - 0.98 * full); line = lambda x: g["z0"] - K["speed"] * x
    early = P.get("early_roll", {}).get(s["kind"], 0.0); bump = lambda x: early * smooth((x - 0.55 * st) / (0.28 * st)) * (1 - smooth((x - 0.83 * st) / (0.17 * st)))
    flat = lambda x: -bump(x) - sp(-g["h"](g["t0"] + x), 3.0) * smooth((x - 0.55 * st) / (0.35 * st))                                  # hoof roll at the end of the stance
    fwd = P.get("root_forward", 0.0) * H; cof = s["coffin"]; b0, k0, p0, _ = R.hoof_rest(name)

    def stand(x):                                                      # pastern, hoof, bend of the coffin joint and line fetlock > tip in the stance
        if not cof: h_ = flat(x); return h_, h_, 0.0, h_
        ln, lk = g["h"](g["t0"] + x), R.LOCK.get(s["controls"]["hoof"], [[-90] * 3, [90] * 3]); hp = -bump(x) - sp(-ln, 3.0) * smooth((x - 0.7 * st) / (0.3 * st))
        c = min(lk[1][2] - 0.5, max(lk[0][2] + 0.5, R.pastern(name, ln, hp) - hp)); return hp + c, hp, c, hp + hoof_line(name, c)
    root_at = lambda x: fwd * (1 - smooth(x / (0.75 * st))) - 0.088 * H * smooth(-line(x) / (0.255 * H))                                   # the scapula follows the hoof back, early enough for the elbow
    if u <= st + 1e-5: return dict(tip=np.array([tip0[0], tip0[1], tip0[2] + line(u)]), m=m, h=stand(u)[0], hoof=stand(u)[1], root=root_at(u), air=None, tip0=tip0)
    q = (u - st) / (CYC - st); S0, S1 = stand(0), stand(st); e0 = S1[3] - max(g["h"](g["t1"]), g["m"](g["t1"]) - 0.98 * full)

    def hoof(q_, h_):                                                  # pastern and hoof in the air: the coffin joint opens after the lift and takes its landing bend before the touch
        w = smooth((q_ - 0.84) / 0.16); ln = (h_ + e0 * (1 - smooth(q_ / 0.25))) * (1 - w) + S0[3] * w; c = S1[2] * (1 - smooth(q_ / 0.25)) + S0[2] * w
        if cof: ln -= hoof_line(name, c)
        return ln + c, ln
    hh = hoof(q, hm)
    back = lambda q_: root_at(st) * (1 - smooth((q_ - 0.12) / 0.6)) + fwd * smooth((q_ - 0.45) / 0.55); rt = back(q); B = body(t); b = s["chain"][0]

    def raw(tt, mm, hd, root):                                         # hoof tip the marks ask for, with the wrist inside the reach of the leg
        n = g["t0"] + (tt - (0 if name[0] == NEAR else CYC / 2) - g["t0"]) % CYC; c = dict(body(tt)); W = R.evaluate(c); sh = pos(W, b).copy(); goal = (sh - pos(R.W0, b) + wr0)[1:] + [g["fy"](n), g["fz"](n)]
        if "root" in s["controls"]: c[s["controls"]["root"]] = np.array([0, 0, root]); sh = pos(R.evaluate(c), b).copy()
        L = [np.linalg.norm(pos(R.W0, s["chain"][i]) - pos(R.W0, s["chain"][i + 1])) for i in (0, 1)]; top = math.sqrt(L[0] ** 2 + L[1] ** 2 - 2 * L[0] * L[1] * math.cos(math.radians(168.0)))
        v = goal - sh[1:]; dist = np.linalg.norm(v); top = math.sqrt(top ** 2 - (wr0[0] - sh[0]) ** 2); goal = sh[1:] + v / dist * (top - sp(top - dist, 0.012))
        return goal + turn((ball0 - wr0)[1:], mm) + turn(k0 - b0, hd[0]) + turn(p0 - k0, hd[1])
    off = (0 if name[0] == NEAR else CYC / 2); a_, b_ = off + g["t1"], off + g["t0"] + CYC; A = CYC - st
    e_a = np.array([tip0[1], tip0[2] + line(st)]) - raw(a_, g["m"](g["t1"]), S1, root_at(st)); e_b = np.array([tip0[1], tip0[2] + line(0)]) - raw(b_, g["m"](g["t0"]), S0, root_at(0))

    def air(q_):                                                       # path of the tip the marks ask for, joined to the floor line at both ends
        n = g["t1"] + q_ * A; mm = g["m"](n); return raw(off + n, mm, hoof(q_, max(g["h"](n), mm - 0.98 * full)), back(q_)) + e_a * (1 - smooth(q_ / 0.6)) + e_b * smooth((q_ - 0.4) / 0.6)
    qa, qb = [w / A for w in P.get("floor_blend", [1.5, 2.5])]; ground = lambda vy: np.array([vy, -K["speed"]])           # frames blended after the lift and before the touch

    def herm(u_, w, p0, v0, p1, v1): return (2 * u_ ** 3 - 3 * u_ ** 2 + 1) * p0 + (u_ ** 3 - 2 * u_ ** 2 + u_) * w * v0 + (3 * u_ ** 2 - 2 * u_ ** 3) * p1 + (u_ ** 3 - u_ ** 2) * w * v1
    slope = lambda q_: (air(q_ + 0.02) - air(q_ - 0.02)) / (0.04 * A)
    if q < qa: x = herm(q / qa, qa * A, np.array([tip0[1], tip0[2] + line(st)]), ground(P.get("lift_speed", 0.010 * H)), air(qa), slope(qa))
    elif q > 1 - qb: x = herm((q - 1 + qb) / qb, qb * A, air(1 - qb), slope(1 - qb), np.array([tip0[1], tip0[2] + line(0)]), ground(-P.get("touch_speed", 0.010 * H)))      # meets the floor slowly, already moving with it
    else: x = air(q)
    return dict(tip=np.array([tip0[0], x[0], x[1]]), m=m, h=hh[0], hoof=hh[1], root=rt, air=q, tip0=tip0)


def solve(name, t, guess, lift=0.0):
    s = PAWS[name]; c = s["controls"]; js = s["joints"]; T = target(name, t); q = T["air"]; m, h, hp = T["m"], T["h"], T["hoof"]; full = s["swing_curl"]; cof = s["coffin"]
    u = 1.0 if q is None else (1 - smooth(q / 0.45)) + smooth((q - 0.6) / 0.4); keep = sp(-m) * (1 - math.exp(-max(0.0, -hp) / 12.0)) * (u if q is None or q < 0.5 else 0.0)
    pv = dict(heel=max(-44.0, -sp(m) * u), tip=min(keep, 59.0)); pv["ball"] = max(0.0, min(29.0, sp(-m) * u - (pv["tip"] if q is None or q < 0.5 else 0.0)))
    req = TEST[name + " mid_swing"]["request"]; tz, pz = req.get(c["toes"], [0, 0, 0]), req.get(c["paw_r"], [0, 0, 0]); B = body(t); want = T["tip"] + [0, lift, 0]
    if "root" in c: B[c["root"]] = np.array([0, 0, T["root"]])

    def parms(x):
        sh = 0.0 if q is None else smooth((x[4] - 25) / max(1.0, full - 25)); return {c["paw_t"]: np.array(x[:3]) / 1000, c["paw_r"]: np.array([x[3], pz[1] * sh, pz[2] * sh]), c["toes"]: np.array([x[4], tz[1] * sh, tz[2] * sh]),
                                                          c["heel"]: np.array([pv["heel"], 0, 0]), c["ball"]: np.array([pv["ball"], 0, 0]), c["tip"]: np.array([pv["tip"], 0, 0]), **({c["root"]: B[c["root"]]} if "root" in c else {}), **({c["hoof"]: np.array([0, 0, x[5]])} if cof else {})}

    def ev(x):
        W = R.evaluate({**B, **parms(x)}); p = R.pivot(name, "tip"); return [p[0] * 1000, p[1] * 1000, p[2] * 1000, wrap(sag(W, js[1], js[2]) - sag(R.W0, js[1], js[2])), wrap(sag(W, js[2], cof or js[3]) - sag(R.W0, js[2], cof or js[3]))] + ([wrap(sag(W, cof, js[3]) - sag(R.W0, cof, js[3]))] if cof else [])
    if guess is None: guess = [0, 0, (T["tip"][2] - T["tip0"][2]) * 1000, 0, 0] + ([0] if cof else [])
    x0 = list(guess); x0[3] = -m - pv["heel"] - pv["ball"] - pv["tip"]; x0[4] = m - h + pv["ball"]; goal = [want[0] * 1000, want[1] * 1000, want[2] * 1000, m, h] + ([hp] if cof else [])
    if cof: x0[5] = h - hp
    y = ev(x0); x0[:3] = [x0[i] + goal[i] - y[i] for i in range(3)]
    x, left, ok = BL.solve(ev, x0, goal, limits=[(-200, 200), (-600, 900), (-1300, 1300), (-120, 120), (-29, 100)] + ([(-60, 60)] if cof else []), probe=0.5, tol=0.01)
    return parms(x), list(x), left, q, T, B


out = {ch: {"f": list(v[0]), "v": list(v[1]), "in": list(v[2]), "out": list(v[2])} for ch, v in BODY.items()}; worst = (0, ""); log = []
for name, s in PAWS.items():
    g = SIG[s["kind"]]; off = 0 if name[0] == NEAR else CYC // 2; fl = lambda f: (f - 1 + off) % CYC + 1
    cont = [g["t0"] + i for i in range(int(g["t1"] - g["t0"]) + 1)]; order = cont + sorted(((f - g["t1"]) % CYC + g["t1"]) for f in P["swing"][s["kind"]]); guess = None; rows = []
    for f in order:
        T = {}; lift = 0.0; first, last = f == cont[0], f == cont[-1]
        for tries in range(3):                                         # skin of the hoof over the floor in the air
            px, guess2, left, q, tg, B = solve(name, f + off, guess, lift)
            if q is None or first or last: break
            low = float(R.skin(R.evaluate({**B, **px}))[0][s["sole"], 1].min()); need = 0.006 * H * math.sin(math.pi * min(1.0, max(0.1, q)))
            if low >= need - 1e-4: break
            lift += need - low
        guess = guess2; worst = max(worst, (left, "%s %g" % (name, f + off))); d = {}
        for side, e in (("in", -DT), ("out", DT)):
            pe = solve(name, f + off + e, guess, lift)[0]; d[side] = {k: (np.array(pe[k]) - px[k]) / e for k in px}
        if not (first or last): mid = {k: 0.5 * (d["in"][k] + d["out"][k]) for k in px}; d = {"in": mid, "out": mid}
        rows.append((fl(f), px, d["in"], d["out"])); log.append((fl(f), name, round(left, 2), None if q is None else round(q, 2), round(lift * 1000, 1)))
    rows.sort(key=lambda r: r[0]); n = len(rows)
    for i, r in enumerate(rows):                                       # the pivots stop at 0: no overshoot past the floor side
        gaps = {"in": (r[0] - rows[i - 1][0]) % CYC, "out": (rows[(i + 1) % n][0] - r[0]) % CYC}
        for k in ("heel", "ball", "tip"):
            c = s["controls"][k]
            for side, dd in (("in", r[2]), ("out", r[3])): dd[c] = np.clip(dd[c], -3 * abs(r[1][c]) / gaps[side], 3 * abs(r[1][c]) / gaps[side])
    for ctl in rows[0][1]:
        for i, ax in enumerate("xyz"): out[ctl + ax] = {"f": [r[0] for r in rows], "v": [float(r[1][ctl][i]) for r in rows], "in": [float(r[2][ctl][i]) for r in rows], "out": [float(r[3][ctl][i]) for r in rows]}
keys, slopes = {}, {}
for ch, o in out.items():
    keys[ch] = [[int(f), round(v, 6)] for f, v in zip(o["f"], o["v"])]; sl = [[round(a, 6), round(b, 6)] for a, b in zip(o["in"], o["out"])]
    if keys[ch][0][0] != 1: v = BL.curve(o["f"], o["v"], 1, o["in"], o["out"], period=CYC); e = 1e-3; dv = (BL.curve(o["f"], o["v"], 1 + e, o["in"], o["out"], period=CYC) - v) / e; keys[ch].insert(0, [1, round(v, 6)]); sl.insert(0, [round(dv, 6)] * 2)
    keys[ch].append([1 + CYC, keys[ch][0][1]]); sl.append(sl[0]); slopes[ch] = sl
info = {}
for f in range(1, CYC + 1):                                            # phase of each paw, for clip_check.py and the sheets
    info[str(f)] = {"paws": {}}
    for name, s in PAWS.items():
        e = K["events"][s["kind"]]; v = V0 + int(round((f - 1) * VC / CYC + (0 if name[0] == NEAR else VC / 2))) % VC; g = SIG[s["kind"]]; u = (v - g["t0"]) % VC; st = g["t1"] - g["t0"]; hu, to = (e["heel_up"] - e["touch"]) % VC, (e["tip_off"] - e["touch"]) % VC
        ph = ("touch" if u < 1 else "settle" if u < 0.3 * hu else "stance" if u < hu else "heel_up" if u < to else "tip_off") if u <= st else ("landing" if (u - st) / (VC - st) > 0.8 else "mid_swing")
        info[str(f)]["paws"][name] = {"video": v, "phase": ph, "pivot": None if u > st else "tip" if ph in ("tip_off", "heel_up") else "heel"}
frames = list(range(1, CYC + 2)); json.dump({"info": info, "review_frames": [k[0] for k in Q["keys"][next(iter(Q["keys"]))]][:-1], "clip": os.path.abspath(sys.argv[1]), "frames": frames, "cycle": CYC, "speed": K["speed"], "keys": keys, "slopes": slopes, "solve": log}, open(sys.argv[3], "w"), indent=1, default=float)
bad = [x for x in log if x[2] > 0.5 or x[4] > 0]; print("not exact or raised from the floor:", bad); print("polish: %d channels, worst solve %.2f at %s -> %s; %.0f s" % (len(keys), worst[0], worst[1], sys.argv[3], time.time() - T0)); sys.stdout.flush(); hou.exit(0, suppress_save_prompt=True)
