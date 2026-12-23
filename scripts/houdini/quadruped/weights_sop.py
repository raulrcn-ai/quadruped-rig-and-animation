# Python SOP between Capture Attribute Unpack and Pack: cleans the biharmonic weights (method/deformation.md, "Clean and limit
# the weight per region"). Input 0: mesh with the capture unpacked. Input 1: rest skeleton. Parms: H, skin (JSON).
# Steps, each a ramp and never a dry cut (pieces side limb smooth lower tail clean pads mouth): loose pieces rigid on one joint; upper muzzle without the jaw; side ramp across the
# mid plane; chain weight only near its own chain; smoothing of that band; prune, fill the empty points, normalize; sole ahead
# of the ball joint to the toes (so the ball roll does not push the pads into the floor).
import hou, numpy as np

node = hou.pwd()
geo = node.geometry()
skel = node.inputs()[1].geometry()

def parm(name, default):
    p = node.parm(name)
    return p.eval() if p is not None else default

import json
H = parm("H", 0.4); K = H / 0.4                  # every distance below was tuned at H 0.40 m and scales with H
MOUTH_RAMP, SIDE_RAMP = 0.004 * K, 0.010 * K     # half width of the head/jaw ramp and of the ramp across the mid plane
LIMB_FULL, LIMB_ZERO, HIND_EXTRA = parm("limbFull", 0.075) * H, parm("limbZero", 0.115) * H, 0.005 * K
HEAD_FULL, HEAD_ZERO, EAR_FULL, EAR_ZERO = 0.045 * K, 0.070 * K, 0.020 * K, 0.035 * K
TAIL_FULL, TAIL_ZERO = parm("tailFull", 0.0875) * H, parm("tailZero", 0.1375) * H
BAND_RINGS, SMOOTH_PASSES, PRUNE = 2, 40, 0.01
PAD_BACK, PAD_FRONT, PAD_TOP = 0.012 * K, 0.0, 0.8
SKIN = json.loads(node.parm("skin").unexpandedString() or "{}")
MOUTH_LINE = SKIN.get("mouth_line")              # [[z, y], ...] from the corner to the front; without it the jaw keeps its automatic weight
RIGID = {int(k): v for k, v in SKIN.get("rigid_pieces", {}).items()}   # loose piece -> joint; "mouth" = head or jaw by the mouth line
STEPS = "pieces side limb smooth lower tail clean pads".split() + (["mouth"] if MOUTH_LINE else [])

LIMBS = {side + part: [side + j for j in joints] for side in ("L_", "R_") for part, joints in
         (("front", ("shoulder", "elbow", "carpus", "frontball", "fronttoe")), ("hind", ("hip", "knee", "hock", "hindball", "hindtoe")))}
# chain: (joints whose weight is limited, bones (pairs) the distance is measured to, full, zero)
CHAINS = {}
for sd in ("L_", "R_"):
    fj = [sd + j for j in ("shoulder", "elbow", "carpus", "frontball", "fronttoe")]
    hj = [sd + j for j in ("hip", "knee", "hock", "hindball", "hindtoe")]
    ej = [sd + j for j in ("ear1", "ear2", "ear3", "ear_end")]
    CHAINS[sd + "front"] = (fj, list(zip(fj[:-1], fj[1:])), LIMB_FULL, LIMB_ZERO)
    CHAINS[sd + "hind"] = (hj, list(zip(hj[:-1], hj[1:])), LIMB_FULL + HIND_EXTRA, LIMB_ZERO + HIND_EXTRA)
    CHAINS[sd + "ear"] = (ej, list(zip(ej[:-1], ej[1:])), EAR_FULL, EAR_ZERO)
CHAINS["head"] = (["head", "head_end", "jaw", "jaw_end"], [("head", "head_end"), ("jaw", "jaw_end"), ("head", "jaw")], HEAD_FULL, HEAD_ZERO)
tj = [p.attribValue("name") for p in skel.points() if p.attribValue("name").startswith("tail")]
if tj: CHAINS["tail"] = (tj, list(zip(tj[:-1], tj[1:])), TAIL_FULL, TAIL_ZERO)
HEAD_SET, JAW_SET = ("head", "head_end"), ("jaw", "jaw_end")

