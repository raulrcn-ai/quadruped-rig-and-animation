"""The rig checked in one go (Houdini 22, APEX; hython). Under a minute; the scene is only read.

    hython rig_check.py <paw_test.json> [--hip rig.hip] [--only rest,skeleton,channels,mirror,sweep,switches,limits,skin] [--json report.json]

One line per item, PASS or FAIL, then what failed. After a fix, `--only` repeats what the fix touches (table in
references/houdini/rig-build.md). A full run also writes, next to the config, rig_contract.json and rig_handoff.md: what every
channel moves, measured, and the sign the right side needs. The paws have their own test (paw_phase_test.py): run both at once.
In the skin, only two things fail: points without weight, and a part (tail and ear after their first bone, leg below the elbow and the knee) whose skin
follows another part. The rest of its numbers are a report.
"""
import argparse
import json
import os
import re
import sys
import time

import hou
import apex
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R          # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--hip"); ap.add_argument("--only", default=""); ap.add_argument("--json")
A = ap.parse_args(); ALL = "rest skeleton channels mirror sweep switches limits skin".split(); ONLY = [x for x in A.only.split(",") if x] or ALL
if set(ONLY) - set(ALL): sys.exit("unknown item: %s (choose from %s)" % (sorted(set(ONLY) - set(ALL)), ", ".join(ALL)))
t0 = time.time(); R.load(A.config, A.hip); H, W0 = R.H, R.W0; RES = {}
TOL = 0.3 * H                                    # mm: 0.12 mm on an animal 0.40 m high (a component out of place gives 0.3 mm and more)
JN = list(R.JOINTS); MIR = np.array([-1.0, 1, 1])


PAR = {}
for pr in R.part["Base.skel"].getEmbeddedGeometry().prims():
    v = [q.point().attribValue("name") for q in pr.vertices()]; PAR.update({b: a for a, b in zip(v, v[1:])})
def parent_of(j): return PAR.get(j)
def stack(W): return np.stack([W[j] for j in JN])
def turn(a, b):                                   # angle between rotations, degrees; (n,4,4) stacks
    q = np.einsum("nij,nij->n", a[:, :3, :3], b[:, :3, :3]) / np.maximum(np.linalg.norm(a[:, 0, :3], axis=1) * np.linalg.norm(b[:, 0, :3], axis=1), 1e-12)
    return np.degrees(np.arccos(np.clip((q - 1) / 2, -1, 1)))
def rotvec(a, b):                                 # small description of the rotation a -> b, world axes
    D = np.einsum("nji,njk->nik", a[:, :3, :3], b[:, :3, :3]); return np.stack([D[:, 1, 2] - D[:, 2, 1], D[:, 2, 0] - D[:, 0, 2], D[:, 0, 1] - D[:, 1, 0]], 1) / 2
def done(item, fails, text, notes=()):
    RES[item] = {"pass": not fails, "fails": fails, "text": text, "notes": list(notes)}
    print("%s %-9s %s" % ("PASS" if not fails else "FAIL", item, text), flush=True)
    for x in fails[:12]: print("       - " + x)
    if len(fails) > 12: print("       - and %d more (in the json)" % (len(fails) - 12))
    for x in list(notes)[:6]: print("       note: " + x)


# ---------------------------------------------------------------- the controls, as the scene gives them to the animator
from apex.scene_2 import Scene                    # noqa: E402
from apex.control_2 import TransformControl       # noqa: E402
import apex.stateutils_2 as asu                   # noqa: E402

SCENE = R.C.get("scene_node") or R.C["rig_node"].rsplit("/", 1)[0] + "/scene"
RIG = [d for d in ["/scene.char/Base.rig"]][0]


