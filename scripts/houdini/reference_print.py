"""The rig in its capture suit, in four views, for the video generator (Houdini 22, hython; one render, about 20 s).

    hython reference_print.py <paw_test.json> <out dir> [--eyes 0,1] [--res 1280x720] [--hoof]

Left profile (first and last frame of the video), right profile and the two front 3/4 views, in the rest pose of the rig, with a
long lens. One color per leg, dark above the elbow and the knee, the paw in purple, the toes in the color of the leg; tail in rings, one per joint; a
strip on the back; a wall with squares to measure the camera. --hoof: the cannon (carpus or hock to fetlock) in a dark tone of its
own leg instead of purple: it is long, the four cross in the trot, and one color for all of them mixes the legs up.
--eyes: numbers of the pieces that are eyes (docs/model_report.json).
Writes print_left.png, print_right.png, print_34left.png, print_34right.png, legs.json (colors as rendered, for video_check.py)
and print.json (camera, pixels per metre, and every joint in pixels on each view: the calibration of the marks).
Rules: references/method/generated-reference.md, sections 1 to 3. The rig file is only read.
"""
import argparse
import json
import os
import sys

import hou
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R                                  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("out"); ap.add_argument("--eyes", default=""); ap.add_argument("--res", default="1280x720"); ap.add_argument("--hoof", action="store_true")
A = ap.parse_args(); od = os.path.abspath(A.out).replace("\\", "/"); os.makedirs(od + "/geo", exist_ok=True); RX, RY = [int(v) for v in A.res.split("x")]
R.load(A.config); H = R.H; W0 = R.evaluate({}); P, _ = R.skin(W0); W = R.Wt.copy(); TRI = R.TRI.copy(); JP = {j: R.pos(W0, j) for j in R.JOINTS}
PAL = {"L_front": ((.38, .03, .03), (.95, .32, .32)), "L_hind": ((.03, .05, .32), (.28, .48, 1.)), "R_front": ((.32, .22, 0.), (.88, .72, 0.)), "R_hind": ((.02, .20, .05), (.20, .68, .25))}
CANNON = {"L_front": (.50, .02, .02), "L_hind": (.03, .07, .55), "R_front": (.46, .27, 0.), "R_hind": (0., .27, .07)}
PAW, BODY, DARK, TAIL = (.42, 0., .42), (.62, .62, .62), (.08, .08, .08), ((.15, .15, .15), (.9, .9, .9))
PART = {"shoulder": ("front", 0), "elbow": ("front", 1), "carpus": ("front", 2), "frontball": ("front", 1), "fronttoe": ("front", 1),
        "hip": ("hind", 0), "knee": ("hind", 1), "hock": ("hind", 2), "hindball": ("hind", 1), "hindtoe": ("hind", 1)}

# pieces by connection (eyes), then each triangle split in 4 twice, so that the color edges follow the weights and not the long faces
root = np.arange(len(P))
for _ in range(200):
    m = root[TRI].min(1); new = root.copy(); np.minimum.at(new, TRI.ravel(), np.repeat(m, 3))
    if (new == root).all(): break
    root = new
att = R.shp.findPointAttrib("pieceId"); piece = np.array(R.shp.pointIntAttribValues("pieceId")) if att else root
for _ in range(2 if len(TRI) < 60000 else 1):
    e = np.sort(np.concatenate([TRI[:, [0, 1]], TRI[:, [1, 2]], TRI[:, [2, 0]]]), axis=1); ue, inv = np.unique(e, axis=0, return_inverse=True); n = len(TRI); mid = len(P) + np.arange(len(ue)); inv = inv.ravel()
    x, y, z = mid[inv[:n]], mid[inv[n:2 * n]], mid[inv[2 * n:]]; a, b, c = TRI.T
    P, W = np.vstack([P, P[ue].mean(1)]), np.vstack([W, W[ue].mean(1)]); piece = np.concatenate([piece, piece[ue[:, 0]]]); TRI = np.vstack([np.stack(t, 1) for t in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])
