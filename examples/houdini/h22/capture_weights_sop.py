# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 7 (Weights). Does: final weights: rigid pieces, helper joints, twist ramp, smoothing at the shoulder, mouth
#   by geodesic distance, eyelids, at most 4 influences.
# Where it goes: Python SOP between captureattribunpack and captureattribpack; input 1 = rest skeleton.
# Change for a new character: the names of the pieces and joints of the rodent (case ROD-H) throughout the file (the most
#   specific of the examples: read it all first).
# How to check: skin measurements in the poses in use (volume, stretch, leaks, folds).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (cap_rig): final weights of the rig, between captureattribunpack and captureattribpack.
# Input 0: whole model with the biharmonic capture unpacked (only the body matters from it).
# Input 1: rest skeleton (skel_orient).
# 1. Adds the twist and helper joints to the table (rest = inverse of the rest world transform of each one).
# 2. Loose pieces rigid on the bone where they sit (weight 1 on a single joint).
# 3. Support: m = falloff * min(inner side, limb) leaves both sides; 2m goes to the half-rotation joint.
# 4. Twist: the weight left on the shoulder/elbow goes to the twist joints of the segment, in a ramp by position
#    along the bone (0; 0.25; 0.5; 0.75). The shoulder and elbow end up with no weight (twist joint 0 plays their role).
import numpy as np
from collections import defaultdict
node = hou.pwd()
geo = node.geometry()
skel = node.inputs()[1].geometry()
names_skel = skel.pointStringAttribValues("name")
idx_skel = {n: i for i, n in enumerate(names_skel)}
pos_skel = dict(zip(names_skel, np.array(skel.pointFloatAttribValues("P")).reshape(-1, 3)))
children = defaultdict(list)
for pr in skel.prims():
    vs = pr.vertices()
    children[names_skel[vs[0].point().number()]].append(names_skel[vs[1].point().number()])
def descendants(n):
    out, stack = set(), [n]
    while stack:
        a = stack.pop(); out.add(a); stack += children.get(a, [])
    return out
def rest_inverse(n):
    pt = skel.point(idx_skel[n])
    m = hou.Matrix4(hou.Matrix3(pt.attribValue("transform")))
    p = pt.position(); m.setAt(3, 0, p[0]); m.setAt(3, 1, p[1]); m.setAt(3, 2, p[2])
    return list(m.inverted().asTuple()) + [1.0, 1.0, 1.0, 1.0]

# 1. table
paths = list(geo.attribValue("boneCapture_pCaptPath"))
data = list(geo.attribValue("boneCapture_pCaptData"))
# the eyes stay out of the automatic capture (they would grab the eyelid) and come in here only for the eyeball and the iris
added = [n for n in names_skel if ("Twist" in n or n.endswith("Half") or n.endswith("_eye") or "lid" in n or "Corr" in n) and n not in paths]
for n in added:
    paths.append(n); data += rest_inverse(n)
geo.setGlobalAttribValue("boneCapture_pCaptPath", paths)
geo.setGlobalAttribValue("boneCapture_pCaptData", data)
col = {n: i for i, n in enumerate(paths)}
P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
W = np.zeros((len(P), len(paths)))
for i, pt in enumerate(geo.points()):
    for k, w in zip(pt.attribValue("boneCapture_index"), pt.attribValue("boneCapture_data")):
        if k >= 0: W[i, k] += w

# 2. pieces: points per piece and islands
def group_points(g):
    grp = geo.findPrimGroup(g)
    return sorted({v.point().number() for pr in grp.prims() for v in pr.vertices()}) if grp else []
def islands(g):
    grp = geo.findPrimGroup(g)
    if not grp: return []
    parent = {}
    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for pr in grp.prims():
        vs = [v.point().number() for v in pr.vertices()]
        for v in vs: parent.setdefault(v, v)
        for v in vs[1:]:
            a, b = f(vs[0]), f(v)
            if a != b: parent[a] = b
    out = defaultdict(list)
    for v in parent: out[f(v)].append(v)
    return list(out.values())
def rigid(pts, joint):
    W[pts, :] = 0.0; W[pts, col[joint]] = 1.0
def nearest(pts, joints):
    c = P[pts].mean(0)
    return min(joints, key=lambda j: np.linalg.norm(pos_skel[j] - c))