class State:
    """What the native switch callback needs from the viewer state (setControlXforms as in apexanimate.py)."""
    def __init__(self):
        self.scene = Scene(); self.scene.loadFromGeometry(hou.node(SCENE).geometry()); self.scene.addRigToEvaluation(RIG)
        self.scene.control_manager.addControlsFromRig(self.scene, RIG); self.control_manager = self.scene.control_manager; self.primary_control = None
        self.scene.updateEvaluationParms(1.0); self.zero = self.parms()
    def _selectControls(self, *a, **k): pass
    def updateControls(self, trs, controls, update_channel_widget=True):
        for rp, new in trs.items(): self.scene.getData(rp + "/graph_parms").update(new)
        self.scene.updateEvaluationParms(1.0)
    def setControlXforms(self, mapping, use_t=True, use_r=True, use_s=True, smooth_rotate=False):
        g = apex.Registry().getSubGraph("rig::ControlRigExtract"); d = apex.Dict(); d["graph"] = self.scene.getData(RIG).graph.freeze()
        ip = self.scene.getData(RIG + "/graph_parms"); inv = ip.freeze(); cm = self.control_manager
        cur = [c for c in mapping.keys() if isinstance(cm.controls[c], TransformControl)]
        for c in cur: inv[cm.controls[c].name] = mapping[c]
        d["pattern"] = "".join(cm.controls[c].name + " " for c in cur); g.setParms(d)
        ig = g.evaluateOutput("output:modgraph"); ig.compileProgram(); ig.setParms(inv)
        for c in cur:
            k = cm.controls[c]
            if use_t and k.t_parm: ip[k.t_parm] = ig.evaluateOutput("trs_output:" + k.t_parm)
            if use_r and k.r_parm:
                v = ig.evaluateOutput("trs_output:" + k.r_parm); ip[k.r_parm] = v.smoothRotation(ip[k.r_parm], cm.getControlData(c).rordString()) if smooth_rotate else v
            if use_s and k.s_parm: ip[k.s_parm] = ig.evaluateOutput("trs_output:" + k.s_parm)
        self.scene.updateEvaluationParms(1.0)
    def parms(self):
        gp = self.scene.getData(RIG + "/graph_parms"); return {k: gp[k] for k in gp.keys() if isinstance(gp[k], (hou.Vector3, float, int, bool))}
    def set(self, values):
        d = apex.Dict()
        for k, v in values.items(): d[k] = hou.Vector3(v) if isinstance(v, (tuple, list)) else v
        self.updateControls({RIG: d}, [])
    def click(self, c): self.primary_control = RIG + "/" + c; asu.spaceSwitchControlAction(self, False)


ST = State(); CTL = {}; gp0 = ST.zero; node_of = {R.G.nodeName(n): n for n in R.G.allNodes()}


def hidden(n):
    q = R.G.getNodeProperties(node_of[n]) if n in node_of else {}
    return "control" in q.keys() and "shapeoverride" in q["control"].keys() and q["control"]["shapeoverride"] == "none"


for path, c in sorted(ST.control_manager.controls.items()):
    n = path.rpartition("/")[2]
    if isinstance(c, TransformControl):
        ch = {k: getattr(c, k + "_parm") for k in "trs" if getattr(c, k + "_parm") and getattr(c, k + "_parm") in gp0}
        if not ch: continue
        lim = {}
        for k in "tr":
            if k in ch and getattr(c, k + "_use_min_lock", False): lim[ch[k]] = [list(getattr(c, k + "_min_lock")), list(getattr(c, k + "_max_lock"))]
        internal = bool(re.search(r"(_sw(match|src|proxy|frame)|proxy|_config_main)$", n))
        CTL[n] = dict(ch=ch, limits=lim, rord=ST.control_manager.getControlData(path).rordString(), hidden=hidden(n), internal=internal, abstract=False)
    elif getattr(c, "x_parm", None) in gp0:
        CTL[n] = dict(ch={"x": c.x_parm}, limits={}, rord="-", hidden=hidden(n), internal=False, abstract=True)
VIS = {n: c for n, c in CTL.items() if not (c["hidden"] or c["internal"] or c["abstract"])}
BLEND = sorted(k for k in gp0 if k.endswith("_ikfk_x")); LIMB = {}   # limb name -> its FK controls
FKMODE = {k: 1.0 for k in BLEND}
isfk = lambda n: n.endswith("_fk")
R.evaluate(dict(FKMODE)); WF = R.evaluate(dict(FKMODE)); R.evaluate({k: 0.0 for k in BLEND}); W0 = R.evaluate({k: 0.0 for k in BLEND})
S0, SF = stack(W0), stack(WF)