fn = np.cross(P[TRI[:, 1]] - P[TRI[:, 0]], P[TRI[:, 2]] - P[TRI[:, 0]]); N = np.zeros_like(P)
for k in range(3): np.add.at(N, TRI[:, k], fn)
vol = np.einsum("ij,ij->", P[TRI[:, 0]], np.cross(P[TRI[:, 1]], P[TRI[:, 2]])); N *= np.sign(vol) or 1; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

col = {j: i for i, j in enumerate(R.cap)}; dom = W.argmax(1)
names = np.array(R.cap, dtype=object)[dom]
# the legs are cut by the nearest bone, so that each color edge falls on the joint; the weights only say what is leg below the knee and the elbow
par = {}
for pr in R.part["Base.skel"].getEmbeddedGeometry().prims(): v = [q.point().attribValue("name") for q in pr.vertices()]; par.update(zip(v[1:], v))
bones = [(a, b) for b, a in par.items()]; D = []
for a, b in bones:
    ab = JP[b] - JP[a]; u = np.clip((P - JP[a]) @ ab / max(ab @ ab, 1e-12), 0, 1); d = np.linalg.norm(P - JP[a] - u[:, None] * ab, axis=1)
    if a[2:] in ("shoulder", "hip"): d = np.where((u < 0.08) | (d > 0.17 * H), 1e9, d)      # nothing above the shoulder and the hip, nor along the belly
    D.append(np.where(P[:, 0] * JP[a][0] < 0, 1e9, d) if a[1] == "_" else d)
near = np.argmin(D, axis=0)
for k, (a, b) in enumerate(bones):
    if a[1] == "_" and a[2:] in PART:
        m = (near == k) & (P[:, 1] < JP[a][1] + 0.05 * H)
        if a[2:] in ("elbow", "knee"): m &= W[:, [col[a[:2] + q] for q, v in PART.items() if v[0] == PART[a[2:]][0] and a[:2] + q in col]].sum(1) > 0.5      # not the belly beside the leg
        names[m] = a
C = np.tile(BODY, (len(P), 1)).astype(float); side = np.zeros(len(P), int)
back = (P[:, 2] > JP["pelvis"][2] - 0.05 * H) & (P[:, 2] < JP["neck1"][2] + 0.05 * H) & (np.abs(P[:, 0]) < 0.045 * H) & (N[:, 1] > 0.5) & (P[:, 1] > JP["spine2"][1]) & (piece == np.bincount(piece).argmax()); C[back] = DARK
isleg = lambda q: q[2:] in PART and q[1] == "_"
for q in set(names):
    m = names == q
    if isleg(q): lg, lv = PART[q[2:]]; C[m] = (CANNON[q[:2] + lg] if A.hoof else PAW) if lv == 2 else PAL[q[:2] + lg][lv]; side[m] = 1 if q[0] == "L" else 2
    elif q.startswith("tail"): C[m] = TAIL[int("".join(ch for ch in q if ch.isdigit()) or 0) % 2]
    elif "ear" in q and q[1] == "_":
        base = np.array(PAL[q[:2] + "front"][1]); outer = N[:, 0] * (1 if q[0] == "L" else -1) > 0; C[m & outer] = base; C[m & ~outer] = np.minimum(1, .55 + .45 * base)
head = np.isin(names, ["head", "head_end", "jaw", "jaw_end"]); nose = head & (P[:, 2] > P[head, 2].max() - 0.05 * H) & (P[:, 1] > JP["jaw_end"][1]) if head.any() else head; C[nose] = DARK
for k in [int(v) for v in A.eyes.split(",") if v.strip()]:
    m = piece == k
    if m.any(): ctr = P[m].mean(0); C[(np.linalg.norm(P - ctr, axis=1) < 0.04 * H) & head] = (.95, .95, .95); C[m] = (.04, .04, .04)