pieces = set()
for side in ("L", "R"):
    for g in ("eye_" + side, "iris_" + side):
        p = group_points(g); rigid(p, side + "_eye"); pieces.update(p)
    p = group_points("incisor_upper_" + side); rigid(p, "head"); pieces.update(p)
    p = group_points("incisor_lower_" + side); rigid(p, "jaw"); pieces.update(p)
    fingers = [side + "_%s3" % d for d in ("index", "middle", "ring", "pinky")]
    for island in islands("claw_hand_" + side):
        rigid(island, nearest(island, fingers)); pieces.update(island)
    p = group_points("nail_thumb_" + side); rigid(p, side + "_thumb1"); pieces.update(p)
    toe_tips = [side + "_toe1_2"] + [side + "_toe%d_3" % k for k in range(2, 6)]
    for island in islands("claw_foot_" + side):
        rigid(island, nearest(island, toe_tips)); pieces.update(island)
    p = group_points("tuft_ear_" + side); rigid(p, side + "_ear2"); pieces.update(p)
p = group_points("tongue"); rigid(p, "jaw"); pieces.update(p)
for g in ("whiskers", "hair_head"):
    p = group_points(g); rigid(p, "head"); pieces.update(p)
ears = ["L_ear1", "L_ear2", "R_ear1", "R_ear2", "head"]
for island in islands("hair_ear"):
    rigid(island, nearest(island, ears)); pieces.update(island)
skin = np.ones(len(P), bool); skin[list(pieces)] = False

# 2b. smoothing of the weights on a ring around the joint (neighbors on the skin mesh), before the half-rotation and the
#     twist. The biharmonic transition trunk -> arm is short: the shoulder bent in facets (flipped faces)
#     on all fours, above the head and when running. Blends with the mean of the neighbors, strength a = 0.5 * falloff.
SMOOTH = {"shoulder": (0.040, 0.075, 60)}   # joint (without side): full radius, zero radius, iterations
cgrp = geo.findPrimGroup("body")
neighbor_a, neighbor_b = [], []
for pr in cgrp.prims():
    vs = [v.point().number() for v in pr.vertices()]
    for k in range(len(vs)):
        neighbor_a.append(vs[k]); neighbor_b.append(vs[(k + 1) % len(vs)])
neighbor_a, neighbor_b = np.array(neighbor_a + neighbor_b), np.array(neighbor_b + neighbor_a)
degree = np.bincount(neighbor_a, minlength=len(P)).astype(float)
SMOOTH_CHILD = {"shoulder": "elbow"}
for base_j, (r_full, r_zero, iterations) in SMOOTH.items():
    for side in ("L", "R"):
        c = pos_skel[side + "_" + base_j]
        d = np.linalg.norm(P - c, axis=1)
        q = np.clip((r_zero - d) / (r_zero - r_full), 0, 1); q = q * q * (3 - 2 * q)
        # does not go past half of the next bone (the shoulder ring reached the elbow and spoiled its bend)
        fj = pos_skel[side + "_" + SMOOTH_CHILD[base_j]]
        axis = (fj - c) / np.linalg.norm(fj - c)
        s = (P - c) @ axis / np.linalg.norm(fj - c)
        q *= np.clip((0.5 - s) / 0.15, 0, 1)
        a = (0.5 * q * skin)[:, None]
        for _ in range(iterations):
            total = np.zeros_like(W); np.add.at(total, neighbor_a, W[neighbor_b])
            mean = total / np.maximum(degree, 1)[:, None]
            W = np.where(degree[:, None] > 0, (1 - a) * W + a * mean, W)