def pose(p, fk=False):
    d = {k: (1.0 if fk else 0.0) for k in BLEND}; d.update(p); return stack(R.evaluate(d))


def amount(parm, kind, k, lim):                   # a value the animator can really give; 0 when the axis is locked
    d = 20.0 if kind == "r" else 0.025 * H
    if parm in lim:
        lo, hi = lim[parm][0][k], lim[parm][1][k]
        if hi - lo < 1e-6: return 0.0
        return min(d, hi) if hi >= min(d, -lo) else max(-d, lo)
    return d


# ---------------------------------------------------------------- 1. rest and 2. skeleton
if "rest" in ONLY:
    rest = {p.attribValue("name"): (np.array(p.position()), np.array(p.attribValue("transform")).reshape(3, 3)) for p in R.part["Base.skel"].getEmbeddedGeometry().points()}
    P = np.array([rest[j][0] for j in JN]); M = np.zeros((len(JN), 4, 4)); M[:, :3, :3] = [rest[j][1] for j in JN]; f, w = [], 0
    for tag, S in (("IK", S0), ("FK", SF)):
        d = np.linalg.norm(S[:, 3, :3] - P, axis=1) * 1000; a = turn(S, M); w = max(w, d.max())
        f += ["%s mode: %s %.3f mm, %.2f deg off the rest skeleton" % (tag, JN[i], d[i], a[i]) for i in np.where((d > TOL) | (a > 0.2))[0]]
    done("rest", f, "controls at zero, IK and FK: worst joint %.4f mm (limits %.2f mm, 0.2 deg)" % (w, TOL))

