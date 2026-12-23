"""Stage 4 of references/blender/rig-build.md: weights of a quadruped made of a body island and loose pieces.
    blender -b <rig.blend> --python-exit-code 1 --python skin_quadruped.py -- <config.json> <out.blend>
The rig file has no mesh parent yet; config "pieces" uses the island numbers (order of the first point of each island):
  body: bone heat on a closed copy; rigid: [island, bone]; closest: islands that take the weights of the nearest body point (mane);
  chain: [island, bones] shared along the bones (tail).
Cleaning: a leg bone keeps weight only on its own side; hoof rigid below the coronet line hoof_z = [z front, y front, z heel, y heel];
the bones of the lower leg get their weights by distance along the leg (a joint bends over its own radius, the shaft stays rigid);
then left and right are averaged through the mirrored nearest point.
Optional: "trunk_hold" gives the skin near the middle (the breast) back to the trunk; "smooth_weights" smooths a box of weights (both explained below)."""
import json, os, sys
import bmesh, bpy, numpy as np
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
cfg, out = sys.argv[sys.argv.index("--") + 1:][:2]; C = json.load(open(cfg, encoding="utf-8")); mesh, arm = bpy.data.objects[C["mesh"]], bpy.data.objects["rig"]; me = mesh.data
S0 = B.Skin(mesh, arm); P = S0.P; names = S0.bones; ix = {b: i for i, b in enumerate(names)}; W = np.zeros((len(P), len(names)))
def tree(points):
    t = KDTree(len(points)); [t.insert(p, i) for i, p in enumerate(points)]; t.balance(); return t
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
# islands
b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); lab = -np.ones(len(P), int); k = 0
for v in b.verts:
    if lab[v.index] >= 0: continue
    st = [v]; lab[v.index] = k
    while st:
        for e in st.pop().link_edges:
            for q in e.verts:
                if lab[q.index] < 0: lab[q.index] = k; st.append(q)
    k += 1
pc = C["pieces"]; body = np.nonzero(lab == pc["body"])[0]
# bone heat on a closed copy of the body, tail bones out
bmesh.ops.delete(b, geom=[v for v in b.verts if lab[v.index] != pc["body"]], context="VERTS"); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
cm = bpy.data.meshes.new("closed"); b.to_mesh(cm); b.free(); co = bpy.data.objects.new("closed", cm); bpy.context.scene.collection.objects.link(co)
chain = [n for _, bs in pc["chain"] for n in bs]
for n in chain: arm.data.bones[n].use_deform = False
sk, empty = B.bind(co, arm); print("bone heat: points without weight", empty)
for n in chain: arm.data.bones[n].use_deform = True
assert np.allclose(sk.P[:len(body)], P[body], atol=1e-6)
for i, n in enumerate(sk.bones): W[body, ix[n]] = sk.W[:len(body), i]
bpy.data.objects.remove(co)
# own side only
legs = {}
for tag, L in C["legs"].items():
    for s, g in (("L", 1), ("R", -1)): legs[tag, s] = ([ix["%s.%s" % (n, s)] for n in L["bones"]], g, L)
x = P[:, 0]
for (tag, s), (cols, g, L) in legs.items(): W[:, cols] *= smooth((g * x + .01) / .04)[:, None]
# lower leg along the bones: joints 2 (carpus/hock), 3 (fetlock), 4 (coffin)
rad = C.get("joint_radius", {"front": [.05, .045, .022], "hind": [.055, .045, .022]})
for (tag, s), (cols, g, L) in legs.items():
    J = np.array(L["points"], float) * [g, 1, 1]; up = J[2] - J[1]; up /= np.linalg.norm(up)
    zone = (lab == pc["body"]) & (g * x > .02) & (P[:, 1] * J[3][1] > 0) & (np.abs(P[:, 1] - J[2][1]) < .35)
    # nested product: below joint 2, of that below 3, of that below 4
    def below(j):
        a, c = J[j] - J[j - 1], J[j + 1] - J[j]; n = a / np.linalg.norm(a) + c / np.linalg.norm(c); n /= np.linalg.norm(n); return smooth(.5 + (P - J[j]) @ n / (2 * rad[tag][j - 2]))
    z0, y0, z1, y1 = L["hoof_z"]; line = z0 + (P[:, 1] - y0) * (z1 - z0) / (y1 - y0)
    b2, b3, b4 = below(2), below(3), smooth((line + rad[tag][2] - P[:, 2]) / rad[tag][2]); f = np.stack([0 * b2, 1 - b2, b2 * (1 - b3), b2 * b3 * (1 - b4), b2 * b3 * b4], 1)
    # hand over from bone heat to the profile in the upper third of the second bone
    t = ((P - J[1]) @ up) / np.linalg.norm(J[2] - J[1]); lo, hi = C.get("handover", {"front": [.25, .55], "hind": [.35, .65]})[tag]; m = smooth((t - lo) / (hi - lo)) * zone
    target = np.zeros_like(W); target[:, cols] = f; W = W * (1 - m[:, None]) + target * m[:, None]
    W[:, cols[2:]] *= np.where(t < lo, 0, 1)[:, None]                    # no cannon or hoof weight above
