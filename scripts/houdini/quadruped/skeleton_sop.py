# Python SOP: the skeleton from the joint table (left side and centre; the right side is mirrored).
# Orientation: method/orientation.md. X aims at the child; the bend axis Z points to world +X on trunk, legs and tail (chain in
# one direction); leg Z = normal of each trio (the lower trio wins); Y = Z x X; root on world axes; R = behaviour mirror.
# Parm "table": the text of the joint table. No backticks in this file (HScript expands them).
import numpy as np
node = hou.pwd(); geo = node.geometry()
rows = []
TAIL, NTAIL = None, 0
for ln in node.parm("table").unexpandedString().splitlines():
    if not ln.strip() or ln.startswith("#"): continue
    f = [c.strip() for c in ln.split("|")]
    if f[0] == "tail_line":      # tail_line | number of joints | z y, z y, ... (centre line, root to tip)
        NTAIL = int(f[1]); TAIL = [tuple(float(v) for v in q.split()) for q in f[2].split(",")]; continue
    rows.append((f[0], f[1], np.array([float(v) for v in f[2].split()])))
# tail: NTAIL joints + end, even by arc length
T = np.array(TAIL if NTAIL else [(0, 0), (0, 1)]); seg = np.hypot(*np.diff(T, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
names = ["tail%d" % i for i in range(NTAIL)] + ["tail_end"] if NTAIL else []
for i, nm in enumerate(names):
    t = s[-1] * i / NTAIL; k = min(np.searchsorted(s, t, side="right") - 1, len(seg) - 1); a = (t - s[k]) / seg[k]
    z, y = T[k] + a * (T[k + 1] - T[k])
    rows.append((nm, "pelvis" if i == 0 else names[i - 1], np.array([0.0, y, z])))
pos = {n: p for n, _, p in rows}; par = {n: q for n, q, _ in rows}; order = [n for n, _, _ in rows]
kids = {}
for n in order:
    if par[n]: kids.setdefault(par[n], []).append(n)
AIM = {"pelvis": "spine1", "chest": "neck1", "head": "head_end", "root": None}
TRIO = {"L_scapula": ("L_scapula", "L_shoulder", "L_elbow"), "L_shoulder": ("L_shoulder", "L_elbow", "L_carpus"),
        "L_elbow": ("L_shoulder", "L_elbow", "L_carpus"), "L_carpus": ("L_carpus", "L_frontball", "L_fronttoe"),
        "L_frontball": ("L_carpus", "L_frontball", "L_fronttoe"),
        "L_hip": ("L_hip", "L_knee", "L_hock"), "L_knee": ("L_hip", "L_knee", "L_hock"),
        "L_hock": ("L_hock", "L_hindball", "L_hindtoe"), "L_hindball": ("L_hock", "L_hindball", "L_hindtoe")}
for kind in ("front", "hind"):           # a hoof has its own joint (coffin joint) between the fetlock and the tip
    if "L_%scoffin" % kind in pos: TRIO["L_%scoffin" % kind] = ("L_%sball" % kind, "L_%scoffin" % kind, "L_%stoe" % kind)
WX = np.array([1.0, 0, 0])
def unit(v): return v / np.linalg.norm(v)
R = {}
for n in order:
    if n == "root": R[n] = np.eye(3); continue
    ch = AIM.get(n, kids.get(n, [None])[0])
    if ch is None:                       # leaf: copy the parent
        R[n] = R[par[n]].copy(); continue
    X = unit(pos[ch] - pos[n])
    if n in TRIO:
        a, b, c = (pos[k] for k in TRIO[n]); Z = np.cross(b - a, c - b)
        if TRIO[n][2].endswith("toe") and unit(b - a) @ unit(c - b) > 0.906:      # metapodial and toes within 25 deg of a line: no
            Z = np.cross([0.0, 1.0, 0.0], c - a)                                  # stable plane; level axis square to the foot
    elif "ear" in n:
        Z = np.array([0, 0, 1.0])        # ear: bend toward the animal's front
    else:
        Z = WX.copy()                    # trunk, neck, head, jaw, tail: lateral, world +X
    Z = Z - X * (Z @ X); Z = unit(Z)
    if "ear" not in n and Z @ WX < 0: Z = -Z
    Y = np.cross(Z, X); R[n] = np.array([X, Y, Z])
M = np.diag([-1.0, 1, 1])
allrows = []
for n in order:
    allrows.append((n, par[n], pos[n], R[n]))
    if n.startswith("L_"):
        allrows.append(("R_" + n[2:], ("R_" + par[n][2:]) if par[n].startswith("L_") else par[n], M @ pos[n], -(R[n] @ M)))
geo.clear()
geo.addAttrib(hou.attribType.Point, "name", "")
geo.addAttrib(hou.attribType.Point, "transform", (1.0,) * 9)
pt = {}
for n, q, p, r in allrows:
    P = geo.createPoint(); P.setPosition(hou.Vector3(*p)); P.setAttribValue("name", n)
    P.setAttribValue("transform", tuple(float(v) for v in r.flatten())); pt[n] = P
for n, q, p, r in allrows:
    if q:
        pr = geo.createPolygon(is_closed=False); pr.addVertex(pt[q]); pr.addVertex(pt[n])