if "skeleton" in ONLY:
    par = {}; f, notes = [], []
    for pr in R.part["Base.skel"].getEmbeddedGeometry().prims():
        v = [q.point().attribValue("name") for q in pr.vertices()]; par[v[1]] = v[0]
    kids = {}
    for c, p in par.items(): kids.setdefault(p, []).append(c)
    X = {j: W0[j][:3, :3] / np.linalg.norm(W0[j][:3, :3], axis=1, keepdims=True) for j in JN}; pos = {j: W0[j][3, :3] for j in JN}
    for j, ks in kids.items():
        if j == "root" or not par.get(j): continue
        sg = -1 if j.startswith("R_") else 1; best = max(float(X[j][0] @ ((pos[k] - pos[j]) / np.linalg.norm(pos[k] - pos[j]))) * sg for k in ks)
        if best < 0.999: f.append("%s: X does not aim at a child (%.3f)" % (j, best))
    chains = [["pelvis", "tail0"], ["pelvis", "spine1", "spine2", "spine3", "chest", "neck1", "neck2", "head"], sorted([j for j in JN if re.match(r"tail\d+$", j)], key=lambda s: int(s[4:])),
              ["chest", "L_scapula"], ["pelvis", "L_hip"]] + [[s + x for x in q] for s in ("L_", "R_") for q in (["scapula", "shoulder", "elbow", "carpus", "frontball"], ["hip", "knee", "hock", "hindball"])]
    for q in chains:
        q = [j for j in q if j in X]
        for a, b in zip(q, q[1:]):
            if X[a][2] @ X[b][2] <= 0: f.append("%s -> %s: bend axis turns to the other side of the chain" % (a, b))
    for j in JN:
        if j.startswith("L_"):
            k = "R_" + j[2:]; d = np.linalg.norm(pos[j] * MIR - pos[k]) * 1000
            if d > TOL: f.append("%s / %s: positions %.3f mm off the mirror" % (j, k, d))
            if np.abs(-(X[j] * MIR) - X[k]).max() > 1e-3: f.append("%s / %s: axes are not the behaviour mirror" % (j, k))
    deep = [j for j in JN if j != "root" and not j.endswith("_end") and not j.endswith("toe")]
    out = R.inside(W0, R.P0, deep); f += ["%s is outside the skin" % j for j in out if j != "jaw"]
    if "jaw" in out: notes.append("jaw is in the mouth opening (normal with a modelled mouth): check it in the close-up")
    rng = np.random.default_rng(0); a, b, c = (R.P0[R.TRI[:, i]] for i in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = rng.choice(len(a), 60000, p=ar / ar.sum()); u, v = np.sort(rng.random((2, len(i))), axis=0)
    Q = a[i] * u[:, None] + b[i] * (v - u)[:, None] + c[i] * (1 - v)[:, None]; clear = {j: np.linalg.norm(Q - pos[j], axis=1).min() / H for j in deep}
    notes += ["%s only %.1f mm under the skin: look at it in the close-up" % (j, clear[j] * H * 1000) for j in sorted(clear, key=clear.get) if clear[j] < 0.0125 and "ear" not in j]
    for q in chains:                              # slack of the legs: a straight leg cannot let the body rise
        if len(q) >= 4 and q[0][:2] in ("L_", "R_") and all(j in pos for j in q):
            k = q[1:] if "scapula" in q[0] else q; ratio = sum(np.linalg.norm(pos[b] - pos[a]) for a, b in zip(k, k[1:])) / np.linalg.norm(pos[k[-1]] - pos[k[0]])
            if ratio < 1.10: notes.append("%s leg almost straight (bend ratio %.2f): the body can hardly rise" % (k[0], ratio))
    done("skeleton", f, "aim, chain direction, L/R mirror, %d joints inside the skin" % len(deep), notes)

# ---------------------------------------------------------------- 3. channels, 4. mirror
MOVE = {}                                         # (control, parm, axis) -> what it moves
if "channels" in ONLY or "mirror" in ONLY:
    for n, c in VIS.items():
        base = SF if isfk(n) else S0
        for kind in "tr":
            if kind not in c["ch"]: continue
            parm = c["ch"][kind]
            for k in range(3):
                q = amount(parm, kind, k, c["limits"])
                if not q: continue
                v = [0.0] * 3; v[k] = q; S = pose({parm: tuple(v)}, isfk(n)); d = S[:, 3, :3] - base[:, 3, :3]; MOVE[(n, parm, k)] = dict(v=q, d=d, mm=np.linalg.norm(d, axis=1) * 1000, deg=turn(base, S), rv=rotvec(base, S), kind=kind)
if "channels" in ONLY:
    f, notes = [], []; low = 0.0002 * H * 1000    # mm for 0.025 H of translation
    for (n, parm, k), m in MOVE.items():
        if m["mm"].max() < low and m["deg"].max() < 0.1: (notes if "Polevec" in n else f).append("%s %s moves nothing" % (parm, "xyz"[k]))
    for (n, parm, k), m in MOVE.items():
        for k2 in range(k + 1, 3):
            o = MOVE.get((n, parm, k2))
            if not o or "Polevec" in n: continue
            a, b = (np.concatenate([(q["d"] / H).ravel(), q["rv"].ravel()]) for q in (m, o)); q = abs(a @ b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12)
            if q > 0.995 and min(m["mm"].max(), o["mm"].max()) > low: f.append("%s: %s and %s make the same movement" % (parm, "xyz"[k], "xyz"[k2]))
    done("channels", f, "%d channels of %d visible controls: each moves something, and its own thing" % (len(MOVE), len(VIS)), notes)
SIGN = {}
if "mirror" in ONLY:
    f, worst = [], 0.0; L = [i for i, j in enumerate(JN) if j.startswith("L_")]; Rr = [JN.index("R_" + JN[i][2:]) for i in L]
    off = lambda S: float(np.linalg.norm(S[L, 3, :3] * MIR - S[Rr, 3, :3], axis=1).max()) * 1000
    for (n, parm, k), m in MOVE.items():
        if not n.startswith("L_"): continue
        n2 = "R_" + n[2:]; pair = n2.replace("TiltA", "TiltX").replace("TiltB", "TiltA").replace("TiltX", "TiltB")
        if pair not in VIS: f.append("%s has no control on the right side" % n); continue
        q = VIS[pair]["ch"][m["kind"]]; v = [0.0] * 3; v[k] = m["v"]; best = (1e9, 0)
        for s in (1, -1):
            u = [0.0] * 3; u[k] = s * m["v"]; best = min(best, (off(pose({parm: tuple(v), q: tuple(u)}, isfk(n))), s))
        SIGN[(parm, k)] = (q, best[1]); worst = max(worst, best[0])
        if best[0] > TOL: f.append("%s %s: right side %.3f mm off the mirror" % (parm, "xyz"[k], best[0]))
    done("mirror", f, "the mirrored request gives the mirrored pose: worst %.4f mm (limit %.2f)" % (worst, TOL))

# ---------------------------------------------------------------- 5. no jumps
if "sweep" in ONLY:
    f, worst = [], (0, ""); N = 24
    for n, c in VIS.items():
        if not (n.endswith("Ankle_ik") or n.endswith("Polevec_ik") or n.endswith("frontlegRoot_ik") or n == "C_cog_ctrl"): continue
        for kind, top in (("t", 0.15 * H if "Ankle" in n else 0.06 * H), ("r", 30.0)):
            if kind not in c["ch"]: continue
            for k in range(3):
                SS = []
                for x in np.linspace(-top, top, 2 * N + 1): v = [0.0] * 3; v[k] = x; SS.append(pose({c["ch"][kind]: tuple(v)}))
                st = np.array([turn(a, b) for a, b in zip(SS, SS[1:])]); med = np.median(st, axis=0); i, j = np.unravel_index(st.argmax(), st.shape)
                if st[i, j] > worst[0]: worst = (float(st[i, j]), "%s, %s %s" % (JN[j], c["ch"][kind], "xyz"[k]))
                for i, j in zip(*np.where((st > 15) & (st > 6 * np.maximum(med, 0.2)))): f.append("%s jumps %.0f deg in one step of %s %s" % (JN[j], st[i, j], c["ch"][kind], "xyz"[k]))
    done("sweep", sorted(set(f)), "paws, poles, shoulders and center: largest step %.1f deg (%s)" % worst)

# ---------------------------------------------------------------- 6. switches, by the native callback
if "switches" in ONLY:
    f, worst = [], [0.0, 0.0]
    def run(p): return stack(R.evaluate({k: (tuple(v) if isinstance(v, hou.Vector3) else float(v)) for k, v in p.items() if k in R.PARMS or k.endswith(("_t", "_r", "_s", "_x"))}))
    for bl in BLEND:
        leg = bl[:-len("_ikfk_x")]; sw = leg + "_config_ikfk_switch"
        if sw not in node_of: f.append("%s has a blend but no switch control" % leg); continue
        paw = [s for s in R.PAWS.values() if s["controls"]["paw_t"].startswith(leg[:2]) and (leg.endswith("frontleg") == (s["kind"] == "front"))]
        if not paw: continue
        c = paw[0]["controls"]; sg = paw[0]["sg"]; mid, low_ = paw[0]["joints"][0] + "_fk_r", paw[0]["joints"][1] + "_fk_r"; ST.set(dict(ST.zero))
        ST.set({c["paw_t"]: (sg * 0.025 * H, 0.075 * H, 0.1 * H), c["paw_r"]: (10.0, 15.0, -20.0), c["ball"]: (15.0, 0.0, 0.0), "C_cog_ctrl_t": (0.0, -0.0375 * H, 0.05 * H), "C_cog_ctrl_r": (5.0, 8.0, 0.0), leg + "Polevec_ik_t": (sg * 0.05 * H, 0.0, 0.0)})
        a = run(ST.parms()); ST.click(sw); p = ST.parms(); b = run(p); blend1 = p[bl]
        ST.set({mid: tuple(p[mid] + hou.Vector3(0, 0, 15)), low_: tuple(p[low_] + hou.Vector3(0, 0, -12))}); d = run(ST.parms()); ST.click(sw); p = ST.parms(); e = run(p)
        if blend1 == p[bl]: f.append("%s: the click does not change the blend" % leg)
        for way, x, y in (("IK to FK", a, b), ("FK to IK", d, e)):
            mm, dg = float(np.linalg.norm(x[:, 3, :3] - y[:, 3, :3], axis=1).max()) * 1000, float(turn(x, y).max()); worst = [max(worst[0], mm), max(worst[1], dg)]
            if mm > TOL or dg > 0.2: f.append("%s %s: the pose moves %.2f mm, %.2f deg" % (leg, way, mm, dg))
        ST.set(dict(ST.zero)); ST.set({c["paw_t"]: (0.0, 0.1 * H, 0.1 * H), c["toes"]: (30.0, 0.0, 0.0)}); ST.click(sw); p = ST.parms()      # a plain swing pose; X and Y only: Z is the table's own flexion row
        over = ["%s%s %.0f" % (k, "xyz"[i], p[k][i]) for k, (lo, hi) in R.LOCK.items() if k.startswith(tuple(j + "_fk" for j in paw[0]["chain"])) and k in p for i in range(2) if p[k][i] < lo[i] - 0.5 or p[k][i] > hi[i] + 0.5]
        if over: f.append("%s: in a plain swing the switched pose is beyond the lock of %s and would be cut" % (leg, ", ".join(over)))
    done("switches", f, "%d limbs, both ways, from a rotated pose: %.4f mm, %.3f deg (limits %.2f, 0.2)" % (len(BLEND), *worst, TOL))

# ---------------------------------------------------------------- 7. limits
if "limits" in ONLY:
    f = []; tb = json.load(open(R.path(R.C["range_table"]), encoding="utf-8")); want = {}
    legj = ("scapula", "shoulder", "elbow", "carpus", "frontball", "hip", "knee", "hock", "hindball")
    for j in tb["control_limits"]:
        for jj in ((j, "R_" + j[2:]) if j.startswith("L_") else (j,)): want[jj + "_fk" if jj[2:] in legj else jj] = tb["control_limits"][j]
    want.update({k: v for k, v in tb.get("control_limits_trunk", {}).items() if k[0] != "_"}); feet = tb.get("reverse_foot_limits", {})
    for k, v in feet.items():
        if isinstance(v, dict): want.update({s + k[2:]: v for s in ("L_", "R_")} if k.startswith("S_") else {k: v})
    n = 0
    for c, v in want.items():
        if c not in CTL: continue                 # a vertebra has no control of its own: its limit is on the trunk control
        n += 1; lim = CTL[c]["limits"].get(c + "_r")
        if not lim: f.append("%s has a row in the table and no lock" % c); continue
        a, b = (sorted(abs(x) for x in q) for q in ([e for x in "XYZ" for e in v[x]], lim[0] + lim[1]))      # sorted: a control on world axes has the same limits on other letters
        if max(abs(x - y) for x, y in zip(a, b)) > 0.05: f.append("%s: lock %s, table %s" % (c, lim, [v[x] for x in "XYZ"]))
    for s in R.PAWS.values():
        for k in ("heel", "ball", "tip", "toes"):
            if s["controls"][k] not in R.LOCK: f.append("%s has no lock: it can push the paw into the floor" % s["controls"][k])
    est = sum("ESTIMATED" in m.get("source", "") for c in tb["joints"].values() for m in c["motions"].values())
    done("limits", f, "%d locks equal to the range table (%d of its rows ESTIMATED)" % (n, est))

# ---------------------------------------------------------------- 8. skin: two failures, the rest reported
if "skin" in ONLY:
    T = R.TRI; n0 = np.cross(R.P0[T[:, 1]] - R.P0[T[:, 0]], R.P0[T[:, 2]] - R.P0[T[:, 0]]); a0 = np.linalg.norm(n0, axis=1); big = a0 > 0.05 * np.median(a0); own = R.Wt[T].mean(1).argmax(1)
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0); l0 = np.linalg.norm(R.P0[E[:, 0]] - R.P0[E[:, 1]], axis=1); ok = l0 > 0.3 * np.median(l0)
    vol = lambda P: float(np.einsum("ij,ij->", P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])) / 6); v0 = vol(R.P0); rows = []
    P_ = {}
    for nm, s in R.PAWS.items():
        for lb, z, y in (("forward", 0.35, 0.05), ("back", -0.35, 0.05), ("lifted", 0.0, 0.25)): P_["%s %s" % (nm, lb)] = {s["controls"]["paw_t"]: (0, y * H, z * H)}
    for lb, d in {"neck to the side": {"C_neckRoot_ctrl_r": (0, 30, 0), "C_neckMid_ctrl_r": (0, 20, 0)}, "neck down": {"C_neckRoot_ctrl_r": (0, 0, 30)}, "mouth open": {"jaw_r": (0, 0, 15)},
                  "spine bent": {"C_pelvis_ctrl_r": (15, 0, 0), "C_chest_ctrl_r": (-15, 0, 0)}, "tail raised": {"tail0_r": (0, 0, 30), "tail1_r": (0, 0, 20)}}.items():
        if all(k in gp0 for k in d): P_[lb] = d
    allp = {k: (0, 0, 0) for d in P_.values() for k in d}
    for lb, d in P_.items():
        W = R.evaluate({**{k: 0.0 for k in BLEND}, **allp, **d}); Pm, M = R.skin(W); n1 = np.cross(Pm[T[:, 1]] - Pm[T[:, 0]], Pm[T[:, 2]] - Pm[T[:, 0]]); nr = np.einsum("ni,nij->nj", n0, M[own][:, :3, :3])
        cosine = np.einsum("ij,ij->i", nr, n1) / np.maximum(a0 * np.linalg.norm(n1, axis=1), 1e-20); st = np.linalg.norm(Pm[E[:, 0]] - Pm[E[:, 1]], axis=1)[ok] / l0[ok]
        rows.append(dict(pose=lb, flipped=int((big & (cosine < -0.2)).sum()), stretched=int((st > 1.6).sum()), longest=round(float(st.max()), 2), volume_pct=round(100 * (vol(Pm) / v0 - 1), 1)))
    empty = int((np.array([sum(w for w in p.attribValue("boneCapture_data") if w > 0) for p in R.ug.points()]) < 1e-6).sum())
    top = sorted(rows, key=lambda r: -(r["flipped"] * 5 + r["stretched"]))[:4]
    # whose skin is it: the ring around the middle of each bone, against the joints of its own part
    seg = [(j, k) for part in ([q for q in JN if q.startswith("tail")][1:], *[[s + q for q in w.split()] for s in ("L_", "R_") for w in ("elbow carpus frontball", "knee hock hindball", "ear2 ear3")]) for j, k in zip(part, part[1:]) if j in W0 and k in W0]
    fam = lambda j: "tail" if j.startswith("tail") else j[:2] + ("ear" if "ear" in j else "front" if j[2:] in ("scapula", "shoulder", "elbow", "carpus", "frontball", "fronttoe") else "hind" if j[2:] in ("hip", "knee", "hock", "hindball", "hindtoe") else j)
    vn = np.zeros_like(R.P0)
    for k in range(3): np.add.at(vn, T[:, k], n0)
    vn *= np.sign(v0); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); JQ = {j: np.array(R.pos(W0, j)) for j in JN}; bones = [(a, b) for a in JN for b in JN if parent_of(b) == a]
    dist = []
    for a, b in bones:
        ab = JQ[b] - JQ[a]; q = np.clip((R.P0 - JQ[a]) @ ab / max(ab @ ab, 1e-12), 0, 1); dist.append(np.linalg.norm(R.P0 - JQ[a] - q[:, None] * ab, axis=1))
    near = np.argmin(dist, axis=0); alien = []
    for a, b in seg:
        i = bones.index((a, b)) if (a, b) in bones else -1; ab = JQ[b] - JQ[a]; q = (R.P0 - JQ[a]) @ ab / max(ab @ ab, 1e-12); rad = R.P0 - JQ[a] - q[:, None] * ab
        m = (near == i) & (q > 0.3) & (q < 0.7) & (np.einsum("ij,ij->i", vn, rad) > 0.3 * np.linalg.norm(rad, axis=1))
        if m.sum() >= 4 and i >= 0:
            own = float(R.Wt[m][:, [k for k, c in enumerate(R.cap) if fam(c) == fam(a)]].sum(1).mean())
            if own < 0.7: w = R.Wt[m].mean(0); o = max((k for k, c in enumerate(R.cap) if fam(c) != fam(a)), key=lambda k: w[k]); alien.append("the skin around %s follows its own part only %.0f%%; %s holds %.0f%%" % (a, 100 * own, R.cap[o], 100 * w[o]))
    done("skin", (["%d points without weight" % empty] if empty else []) + alien, "report: %d points without weight, %d faces flipped and %d edges over 1.6x in %d poses" % (empty, sum(r["flipped"] for r in rows), sum(r["stretched"] for r in rows), len(rows)),
         ["%(pose)s: %(flipped)d flipped, %(stretched)d stretched (longest %(longest)sx), volume %(volume_pct)+.1f%%" % r for r in top])
    RES["skin"]["poses"] = rows