# trunk skin that the limbs must not carry (the breast between the forelegs), then a local smoothing of the weights
def neighbours():
    e = np.array([x.vertices[:] for x in me.edges]); return np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
def box(d): return smooth((P[:, 2] - d["z"][0]) / d.get("fade", .06) + .5) * smooth((d["z"][1] - P[:, 2]) / d.get("fade", .06) + .5) * smooth((d["y"][1] - P[:, 1]) / d.get("fade", .06) + .5) * smooth((P[:, 1] - d["y"][0]) / d.get("fade", .06) + .5) * (lab == pc["body"])
for d in C.get("trunk_hold", []):          # {"from": bones, "to": bone, "x": [held, free], "y": [..], "z": [..]}: |x| below the first = trunk, above the second = limb
    cols = [ix[n] for b0 in d["from"] for n in ([b0] if b0 in ix else [b0 + ".L", b0 + ".R"])]; h = box(d) * (1 - smooth((np.abs(x) - d["x"][0]) / (d["x"][1] - d["x"][0])))
    give = W[:, cols] * h[:, None]; W[:, cols] -= give; W[:, ix[d["to"]]] += give.sum(1)
i0, i1 = neighbours(); deg = np.maximum(np.bincount(i0, minlength=len(P)), 1)
for d in C.get("smooth_weights", []):      # {"y": [..], "z": [..], "times": n}
    h = (box(d) * .5)[:, None]
    for _ in range(d["times"]):
        A = np.zeros_like(W); np.add.at(A, i0, W[i1]); W = W * (1 - h) + A / deg[:, None] * h
# left and right the same
W[body] /= np.maximum(W[body].sum(1), 1e-9)[:, None]; sw = [ix[n[:-2] + (".R" if n.endswith(".L") else ".L")] if n[-2:] in (".L", ".R") else i for i, n in enumerate(names)]
t = tree(P[body]); M = np.zeros((len(body), len(names)))
for r, p in enumerate(P[body]):
    near = t.find_n((-p[0], p[1], p[2]), 3); w = np.array([1 / (d + 1e-5) for _, _, d in near]); M[r] = (W[body[[i for _, i, _ in near]]][:, sw] * (w / w.sum())[:, None]).sum(0)
W[body] = (W[body] + M) / 2
# loose pieces
for i, n in pc["rigid"]: W[lab == i] = 0; W[lab == i, ix[n]] = 1
for i in pc["closest"]:
    for v in np.nonzero(lab == i)[0]:
        near = t.find_n(P[v], 6); w = np.array([1 / (d + .003) ** 2 for _, _, d in near]); W[v] = (W[body[[i for _, i, _ in near]]] * (w / w.sum())[:, None]).sum(0)
for i, bs in pc["chain"]:
    v = np.nonzero(lab == i)[0]; H = np.array([arm.data.bones[n].head_local for n in bs] + [arm.data.bones[bs[-1]].tail_local]); q = P[v]; best = np.full(len(v), 9e9); u = np.zeros(len(v))
    for j in range(len(bs)):
        d = H[j + 1] - H[j]; s = np.clip((q - H[j]) @ d / (d @ d), 0, 1); r = np.linalg.norm(q - H[j] - s[:, None] * d, axis=1); c = r < best; best[c], u[c] = r[c], j + s[c]
    W[v] = 0                                                              # quadratic B-spline along the chain: three bones per point, no crease
    for j in range(len(bs)):
        a = np.abs(u - (j + .5)); W[v, ix[bs[j]]] = np.where(a < .5, .75 - a * a, np.where(a < 1.5, .5 * (1.5 - a) ** 2, 0))
# up to 4 influences, write
o = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < o, 0, W); s = B.Skin(mesh, arm); s.write(W)
mesh.parent = arm; md = mesh.modifiers.new("Armature", "ARMATURE"); md.object = arm; B.save(out); print("influences max", int((s.W > 0).sum(1).max()), "saved")