key = np.round(C * 1000).astype(int) @ np.array([1, 2003, 4012009]); a, b, c = TRI.T; pick = np.where((key[a] == key[b]) | (key[a] == key[c]), a, np.where(key[b] == key[c], b, a)); FC, FS = C[pick], side[pick]


def save(name, tri, pts, fc, nrm=None):
    used, inv = np.unique(tri, return_inverse=True); g = hou.Geometry(); g.addAttrib(hou.attribType.Vertex, "Cd", (1., 1., 1.)); g.createPoints([tuple(map(float, q)) for q in pts[used]]); g.createPolygons([tuple(int(i) for i in t) for t in inv.reshape(tri.shape)])
    if nrm is not None: g.addAttrib(hou.attribType.Point, "N", (0., 1., 0.)); g.setPointFloatAttribValues("N", nrm[used].ravel())
    g.setVertexFloatAttribValues("Cd", np.repeat(fc, tri.shape[1], axis=0).ravel()); g.saveToFile(od + "/geo/%s.bgeo.sc" % name)


for k, nm in enumerate(("body", "legs_L", "legs_R")): save(nm, TRI[FS == k][:, ::-1] if vol > 0 else TRI[FS == k], P, FC[FS == k], N)
length = P[:, 2].max() - P[:, 2].min(); tall = P[:, 1].max(); width = max(1.45 * length, 1.7 * tall * RX / RY); tgt = np.array([0, 0.36 * width * RY / RX, (P[:, 2].max() + P[:, 2].min()) / 2]); far = -4 * H - length
Q = np.array([[0, 1, 2, 3]]); big = 20 * width; save("floor", Q, np.array([[-big, 0, -big], [-big, 0, big], [big, 0, big], [big, 0, -big]]), np.array([[.74, .74, .71]]))
sq = width / 21.6; y0 = tgt[1] + 0.385 * width * RY / RX; pts = [[-big, -H, far], [big, -H, far], [big, big, far], [-big, big, far]]; fcs = [[.47, .49, .52]]; ql = [[0, 1, 2, 3]]
for k in range(-20, 20): i = len(pts); pts += [[k * sq, y0, far + .002 * H], [(k + 1) * sq, y0, far + .002 * H], [(k + 1) * sq, y0 + .9 * sq, far + .002 * H], [k * sq, y0 + .9 * sq, far + .002 * H]]; ql.append([i, i + 1, i + 2, i + 3]); fcs.append([.86] * 3 if k % 2 == 0 else [.55] * 3)
save("wall", np.array(ql), np.array(pts, float), np.array(fcs))

obj = hou.node("/obj"); mt = hou.node("/mat").createNode("principledshader::2.0", "ref_matte"); mt.parm("basecolor_usePointColor").set(1); mt.parmTuple("basecolor").set((1, 1, 1)); mt.parm("rough").set(1); mt.parm("reflect").set(0); O = {}
for nm, extra in (("body", ""), ("legs_L", " ref_fill_L"), ("legs_R", " ref_fill_R"), ("floor", ""), ("wall", "")):
    o = O[nm] = obj.createNode("geo", "ref_" + nm); o.createNode("file").parm("file").set(od + "/geo/%s.bgeo.sc" % nm); o.parm("lightmask").set("ref_key ref_amb" + extra); o.parm("shop_materialpath").set(mt.path())


def light(nm, power): l = obj.createNode("hlight::2.0", nm); l.parm("light_type").set("distant"); l.parm("light_intensity").set(power); return l


def put(parm, f, v): k = hou.Keyframe(); k.setFrame(f); k.setValue(float(v)); k.setExpression("constant()", hou.exprLanguage.Hscript); parm.setKeyframe(k)