# 2d. mouth by the gap line (references/method/anatomy-and-joints.md, "Mouth test"): on the snout, skin below the mouth
#     line follows the jaw and skin above follows the head, 5 mm transition. The automatic capture gave up to 49% jaw to the
#     upper lip, which dropped 11-22 mm with the mouth open. Line = plane through the middle of the mouth pocket (group
#     mouth_inner), y = a + b*z + c*|x|. Area = the whole snout in front of the joint: full from z = 7 cm
#     forward, gone at z = 4.5 cm (a first version, by distance to the mouth center, left the nose
#     outside with 55% jaw and it dropped along).
MOUTH = (0.070, 0.045, 0.0025)   # full z, zero z, half transition
bi = group_points("mouth_inner")
if bi:
    Q = P[bi]
    A = np.c_[np.ones(len(Q)), Q[:, 2], np.abs(Q[:, 0])]
    coef = np.linalg.lstsq(A, Q[:, 1], rcond=None)[0]
    mouth_center = Q.mean(0)
    s = P[:, 1] - (coef[0] + coef[1] * P[:, 2] + coef[2] * np.abs(P[:, 0]))
    # Split along the skin, not by height: the upper lip covers the lower one on the outside and its edge sits below the
    # line (by height it went to the jaw and the lip stretched like a curtain). Geodesic distance (Dijkstra on the
    # skin mesh) to the upper wall and to the lower wall of the pocket; target = d_up / (d_up + d_down),
    # sharpened around 0.5. The pocket only connects one side to the other through the mouth corners.
    import heapq
    skin_pts = np.zeros(len(P), bool); skin_pts[group_points("body")] = True
    adj = defaultdict(list)
    for pr in cgrp.prims():
        vs = [v.point().number() for v in pr.vertices()]
        for k in range(len(vs)):
            a_, b_ = vs[k], vs[(k + 1) % len(vs)]
            dd = float(np.linalg.norm(P[a_] - P[b_])); adj[a_].append((b_, dd)); adj[b_].append((a_, dd))
    in_pocket = np.zeros(len(P), bool); in_pocket[bi] = True
    def geodesic(sources):
        # starts at the walls, but does not cross the pocket: it is a continuous surface and, through its bottom, the lower
        # wall was close to the upper lip (the nose dropped 39 mm with the mouth at 30 degrees)
        dist = np.full(len(P), np.inf); h = []
        for f in sources: dist[f] = 0.0; heapq.heappush(h, (0.0, f))
        while h:
            dv, v = heapq.heappop(h)
            if dv > dist[v] or dv > 0.25: continue   # 25 cm covers the whole head (with 8 cm the eye had no distance and went to 50% jaw)
            for u, w_ in adj[v]:
                if in_pocket[u]: continue
                nd = dv + w_
                if nd < dist[u]: dist[u] = nd; heapq.heappush(h, (nd, u))
        return dist
    bi_arr = np.array(bi)
    # roof and floor of the pocket by the surface normal, not by the plane: the pocket is tilted and the plane got 26%
    # of the walls wrong (heights of roof and floor overlap). Houdini winding: the cross product (v1-v0)x(v2-v0)
    # points into the body, so n_y > 0 here = skin facing down = roof.
    Nb = np.zeros_like(P)
    for pr in geo.findPrimGroup("mouth_inner").prims():
        vs = [v.point().number() for v in pr.vertices()]
        n_ = np.cross(P[vs[1]] - P[vs[0]], P[vs[2]] - P[vs[0]])
        for v in vs: Nb[v] += n_
    Nb = Nb / np.maximum(np.linalg.norm(Nb, axis=1, keepdims=True), 1e-12)
    ceiling = bi_arr[Nb[bi_arr, 1] > 0.3]; floor = bi_arr[Nb[bi_arr, 1] < -0.3]
    d_upper = geodesic([int(i) for i in ceiling])
    d_lower = geodesic([int(i) for i in floor])
    no_dist = ~np.isfinite(d_upper) | ~np.isfinite(d_lower)
    d_upper = np.minimum(d_upper, 1.0); d_lower = np.minimum(d_lower, 1.0)
    t_ = d_upper / np.maximum(d_upper + d_lower, 1e-9)
    t_[no_dist] = (s[no_dist] <= 0).astype(float)   # too far: decide by height
    target = np.clip((t_ - 0.5) / 0.3 + 0.5, 0, 1); target = target * target * (3 - 2 * target)
    target[ceiling] = 0.0; target[floor] = 1.0
    # lock by height: skin more than 1.5 cm above the mouth line belongs to the head (the eye is on the side, near the corner,
    # and along the skin it sat halfway between the two walls: the lower eyelid dropped 7-15 mm)
    lock = np.clip((0.015 - s) / 0.009, 0, 1); lock = lock * lock * (3 - 2 * lock)
    target *= lock
    m = np.clip((P[:, 2] - MOUTH[1]) / (MOUTH[0] - MOUTH[1]), 0, 1); m = m * m * (3 - 2 * m)
    m *= skin * (P[:, 1] > 0.29) * (P[:, 1] < 0.41) * (np.abs(P[:, 0]) < 0.05)   # only the head
    cj, ch = col["jaw"], col["head"]
    wj = W[:, cj].copy()
    wj_new = m * target + (1 - m) * wj
    remainder = 1 - wj
    factor = np.where(remainder > 1e-6, (1 - wj_new) / np.maximum(remainder, 1e-6), 0.0)
    others = np.ones(len(paths), bool); others[cj] = False
    W[:, others] *= factor[:, None]
    no_remainder = remainder <= 1e-6
    W[no_remainder, ch] += 1 - wj_new[no_remainder]
    W[:, cj] = wj_new

