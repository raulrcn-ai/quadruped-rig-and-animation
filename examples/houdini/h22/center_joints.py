# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 2 (Check). Does: centers finger, thumb and ear joints in the right thickness (palm plate, tube, shell).
# Where it goes: execute, after the joint table.
# Change for a new character: DATA_DIR and PATH (joint table in JSON), RIG_NET, PALM_L and the per-finger limits, all from
#   the rodent (case ROD-H).
# How to check: skin_clearance.py afterwards.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Centers finger, thumb and ear joints (runs after the script that writes the joint table; rewrites DATA_DIR/joints.json,
# rows [name, parent, x, y, z]).
# - finger bases (MCP, MTP) and thumb: only within the thickness of the plate (palm normal; vertical on the foot),
#   without moving the position along the width of the hand (maximizing the clearance in the palm pulled the bases to the middle);
# - middle phalanges (2, 3): center of the tube on the plane perpendicular to the bone, up to 3 mm;
# - ear: root on the ear axis (middle -> tip, extended downward), 4 mm into the skin.
# "Inside" = the point is behind the closest face (skin normal); the ray test fails
# near the thumb, where the model's skin crosses itself.
import hou, numpy as np, json, re
DATA_DIR = "$HIP/../rig_data/"  # change: folder with the rig data files (keep the trailing slash)
RIG_NET = "/obj/char_rig"  # change to your rig network
PATH = hou.text.expandString(DATA_DIR + "joints.json")
tab = json.load(open(PATH))
pos = {r[0]: np.array(r[2:], float) for r in tab}
parent = {r[0]: r[1] for r in tab}
children = {}
for n, p in parent.items(): children.setdefault(p, []).append(n)
rig = hou.node(RIG_NET)
S = np.array(rig.node("_meas_scatter").geometry().pointFloatAttribValues("P")).reshape(-1, 3)
body = rig.node("_meas_body").geometry()
PALM_L = np.array([-0.1155, -0.0487, 0.9921])

def inside(p):
    pr, u, v, d = body.nearestPrim(hou.Vector3(*p))
    q = np.array(pr.positionAtInterior(u, v)); n = np.array(pr.normal())
    return (p - q) @ n < 0

def clearance(pts, p0):
    local = S[np.linalg.norm(S - p0, axis=1) < 0.03]
    return np.sqrt(((pts[:, None, :] - local[None, :, :]) ** 2).sum(-1)).min(1)

def best(cands, p0):
    f = clearance(cands, p0)
    for i in np.argsort(-f):
        if inside(cands[i]): return cands[i], f[i]
    return p0, None

def centra_1d(name, normal, radius=0.004, step=0.00025):
    p0 = pos[name]; n = normal / np.linalg.norm(normal)
    cands = np.array([p0 + t * n for t in np.arange(-radius, radius + 1e-9, step)])
    return best(cands, p0)

def centra_2d(name, radius=0.003, step=0.00025):
    p0 = pos[name]
    fs = children.get(name, [])
    axis = pos[fs[0]] - p0 if fs else p0 - pos[parent[name]]
    axis /= np.linalg.norm(axis)
    a = np.cross(axis, [0, 1, 0]); a = a if np.linalg.norm(a) > 0.1 else np.cross(axis, [1, 0, 0])
    a /= np.linalg.norm(a); b = np.cross(axis, a)
    k = np.arange(-radius, radius + 1e-9, step)
    cands = np.array([p0 + u * a + w * b for u in k for w in k if u * u + w * w <= radius * radius])
    return best(cands, p0)

log = []
def apply(n, res):
    new_node, f = res
    fa = clearance(pos[n][None], pos[n])[0]
    log.append((n, fa, f, np.linalg.norm(new_node - pos[n]), inside(new_node)))
    pos[n] = new_node

for n in sorted(pos):
    if re.match(r"L_(index|middle|ring|pinky)1$|L_thumb1$", n):
        apply(n, centra_1d(n, PALM_L))
    elif re.match(r"L_toe\d_1$", n):
        apply(n, centra_1d(n, np.array([0, 1.0, 0])))
    elif re.match(r"L_(index|middle|ring|pinky)[23]$|L_toe\d_[23]$", n):
        apply(n, centra_2d(n))
def center_slice(name, y, s, x0):
    # solid ear (closed slices) with the shell on the outside: the center of the slice of points
    # falls on the shell; here the point with the largest clearance inside the slice wins, at height y, only on the ear (x >= x0)
    cands = np.array([[s * x, y, z] for x in np.arange(x0, 0.0505, 0.0005) for z in np.arange(-0.005, 0.0505, 0.0005)])
    return best(cands, pos[name])
for side, s in (("L", 1), ("R", -1)):
    apply(side + "_ear1", center_slice(side + "_ear1", 0.434, s, 0.031))  # base of the ear, just below the top of the head (0.437)
    apply(side + "_ear2", center_slice(side + "_ear2", 0.457, s, 0.028))  # middle of the ear
# pinky: the MCP sits very close to the lower edge of the hand; center it on the bone plane, up to 2.5 mm
apply("L_pinky1", centra_2d("L_pinky1", radius=0.0025))
# index: the finger line picked up thumb points and the MCP ended up ABOVE the top skin of the hand.
# Move it down to 3.5 mm below the top skin (ray toward -y) and center it with the 6-ray test.
def inside_by_rays(p):
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        a, b, c = hou.Vector3(), hou.Vector3(), hou.Vector3()
        if body.intersect(hou.Vector3(*p), hou.Vector3(*d), a, b, c, min_hit=0.0, max_hit=1.0) < 0:
            return False
    return True
p = pos["L_index1"].copy()
a, b, c = hou.Vector3(), hou.Vector3(), hou.Vector3()
body.intersect(hou.Vector3(*p), hou.Vector3(0, -1, 0), a, b, c, min_hit=0.0, max_hit=1.0)
p[1] = a[1] - 0.0035
axis = pos["L_index2"] - p; axis /= np.linalg.norm(axis)
u = np.cross(axis, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(axis, u)
k = np.arange(-0.0025, 0.00251, 0.00025)
cands = np.array([p + s * u + t * w for s in k for t in k if s * s + t * t <= 0.0025 ** 2])
f = clearance(cands, p)
for i in np.argsort(-f):
    if inside_by_rays(cands[i]):
        log.append(("L_index1", clearance(pos["L_index1"][None], pos["L_index1"])[0], f[i], np.linalg.norm(cands[i] - pos["L_index1"]), True))
        pos["L_index1"] = cands[i]; break
for n in ("L_ear1", "L_ear2", "R_ear1", "R_ear2", "L_pinky1", "L_index1"):
    print(n, pos[n].round(4))
for n in list(pos):
    if n.startswith("L_") and re.match(r"L_(index|middle|ring|pinky)[123]$|L_thumb1$|L_toe\d_\d$", n):
        pos["R_" + n[2:]] = pos[n] * np.array([-1, 1, 1])
for n, fa, fn, motion, d in log:
    print("%-11s clearance %4.1f -> %s mm, moved %.1f mm, inside=%s" % (n, fa * 1000, ("%.1f" % (fn * 1000)) if fn else "  - ", motion * 1000, d))
json.dump([[r[0], r[1]] + [float(c) for c in pos[r[0]]] for r in tab], open(PATH, "w"), indent=0)
print("written")