# ---------------------------------------------------------------- contract and handoff
if set(ONLY) >= {"channels", "mirror"}:
    def plain(v): return [float(x) for x in v] if isinstance(v, hou.Vector3) else float(v)
    con = {"rig": os.path.basename(R.hip), "controls": {n: {"channels": {p: plain(gp0[p]) for p in c["ch"].values()}, "rord": c["rord"], "limits": c["limits"], "hidden": c["hidden"] or c["internal"], **({"abstract": True} if c["abstract"] else {})} for n, c in CTL.items()},
           "joints": {j: [round(float(x), 6) for x in W0[j][3, :3]] for j in JN}}
    json.dump(con, open(os.path.join(R.base, "rig_contract.json"), "w"), indent=1)
    where = lambda d: "/".join(t for t, x in sorted((("left", d[0]), ("right", -d[0]), ("up", d[1]), ("down", -d[1]), ("front", d[2]), ("back", -d[2])), key=lambda q: -q[1]) if x > 0.35 * np.linalg.norm(d)) if np.linalg.norm(d) > 1e-9 else "-"
    PH = (("Ankle_ik", "all: place, and the whole paw in the air"), ("Heel_", "touch"), ("ToeTip_", "tip_off"), ("BallRot_", "mid_swing, landing"), ("Ball_", "heel_up"), ("Tilt", "stance on uneven ground, side weight"), ("frontlegRoot_ik", "scapula slide: reach forward, stance end"),
          ("Polevec", "correction only"), ("cog", "body: all"), ("pelvis", "body: all"), ("chest", "body: all"), ("C_main", "placement"), ("_fk", "FK mode only"), ("head", "head: all"), ("neck", "head: all"), ("tail", "follow-through"), ("ear", "follow-through"), ("jaw", "mouth"))
    out = ["# Handoff: %s" % os.path.basename(R.hip), "", "Measured by rig_check.py: each channel alone, from rest. IK is blend 0, FK is blend 1 (%s). The right side needs the sign of the last column." % ", ".join("`%s`" % b for b in BLEND), "",
           "| Channel | Tried | Moves most | Limits | Phase | Right side |", "| --- | --- | --- | --- | --- | --- |"]
    for (n, parm, k), m in MOVE.items():
        if n.startswith("R_"): continue
        i = int(m["mm"].argmax()); far = "%s %.0f mm %s" % (JN[i], m["mm"][i], where(m["d"][i])) if m["mm"][i] > 0.3 else "%s turns in place %.0f deg" % (JN[int(m["deg"].argmax())], m["deg"].max())
        lim = CTL[n]["limits"].get(parm); s = SIGN.get((parm, k)); num = "%+.0f deg" % m["v"] if m["kind"] == "r" else "%+.0f mm" % (m["v"] * 1000)
        out.append("| `%s` %s | %s | %s | %s | %s | %s |" % (parm, "xyz"[k], num, far, "%.4g to %.4g" % (lim[0][k], lim[1][k]) if lim and abs(lim[0][k]) < 900 else "free", next((t for q, t in PH if q in n), "-"), "`%s` %s" % (s[0], "same sign" if s[1] > 0 else "opposite sign") if s else "-"))
    out += ["", "Never keyed: %s." % ", ".join("`%s`" % n for n, c in CTL.items() if c["hidden"] or c["internal"])]
    open(os.path.join(R.base, "rig_handoff.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
bad = [k for k, v in RES.items() if not v["pass"]]
if A.json: json.dump(RES, open(A.json, "w", encoding="utf-8"), indent=1)
print("rig check: %d of %d items pass%s; %.0f s" % (len(RES) - len(bad), len(RES), "" if not bad else " (failed: %s)" % ", ".join(bad), time.time() - t0)); hou.exit(1 if bad else 0, suppress_save_prompt=True)