# 2e. eyelids by region (references/method/deformation.md, eyelid with its pivot at the eyeball center; the automatic capture
#     does not work: it would put the joint at the same point as the eye). Around each eyeball: above the gaze plane = upper
#     eyelid, below = lower. Full weight up to LID[0] from the center and zero at LID[1]; fades at the corners
#     (small |sine of the angle around the gaze|, threshold below) and behind the eye. Eyeball and iris are already rigid on the eye (outside the skin).
LID = (0.013, 0.022)
for side, sign_ in (("L", 1.0), ("R", -1.0)):
    pt_eye = skel.point(idx_skel[side + "_eye"])
    M3 = np.array(pt_eye.attribValue("transform")).reshape(3, 3)
    gaze_w, up_w = sign_ * M3[0], sign_ * M3[1]     # on R the X points against the gaze (behavior mirror)
    side_w = np.cross(gaze_w, up_w)
    c = pos_skel[side + "_eye"]
    v = P - c; d = np.linalg.norm(v, axis=1)
    a, u, z = v @ gaze_w, v @ up_w, v @ side_w
    radial = np.clip((LID[1] - d) / (LID[1] - LID[0]), 0, 1); radial = radial * radial * (3 - 2 * radial)
    sine = np.abs(u) / np.maximum(np.sqrt(u * u + z * z), 1e-9)
    # corners: 0.15, not the 0.5 used on another rig. Measured (rays from the front, the side and 3/4 with the eye
    # closed): 0.5 left 15-17 rays on the eyeball at the inner corner; 0.15 leaves 0, with the same stretch.
    corner = np.clip(sine / 0.15, 0, 1); corner = corner * corner * (3 - 2 * corner)
    front = np.clip((a + 0.007) / 0.005, 0, 1); front = front * front * (3 - 2 * front)
    wp = radial * corner * front * skin
    for name, sel in (("lidUpper", u > 0), ("lidLower", u <= 0)):
        target_c = col[side + "_" + name]
        w_ = wp * sel
        W *= (1 - w_)[:, None]
        W[:, target_c] += w_

# 2f. shoulder corrective: soft patch around the center of the crease at the front of the shoulder (full up to CORR[0], zero at
#     CORR[1], at most CORR[2]); the weight leaves the other joints in the same proportion.
CORR = (0.012, 0.032, 0.6)
for side, sx in (("L", 1.0), ("R", -1.0)):
    name_c = side + "_shoulderCorr"
    if name_c not in col: continue
    center_v = pos_skel[side + "_shoulder"] + np.array([sx * 0.0120, -0.0190, 0.0320])
    d = np.linalg.norm(P - center_v, axis=1)
    q = np.clip((CORR[1] - d) / (CORR[1] - CORR[0]), 0, 1); q = q * q * (3 - 2 * q)
    w_ = CORR[2] * q * skin
    W *= (1 - w_)[:, None]
    W[:, col[name_c]] += w_

# 2c. neighborhood on the skeleton: each skin point only keeps weight from the joint that owns its bone (the closest at
#     rest), its parent and its children. The biharmonic capture gave hip weight to the flank up to the armpit and the
#     R hip skin moved with the L hip (leak of up to 57 mm). root and cog (no weight) are transparent.
#     TEST: the hard cut by closest bone created seams (stretch 4-6x, points moving 160 mm).
#     Off (PRUNE = False) until there is a smooth method.
PRUNE = False
TRANSPARENT = {"root", "cog"}
def base_of(n):   # helper joints count as the base joint
    if "Twist" in n: return n.split("Twist")[0].replace("upperarm", "shoulder").replace("forearm", "elbow")
    if n.endswith("Half"): return n[:-4]
    return n
parent_skel = {}
for pr in skel.prims():
    vs = pr.vertices(); parent_skel[names_skel[vs[1].point().number()]] = names_skel[vs[0].point().number()]
neighbor = defaultdict(set)
for f, p in parent_skel.items():
    neighbor[f].add(p); neighbor[p].add(f)
for t in TRANSPARENT:   # links the neighbors of a transparent joint to each other
    for a in neighbor[t]:
        for b in neighbor[t]:
            if a != b: neighbor[a].add(b)
BONES = [(p, f) for f, p in parent_skel.items() if p not in TRANSPARENT and base_of(f) == f and base_of(p) == p
         and not f.endswith("_eye") and not f.endswith("_end") or (p not in TRANSPARENT and f.endswith("_end") and base_of(p) == p)]