COFFIN = [sd + k + "coffin" for sd in ("L_", "R_") for k in ("front", "hind") if any(p.attribValue("name") == sd + k + "coffin" for p in skel.points())]
for c in COFFIN: q = CHAINS[c[:-6]]; q[0].insert(4, c); q[1][3:] = [(q[0][3], c), (c, q[0][5])]; LIMBS[c[:-6]].insert(4, c)

names = list(geo.attribValue("boneCapture_pCaptPath"))
col = {n: k for k, n in enumerate(names)}
J = {p.attribValue("name"): np.array(p.position()) for p in skel.points()}
NP = len(geo.points())
P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
piece = np.array(geo.pointIntAttribValues("pieceId"))
body = int(np.bincount(piece).argmax())
W = np.zeros((NP, len(names)))
for i, pt in enumerate(geo.points()):
    for k, w in zip(pt.attribValue("boneCapture_index"), pt.attribValue("boneCapture_data")):
        if k >= 0: W[i, k] += w
W0 = W.copy()
log = []

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t)

def seg_dist(Q, a, b):
    ab = b - a; t = np.clip((Q - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(Q - (a + t[:, None] * ab), axis=1)

def mouth_y(z):
    zs, ys = zip(*MOUTH_LINE); return np.interp(z, zs, ys)

# neighbours on the mesh (body and pieces alike)
nbr = [set() for _ in range(NP)]
for pr in geo.prims():
    ids = [v.point().number() for v in pr.vertices()]
    for a in ids:
        nbr[a].update(ids)
nbr = [np.array(sorted(s - {i})) for i, s in enumerate(nbr)]

HAIR, TAIL_PIECE = [], []                        # loose hair is not rigid: a mane follows the skin under it, a tail bends along its joints
if "pieces" in STEPS:
    for k in sorted(set(piece) - {body}):
        m = piece == k; c = P[m].mean(0)
        if int(k) not in RIGID and c[1] > J["L_elbow"][1] * 0.6:
            if tj and np.mean(np.min([seg_dist(P[m], J[a], J[b]) for a, b in CHAINS["tail"][1]], axis=0) < TAIL_ZERO) > 0.8 and np.ptp(P[m], axis=0).max() > 0.4 * sum(np.linalg.norm(J[b] - J[a]) for a, b in CHAINS["tail"][1]):
                TAIL_PIECE.append(k); log.append("loose piece %d (%d points) -> along the tail" % (k, int(m.sum()))); continue
            hd, nk = [min(float(np.mean(seg_dist(P[m], J[a], J[b]))) for a, b in s) for s in (CHAINS["head"][1], (("spine3", "chest"), ("chest", "neck1"), ("neck1", "neck2"), ("neck2", "head")))]
            if c[1] > J["L_elbow"][1] and c[2] > J["spine3"][2] and nk < hd:
                HAIR.append(k); log.append("loose piece %d (%d points) -> the skin under it" % (k, int(m.sum()))); continue
        target = RIGID.get(int(k), "head" if c[2] > J["neck2"][2] and c[1] > J["L_elbow"][1] else None)     # eyes and teeth; not the claws of the front paws
        if target == "mouth": target = "head" if (not MOUTH_LINE or c[1] > mouth_y(c[2])) else "jaw"
        if target is None:                       # a loose piece away from the head: the bone it already follows most
            target = names[int(W[m].sum(0).argmax())]
        W[m] = 0; W[m, col[target]] = 1; log.append("loose piece %d (%d points) -> %s" % (k, int(m.sum()), target))

if "mouth" in STEPS:
    # only ahead of the mouth corner (ramp around the first line point): behind it the jaw joint and the throat keep their weights
    front = smoothstep(MOUTH_LINE[0][0] - 0.010 * K, MOUTH_LINE[0][0] + 0.005 * K, P[:, 2])   # ramp, not a cut (a cut at the corner split L from R)
    up = smoothstep(-MOUTH_RAMP, MOUTH_RAMP, P[:, 1] - mouth_y(P[:, 2])) * front * (piece == body)
    jaws = [n for n in JAW_SET if n in col]
    jaw_w = W[:, [col[n] for n in jaws]].sum(1)
    moved = jaw_w * up
    for n in jaws: W[:, col[n]] *= (1 - up)
    W[:, col["head"]] += moved
    log.append("mouth: %d points gave %.1f of jaw weight to the head" % (int(np.sum(moved > 1e-4)), moved.sum()))

if "side" in STEPS:
    for n, k in col.items():
        if n.startswith("L_"): f = smoothstep(-SIDE_RAMP, SIDE_RAMP, P[:, 0])
        elif n.startswith("R_"): f = smoothstep(-SIDE_RAMP, SIDE_RAMP, -P[:, 0])
        else: continue
        W[:, k] *= f
    log.append("side ramp: weight of the other side removed: %.1f" % (W0.sum() - W.sum()))

band = np.zeros(NP, bool)
if "limb" in STEPS:
    taken = {}
    for cname, (joints, bones, full, zero) in CHAINS.items():
        d = np.min([seg_dist(P, J[a], J[b]) for a, b in bones], axis=0)
        f = 1 - smoothstep(full, zero, d)
        f[piece != body] = 1
        band |= (f > 0.01) & (f < 0.99)
        t = 0.0
        for n in [n for n in joints if n in col]:
            t += float((W[:, col[n]] * (1 - f)).sum()); W[:, col[n]] *= f
        taken[cname] = round(t, 1)
    log.append("chain masks: weight taken per chain %s" % taken)

def normalize(W):
    s = W.sum(1, keepdims=True); ok = s[:, 0] > 1e-8; W[ok] /= s[ok]; return ok

def fill_empty(W):
    # points without weight take the mean of their neighbours that have weight, front by front
    ok = W.sum(1) > 1e-8; n0 = int((~ok).sum()); it = 0
    while (~ok).any() and it < 200:
        new = []
        for i in np.where(~ok)[0]:
            nb = nbr[i][ok[nbr[i]]] if len(nbr[i]) else []
            if len(nb): new.append((i, W[nb].mean(0)))
        if not new: break
        for i, w in new: W[i] = w; ok[i] = True
        it += 1
    return n0, int((~ok).sum())

n_empty, n_left = fill_empty(W); normalize(W)
log.append("after masks: %d points without weight filled from neighbours (%d left)" % (n_empty, n_left))

if "smooth" in STEPS and SMOOTH_PASSES > 0 and band.any():
    for _ in range(BAND_RINGS):
        grow = band.copy()
        for i in np.where(band)[0]: grow[nbr[i]] = True
        band = grow
    band &= piece == body
    idx = np.where(band)[0]
    for _ in range(SMOOTH_PASSES):
        avg = np.array([W[nbr[i]].mean(0) if len(nbr[i]) else W[i] for i in idx])
        W[idx] = 0.5 * W[idx] + 0.5 * avg
    log.append("band smoothing: %d points, %d passes" % (len(idx), SMOOTH_PASSES))

fn = np.zeros((NP, 3))
for pr in geo.prims():
    ids = [v.point().number() for v in pr.vertices()]; fn[ids] += np.array(pr.normal()) * pr.intrinsicValue("measuredarea")
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)

if "lower" in STEPS:
    # below the elbow and the knee the skin that wraps the bone belongs to its leg: a thick, short leg kept weight of the trunk
    for sd in ("L_", "R_"):
        for part, up_, a, b in (("front", "shoulder", "elbow", "carpus"), ("hind", "hip", "knee", "hock")):
            fam = [col[sd + n] for n in dict(front=("scapula", "shoulder", "elbow", "carpus", "frontball", "fronttoe"), hind=("hip", "knee", "hock", "hindball", "hindtoe"))[part] if sd + n in col]
            A_, B_ = J[sd + a], J[sd + b]; ab = B_ - A_; q = (P - A_) @ ab / (ab @ ab); v = P - (A_ + np.clip(q, 0, 1)[:, None] * ab); d = np.linalg.norm(v, axis=1)
            up = seg_dist(P, J[sd + up_], A_); trunk = np.min([seg_dist(P, J[x], J[y]) for x, y in (("pelvis", "spine1"), ("spine1", "spine2"), ("spine2", "spine3"), ("spine3", "chest"))], axis=0)
            own = smoothstep(0.0, 0.3, np.einsum("ij,ij->i", fn, v) / np.maximum(d, 1e-9)) * smoothstep(0.05, 0.40, q) * smoothstep(-0.01 * K, 0.02 * K, trunk - d) * smoothstep(-0.01 * K, 0.01 * K, up - d) * (P[:, 0] * J[sd + a][0] > 0) * (d < 0.5 * np.linalg.norm(ab)) * (piece == body)
            for _ in range(6): own = np.where(own > 0, 0.5 * own + 0.5 * np.array([own[nb].mean() if len(nb) else 0 for nb in nbr]), own)
            alien = W.sum(1) - W[:, fam].sum(1); give = alien * own; keep = np.ones(len(names), bool); keep[fam] = False
            W[:, keep] *= (1 - own)[:, None]; f_ = W[:, fam].sum(1, keepdims=True); W[:, fam] += np.where(f_ > 0.05, W[:, fam] / np.maximum(f_, 1e-9), np.eye(len(names))[col[sd + a]][fam]) * give[:, None]
            log.append("lower leg %s%s: %d points gave %.1f of trunk weight back to the leg" % (sd, part, int((give > 0.02).sum()), give.sum()))

if TAIL_PIECE:
    W[np.ix_(piece == body, [col[n] for n in tj])] = 0     # the rump does not follow a tail that is a separate piece
    fill_empty(W); normalize(W)

if "tail" in STEPS and tj:
    # a bushy tail is thicker than the distance of the chain mask, and its middle stayed on the pelvis: from the first tail bone on,
    # the skin that wraps the tail belongs to the tail only, handed from joint to joint along its length
    Q = np.array([J[n] for n in tj]); seg = np.linalg.norm(np.diff(Q, axis=0), axis=1); arc = np.r_[0, np.cumsum(seg)]
    dist, u, rad = np.full(NP, 1e9), np.zeros(NP), np.zeros((NP, 3))
    for k in range(len(Q) - 1):
        ab = Q[k + 1] - Q[k]; s = np.clip((P - Q[k]) @ ab / (ab @ ab), 0, 1); v = P - (Q[k] + s[:, None] * ab); d = np.linalg.norm(v, axis=1); m = d < dist
        dist[m], u[m], rad[m] = d[m], arc[k] + s[m] * seg[k], v[m]
    legs = np.min([seg_dist(P, J[a], J[b]) for c in ("L_hind", "R_hind") for a, b in CHAINS[c][1]], axis=0)
    out = np.einsum("ij,ij->i", fn, rad) / np.maximum(dist, 1e-9)         # the buttock faces the tail, the tail faces away from its axis
    own = smoothstep(0.0, 0.25, out) * smoothstep(-0.02 * K, 0.02 * K, legs - dist) * smoothstep(0.35 * seg[0], 1.25 * seg[0], u) * (piece == body)
    seen = np.zeros(NP, bool); todo = [int(np.where(piece == body, dist + (arc[-1] - u) * 10, 1e9).argmin())]; seen[todo[0]] = True
    while todo:                                                           # only what is joined to the tip
        q = [int(b) for a in todo for b in nbr[a] if not seen[b] and own[b] > 0.02]; seen[q] = True; todo = list(set(q))
    own *= seen
    for _ in range(6): own = np.where(seen, 0.5 * own + 0.5 * np.array([own[nb].mean() if len(nb) else 0 for nb in nbr]), own)
    hat = np.zeros((NP, len(tj))); hat[:, 0] = 1
    for k in range(1, len(tj)):
        h = 0.5 * min(seg[k - 1], seg[k] if k < len(seg) else seg[k - 1]); g_ = smoothstep(arc[k] - h, arc[k] + h, u); hat[:, k] = g_; hat[:, :k] *= (1 - g_)[:, None]
    if TAIL_PIECE: own = np.isin(piece, TAIL_PIECE).astype(float)
    W *= (1 - own)[:, None]; W[:, [col[n] for n in tj]] += hat * own[:, None]
    log.append("tail: %d points handed to the tail joints; median thickness %.3f H" % (int((own > 0.5).sum()), float(np.median(dist[own > 0.5])) / H if (own > 0.5).any() else 0))

if "clean" in STEPS:
    W[W < PRUNE] = 0
    n_empty, n_left = fill_empty(W)
    log.append("prune < %.2f: %d points filled from neighbours (%d left)" % (PRUNE, n_empty, n_left))
normalize(W)

if "pads" in STEPS:
    moved = {}
    for sd in ("L_", "R_"):
        for meta, toe in (("carpus", "frontball"), ("hock", "hindball")):
            jb = J[sd + toe]; m_, t_ = col[sd + meta], col[sd + toe]
            near = (np.linalg.norm(P[:, [0, 2]] - jb[[0, 2]], axis=1) < 0.045 * K) & (piece == body)
            share = smoothstep(jb[2] - PAD_BACK, jb[2] + PAD_FRONT, P[:, 2]) * (1 - smoothstep(PAD_TOP * jb[1], jb[1], P[:, 1])) * near
            give = W[:, m_] * share
            W[:, m_] -= give; W[:, t_] += give
            moved[sd + toe] = int(np.sum(give > 1e-3))
    log.append("pads: points whose metacarpus/metatarsus weight went (in part) to the toes %s" % moved)

for c in COFFIN:
    # the hoof is a rigid box on its own joint: all of it below the coronet, nothing one band above, the rest stays with the pastern
    a_, b_ = [np.array(q, float) for q in (SKIN.get("coronet", {}).get(c[2:-6]) or [[J[c][2], J[c][1]], [J[c][2] + 1.0, J[c][1] + 0.27]])]      # [z, y] at the heel and at the front; default 15 deg through the joint
    n_ = np.array([-(b_ - a_)[1], (b_ - a_)[0]]) / np.linalg.norm(b_ - a_); n_ *= np.sign(n_[1]); up_ = (P[:, [2, 1]] - a_) @ n_; ball_ = c[:-6] + "ball"
    foot = (P[:, 0] * J[c][0] > 0) & (P[:, 1] < J[ball_][1]) & (np.abs(P[:, 2] - J[c][2]) < 0.14 * H) & (piece == body)
    own = np.where(foot, 1 - smoothstep(0.001 * H, 0.021 * H, up_), 0.0); low = [col[c], col[c[:-6] + "toe"]]
    rest = W.copy(); rest[:, col[ball_]] += rest[:, low].sum(1); rest[:, low] = 0; W[foot] = rest[foot] * (1 - own[foot])[:, None]; W[foot, col[c]] = own[foot]
    log.append("hoof %s: %d points rigid, %d in the band of the coronet" % (c, int((own > 0.999).sum()), int(((own > 0.001) & (own <= 0.999)).sum())))

if HAIR:
    bi = np.where(piece == body)[0]
    for k in HAIR:
        hi = np.where(piece == k)[0]
        for a in range(0, len(hi), 400):
            d = np.linalg.norm(P[hi[a:a + 400], None] - P[bi][None], axis=2); q = np.argsort(d, axis=1)[:, :6]; w = 1 / (np.take_along_axis(d, q, 1) + 0.002 * K); w /= w.sum(1, keepdims=True)
            W[hi[a:a + 400]] = np.einsum("ij,ijk->ik", w, W[bi[q]])
        for _ in range(10): W[hi] = 0.5 * W[hi] + 0.5 * np.array([W[nbr[i]].mean(0) if len(nbr[i]) else W[i] for i in hi])
    normalize(W)

PATCH = SKIN.get("patch_rows")                    # weights corrected by hand or by a fit, point by point (rig.json, "skin": {"patch": "file.json"})
if PATCH:
    if PATCH["points"] != NP or max(np.linalg.norm(P[i] - np.array(p)) for i, p, _ in PATCH["rows"]) > 1e-3 * H: raise hou.NodeError("weight patch made for another mesh")
    for i, _, w in PATCH["rows"]:
        W[i] = 0
        for n, v in w.items(): W[i, col[n]] = v
    normalize(W); log.append("weight patch: %d points" % len(PATCH["rows"]))

for i, pt in enumerate(geo.points()):
    ks = np.nonzero(W[i] > 0)[0]
    pt.setAttribValue("boneCapture_index", [int(k) for k in ks])
    pt.setAttribValue("boneCapture_data", [float(W[i, k]) for k in ks])
s = W.sum(1)
log.append("result: %d points, without weight %d, sum outside 0.999-1.001: %d, max influences %d" %
           (NP, int(np.sum(s < 1e-8)), int(np.sum(np.abs(s - 1) > 1e-3)), int((W > 0).sum(1).max())))
node.setComment("\n".join(log))
