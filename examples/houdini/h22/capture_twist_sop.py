# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 7 (Weights). Does: forearm twist ramp by thickness (integral of dt / radius), without touching the bend.
# Where it goes: Python SOP on the unpacked capture; input 1 = skeleton with tags.
# Change for a new character: joints <side>_elbow, _wrist, _forearmTwist0-3; T0, FRAC.
# How to check: rotation per ring at extreme pronation (references/method/limits-and-twist.md, section 7).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (cap_twist): forearm twist ramp by thickness. Between cap_neck and cap_symmetry (unpacked capture);
# input 1 = skel_tags.
# Why: the old ramp (elbow weight as a hat function over the twist joints, by position t) concentrated the twist on a single
# face between the ring next to the elbow (held by the half-rotation joint) and the middle ring. The crease sat there,
# not at the wrist. Evidence: cases.md, ROD-H.
# New rule: the face shears with (rotation between rings x radius / length). To shear evenly along the whole forearm,
# the target rotation grows with the integral of dt / radius(t), from T0 (the elbow skin, which does not rotate) to the wrist (rotation 1).
# Only the split of the weight AMONG the twist joints changes (children of the elbow, they all bend with it): their sum,
# the weight of the wrist and hand (rotation 1) and that of the others (elbow half-rotation, upper arm; rotation 0) stay the same. Bending
# the elbow or the wrist changes nothing; only the response to twist changes.
# Rotation fraction of each twist joint: 0; 0.25; 0.5; 0.75 (Twist component of Houdini 22: spline from elbow to wrist,
# joints at t = 0; 0.25; 0.5; 0.75; verified (Houdini 22.0.466) with X 70 -> 0 / 17.5 / 35 / 52.5 degrees).
# Parameter "version": 0 = pass through (previous weights); 1 = ramp by thickness.
import hou, numpy as np

node = hou.pwd(); geo = node.geometry()
VERSION = node.evalParm("version") if node.parm("version") else 1
T0 = -0.15                       # start of the ramp (fraction of the forearm, before the elbow): the elbow skin
FRAC = (0.0, 0.25, 0.5, 0.75)    # rotation of each forearmTwist0-3
MAX_INF = 4
sk = node.inputs()[1].geometry()
E = {p.attribValue("name"): np.array(p.position()) for p in sk.points()}
parent = {}
names_sk = list(sk.pointStringAttribValues("name"))
for pr in sk.prims():
    vs = pr.vertices(); parent[names_sk[vs[1].point().number()]] = names_sk[vs[0].point().number()]
def desc(j):
    out = {j}; changed = True
    while changed:
        changed = False
        for f, p in parent.items():
            if p in out and f not in out: out.add(f); changed = True
    return out
paths = list(geo.attribValue("boneCapture_pCaptPath"))
names = [c.split("/")[-1] for c in paths]
idx = {n: i for i, n in enumerate(names)}
P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
piece = [""] * len(P)
for pr in geo.prims():
    for v in pr.vertices():
        piece[v.point().number()] = pr.attribValue("piece")
body = np.array([x == "body" for x in piece])
aI = geo.findPointAttrib("boneCapture_index"); aW = geo.findPointAttrib("boneCapture_data")
info = []
for side in (("L", "R") if VERSION else ()):
    tw = [idx["%s_forearmTwist%d" % (side, k)] for k in range(4)]
    turn1 = {idx[n] for n in desc(side + "_wrist") if n in idx}          # wrist and hand: full rotation
    a, b = E[side + "_elbow"], E[side + "_wrist"]; ab = b - a; L = float(np.linalg.norm(ab))
    t = (P - a) @ ab / (ab @ ab)
    r = np.linalg.norm(P - a - np.outer(t, ab), axis=1)
    weights = [dict((int(i), w) for i, w in zip(p.attribValue(aI), p.attribValue(aW)) if w > 0) for p in geo.points()]
    sel = np.array([body[k] and any(i in tw for i in weights[k]) for k in range(len(P))])
    # skin radius profile per RING (points grouped in t, break where there is a gap > 0.03): the forearm cross-section is not
    # round nor centered on the bone, and a fixed band of t split the ring in half (half a ring at 12 mm, half at 20).
    in_profile = sel & (t >= T0) & (t <= 1.15) & (r < 0.04)
    order = np.argsort(t[in_profile]); tt, rr = t[in_profile][order], r[in_profile][order]
    breaks = np.r_[0, np.nonzero(np.diff(tt) > 0.03)[0] + 1, len(tt)]
    cs = [float(np.median(tt[i:j])) for i, j in zip(breaks[:-1], breaks[1:]) if j - i >= 3]
    rs = [float(np.median(rr[i:j])) for i, j in zip(breaks[:-1], breaks[1:]) if j - i >= 3]
    grade = np.linspace(T0, 1.0, 401)
    inv = 1.0 / np.maximum(np.interp(grade, cs, rs), 1e-3)
    I = np.r_[0.0, np.cumsum((inv[1:] + inv[:-1]) / 2 * np.diff(grade))]
    F_of = lambda x: float(np.interp(x, grade, I / I[-1]))
    changed = 0; dmax = 0.0
    for k in np.nonzero(sel & (t > 0))[0]:
        w = weights[k]
        wt = sum(w.get(i, 0.0) for i in tw)
        w1 = sum(v for i, v in w.items() if i in turn1)
        if wt < 1e-4: continue
        target = F_of(t[k])
        f = float(np.clip((target - w1) / wt, FRAC[0], FRAC[-1]))       # mean rotation the twist joints must give
        q = f / 0.25; k0 = int(min(np.floor(q), 2)); u = q - k0
        new_node = dict((i, v) for i, v in w.items() if i not in tw)
        new_node[tw[k0]] = new_node.get(tw[k0], 0.0) + wt * (1 - u)
        if u > 1e-6: new_node[tw[k0 + 1]] = new_node.get(tw[k0 + 1], 0.0) + wt * u
        it = sorted(new_node.items(), key=lambda kv: -kv[1])[:MAX_INF]
        it = [(i, v) for i, v in it if v >= 0.01] or it[:1]
        sm = sum(v for _, v in it)
        before = w1 + sum(w.get(i, 0.0) * FRAC[n] for n, i in enumerate(tw))
        geo.point(int(k)).setAttribValue(aI, tuple(int(i) for i, _ in it)); geo.point(int(k)).setAttribValue(aW, tuple(float(v / sm) for _, v in it))
        changed += 1; dmax = max(dmax, abs(target - before))
    info.append("%s %d pts (target rotation changes up to %.2f)" % (side, changed, dmax))
node.setComment("forearm twist version %d: %s; T0 %.2f" % (VERSION, "; ".join(info) or "pass through", T0))