def dist_seg(Q, a, b):
    ab = b - a; t = np.clip(((Q - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
    return np.linalg.norm(Q - (a + t[:, None] * ab), axis=1)
Dseg = np.stack([dist_seg(P, pos_skel[p], pos_skel[f]) for p, f in BONES], axis=1)
point_owner = np.array([BONES[k][0] for k in Dseg.argmin(1)])
base_col = np.array([base_of(n) for n in paths])
for d in (set(point_owner[skin]) if PRUNE else set()):
    allowed = {d} | (neighbor[d] - TRANSPARENT)
    cols_outside = ~np.isin(base_col, list(allowed))
    sel = skin & (point_owner == d)
    W[np.ix_(sel, cols_outside)] = 0.0
    empty = sel & (W.sum(1) < 1e-9)
    W[empty, col[d]] = 1.0

# 3. support (skin only)
HALF_JOINTS = [("L_shoulderHalf", "L_shoulder", 0.040, 0.065), ("R_shoulderHalf", "R_shoulder", 0.040, 0.065),
         ("L_elbowHalf", "L_elbow", 0.030, 0.045), ("R_elbowHalf", "R_elbow", 0.030, 0.045),
         ("L_hipHalf", "L_hip", 0.060, 0.090), ("R_hipHalf", "R_hip", 0.060, 0.090)]
for half, joint, r_full, r_zero in HALF_JOINTS:
    limb = np.zeros(len(paths), bool)
    for n in descendants(joint):
        if n in col: limb[col[n]] = True
    limb[col[half]] = False
    inside = ~limb; inside[col[half]] = False
    d = np.linalg.norm(P - pos_skel[joint], axis=1)
    q = np.clip((r_zero - d) / (r_zero - r_full), 0, 1); q = q * q * (3 - 2 * q)
    lm, ld = W[:, limb].sum(1), W[:, inside].sum(1)
    m = q * np.minimum(lm, ld) * skin
    W[:, limb] *= np.where(lm > 1e-9, 1 - m / np.maximum(lm, 1e-9), 1)[:, None]
    W[:, inside] *= np.where(ld > 1e-9, 1 - m / np.maximum(ld, 1e-9), 1)[:, None]
    W[:, col[half]] += 2 * m

# 4. twist in a ramp
for side in ("L", "R"):
    for root, tip, base in ((side + "_shoulder", side + "_elbow", side + "_upperarmTwist"),
                              (side + "_elbow", side + "_wrist", side + "_forearmTwist")):
        a, b = pos_skel[root], pos_skel[tip]
        t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0.0, 0.75)
        w_root = W[:, col[root]].copy()
        W[:, col[root]] = 0.0
        for k in range(4):
            hat = np.clip(1 - np.abs(t - 0.25 * k) / 0.25, 0, 1)
            W[:, col["%s%d" % (base, k)]] += w_root * hat

# normalize, limit to 4 influences (the three.js GLTFLoader reads only JOINTS_0/WEIGHTS_0, and game platforms commonly
# ask for "4 influences per vertex and normalise"), drop weights < 0.01 and normalize again
MAX_INFLUENCES, WEIGHT_MIN = 4, 0.01
total = W.sum(1, keepdims=True); W = W / np.maximum(total, 1e-12)
if MAX_INFLUENCES:
    cutoff = -np.sort(-W, axis=1)[:, MAX_INFLUENCES - 1:MAX_INFLUENCES]
    W = np.where((W >= cutoff) & (W >= WEIGHT_MIN), W, 0.0)
    # a tie at the cut can leave more than 4: keep the first 4 in order
    excess = (W > 0).sum(1) > MAX_INFLUENCES
    for i in np.nonzero(excess)[0]:
        ks = np.argsort(-W[i])[MAX_INFLUENCES:]; W[i, ks] = 0.0
    total = W.sum(1, keepdims=True); W = W / np.maximum(total, 1e-12)
for i, pt in enumerate(geo.points()):
    ks = np.nonzero(W[i] > 1e-5)[0]
    pt.setAttribValue("boneCapture_index", [int(k) for k in ks])
    pt.setAttribValue("boneCapture_data", [float(W[i, k]) for k in ks])
geo.addAttrib(hou.attribType.Global, "cap_influences_max", 0)
geo.setGlobalAttribValue("cap_influences_max", int((W > 1e-5).sum(1).max()))