sun, fills = light("ref_key", .6), {s: light("ref_fill_" + s, .35) for s in "LR"}; obj.createNode("ambient", "ref_amb").parm("light_intensity").set(.3)
cam = obj.createNode("cam", "ref_cam"); FOC, APE, EL = 200., 41.4214, 3.; dist = width * FOC / APE
for k, v in (("resx", RX), ("resy", RY), ("focal", FOC), ("aperture", APE), ("near", .01), ("far", 1000)): cam.parm(k).set(v)
VIEWS = {"left": 90, "right": -90, "34left": 45, "34right": -45}; INFO = {}
for f, (v, az) in enumerate(VIEWS.items(), 1):
    M = hou.hmath.buildRotate(-EL, az, 0); off = hou.Vector3(0, 0, dist) * M; cp = tgt + np.array(list(off))
    for i, x_ in enumerate("xyz"): put(cam.parm("t" + x_), f, cp[i])
    put(cam.parm("rx"), f, -EL); put(cam.parm("ry"), f, az); put(O["wall"].parm("ry"), f, az); put(sun.parm("rx"), f, -30); put(sun.parm("ry"), f, az + 15)
    for s, l in fills.items(): put(l.parm("light_intensity"), f, .35 if s == ("R" if az > 0 else "L") else 0); put(l.parm("rx"), f, -15); put(l.parm("ry"), f, az)
    inv = np.linalg.inv(np.array(M.asTupleOfTuples())); px = {}
    for j, q in JP.items(): e = np.r_[q - cp, 0] @ inv; px[j] = [round(float(RX / 2 + e[0] / -e[2] * FOC / APE * RX), 1), round(float(RY / 2 - e[1] / -e[2] * FOC / APE * RX), 1)]
    INFO[v] = {"azimuth": az, "joints_px": px}
rop = hou.node("/out").createNode("opengl", "ref_gl"); rop.parm("camera").set(cam.path()); rop.parm("trange").set(1); rop.parmTuple("f").deleteAllKeyframes(); rop.parmTuple("f").set((1, 4, 1)); rop.parm("shadows").set(0); rop.parm("aamode").set("aa8")
rop.parm("vobjects").set("ref_*"); rop.parm("alights").set("ref_key ref_amb ref_fill_*"); rop.parm("picture").set(od + "/geo/v$F.png"); rop.render()
for f, v in enumerate(VIEWS, 1): os.replace(od + "/geo/v%d.png" % f, od + "/print_%s.png" % v)

import matplotlib.image as mi                         # noqa: E402
legs, steps = {}, {}
for lg in PAL:
    im = mi.imread(od + "/print_%s.png" % ("left" if lg[0] == "L" else "right"))[..., :3]; px = INFO["left" if lg[0] == "L" else "right"]["joints_px"]; a, b = ("elbow", "carpus") if "front" in lg else ("knee", "hock"); u = ("shoulder", "elbow") if "front" in lg else ("hip", "knee")
    pick = lambda p, q, t: np.median(im[max(0, int(p[1] + t * (q[1] - p[1])) - 4):int(p[1] + t * (q[1] - p[1])) + 5, max(0, int(p[0] + t * (q[0] - p[0])) - 4):int(p[0] + t * (q[0] - p[0])) + 5].reshape(-1, 3), axis=0)
    m, d = pick(px[lg[:2] + a], px[lg[:2] + b], .5), pick(px[lg[:2] + u[0]], px[lg[:2] + u[1]], .6); legs[lg] = [int(round(v * 255)) for v in m]; steps[lg] = round(float(m.mean() - d.mean()), 2)
json.dump(legs, open(od + "/legs.json", "w")); json.dump({"H": H, "resolution": [RX, RY], "px_per_metre": round(RX / width, 2), "camera": {"target": tgt.round(4).tolist(), "elevation": EL, "width_m": round(width, 4), "focal": FOC, "aperture": APE}, "brightness_step": steps, "views": INFO}, open(od + "/print.json", "w"), indent=1)
low = {k: round(1000 * float(P[(np.isin(names, [k[:2] + j for j, q in PART.items() if q[0] == k[2:]])), 1].min()), 2) for k in PAL}
print("lowest skin of each paw, mm:", low, "| brightness step upper to lower leg:", steps, "(0.2 or more)"); print("4 views, %.0f px per metre; look at them before generating" % (RX / width)); hou.exit(0, suppress_save_prompt=True)
