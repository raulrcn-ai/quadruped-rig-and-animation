"""Shapes to click on every control of a quadruped rig, sized by the skin around it. Run it on the skinned file, before the keys.
    blender -b <skin.blend> --python-exit-code 1 --python control_shapes.py -- <config.json> <out.blend>
Each control gets its own wire mesh, drawn in armature space and written in the space of the bone: the picture on screen is the one computed here.
Rings go around the trunk, neck, head and tail; a frame on the floor is the paw; arcs beside the hoof are its pivots; a small ball is the pole.
Also locks what a control must not do (scale; location of a bone that only turns). Exit 1 if a visible bone has no shape or a shape is buried in the skin."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
cfg, out = sys.argv[sys.argv.index("--") + 1:][:2]; C = json.load(open(cfg, encoding="utf-8")); arm, o = bpy.data.objects["rig"], bpy.data.objects[C["mesh"]]; H = C["H"]; S = B.Skin(o, arm); P = S.P; D = arm.data.bones
col = bpy.data.collections.get("WGT") or bpy.data.collections.new("WGT")
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
col.hide_viewport = col.hide_render = True
TAU = 2 * math.pi


def ring(center, u, v, ru, rv=None, n=32, a0=0.0, a1=TAU):
    rv = rv or ru; c, u, v = Vector(center), Vector(u).normalized(), Vector(v).normalized(); full = abs(a1 - a0 - TAU) < 1e-6; m = n if full else n + 1
    p = [c + u * ru * math.cos(a0 + (a1 - a0) * i / n) + v * rv * math.sin(a0 + (a1 - a0) * i / n) for i in range(m)]; return p, [(i, (i + 1) % m) for i in range(n)]


def join(*parts):
    p, e = [], []
    for q, f in parts: e += [(a + len(p), b + len(p)) for a, b in f]; p += q
    return p, e


def around(bone, t=.5, margin=.022, own=True):
    """Ring across the bone at the fraction t, around the skin that this bone moves (or, own=False, around all the skin there)."""
    b = D[bone]; y = (b.tail_local - b.head_local).normalized(); x = Vector((1, 0, 0)); z = x.cross(y).normalized(); c = b.head_local + (b.tail_local - b.head_local) * t; q = P - np.array(c); half = max(.03 * H / 1.65, b.length * .3)
    near = np.abs(q @ np.array(y)) < half; w = S.W[:, S.bones.index(bone)] > .25 if own else np.ones(len(P), bool); s = q[near & w]
    if len(s) < 6: s = q[near]
    a, d = s @ np.array(x), s @ np.array(z); m = margin * H / 1.65; mid = c + z * float((d.max() + d.min()) / 2) + x * float((a.max() + a.min()) / 2); return ring(mid, x, z, float(np.ptp(a)) / 2 + m, float(np.ptp(d)) / 2 + m)


def shape(bone):
    b = D[bone]; h = b.head_local; k = H / 1.65; side = -1 if bone.endswith(".R") else 1; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); leg = next((L for t, L in C["legs"].items() if "_%s." % t in bone), None)
    if bone == "root":
        y0, y1 = P[:, 1].min(), P[:, 1].max(); c = (0, (y0 + y1) / 2, 0); r = (y1 - y0) / 2 * 1.12; f = c[1] - r; q = [Vector(p) for p in ((-.1 * k, f, 0), (0, f - .18 * k, 0), (.1 * k, f, 0))]; return join(ring(c, X, Y, .5 * k, r, 48), (q, [(0, 1), (1, 2)]))
    if bone == "CTL-body":
        m = np.abs(P[:, 2] - h.z) < .06 * k; m &= (S.W[:, [S.bones.index(n) for n in ("spine1", "spine2", "chest", "pelvis") if n in S.bones]].sum(1) > .4); r = float(np.abs(P[m, 0]).max()) + .11 * k; y0, y1 = float(P[m, 1].min()), float(P[m, 1].max())
        q = [Vector(p) for p in ((-r, y0, h.z), (r, y0, h.z), (r, y1, h.z), (-r, y1, h.z))]; return q, [(0, 1), (1, 2), (2, 3), (3, 0)]
    if bone.startswith("IK-paw"):
        t = Vector(leg["points"][-1]); hl = Vector(leg["heel"]); x = t.x * side; m = .05 * k; w = .115 * k; y0, y1 = t.y - m, hl.y + m; z = .004; q = [Vector(p) for p in ((x - w, y0, z), (x + w, y0, z), (x + w, y1, z), (x - w, y1, z), (x, y0 - .05 * k, z))]; return q, [(0, 4), (4, 1), (1, 2), (2, 3), (3, 0)]
    if bone.startswith("IK-pole"): return join(*[ring(h, a, c, .035 * k, n=16) for a, c in ((X, Y), (Y, Z), (X, Z))])
    if bone.startswith("IK-"):      # pivots that turn about X: arcs in the side plane, outside the leg
        kind = bone[3:].split("_")[0]; r, a0, a1 = {"heel": (.07, -.1, 1.7), "tip": (.07, 1.44, 3.24), "pastern": (.055, -.9, .9), "ball": (.075, 0, TAU), "toes": (.055, 1.2, 3.4)}[kind]
        near = (np.abs(P[:, 1] - h.y) < .08 * k) & (np.abs(P[:, 2] - h.z) < .06 * k) & (P[:, 0] * side > 0); x = side * (float((P[near, 0] * side).max()) + .02 * k); return ring((x, h.y, h.z + (.004 if h.z < .01 else 0)), Y, Z, r * k, n=24, a0=a0, a1=a1)
    if bone.startswith("scapula"):
        c = h.lerp(b.tail_local, .35); q = (np.abs(P[:, 1] - c.y) < .08 * k) & (np.abs(P[:, 2] - c.z) < .08 * k); x = side * (float((P[q, 0] * side).max()) + .025 * k); d = (b.tail_local - h); u = Vector((0, d.y, d.z)).normalized(); return ring((x, c.y, c.z), u, Vector((1, 0, 0)).cross(u), .16 * k, .07 * k)
    if bone.startswith("ear"): return around(bone, .55, .012)
    if bone == "head": return around(bone, .62)
    if bone.startswith(("spine", "chest", "pelvis")):      # an upright ring around the barrel, without the legs and the neck
        y = h.y + (b.tail_local.y - h.y) * (.3 if bone == "chest" else .5); low = min(D[L["bones"][1] + ".L"].head_local.z for L in C["legs"].values()) - .12 * k; m = (np.abs(P[:, 1] - y) < .04 * k) & (P[:, 2] > low); q = P[m]; r = .03 * k
        return ring((0, y, float(q[:, 2].max() + q[:, 2].min()) / 2), X, Z, float(np.abs(q[:, 0]).max()) + r, float(np.ptp(q[:, 2])) / 2 + r, 48)
    return around(bone, .5, .02 if bone.startswith("tail") else .03)


tree = BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]); bad = []; made = 0
def buried(p):
    n = 0
    for d in (Vector((1, .013, .021)), Vector((-.02, 1, .013)), Vector((.017, .011, 1))): hit = tree.ray_cast(p, d); n += bool(hit[0] and hit[1].dot(d) > 0)
    return n == 3
hidden = {b.name for c in arm.data.collections if not c.is_visible for b in c.bones}
for p in arm.pose.bones:
    n = p.name
    if n in hidden: continue
    pts, edges = shape(n); inside = sum(buried(q) for q in pts) / len(pts); M = p.bone.matrix_local.inverted(); me = bpy.data.meshes.new("WGT-" + n); me.from_pydata([M @ q for q in pts], edges, []); w = bpy.data.objects.new("WGT-" + n, me); col.objects.link(w)
    p.custom_shape = w; p.use_custom_shape_bone_size = False; p.custom_shape_wire_width = 2.5 if n in ("root", "CTL-body") or n.startswith("IK-paw") else 1.8; made += 1; p.lock_scale = (True,) * 3
    if n not in ("root", "CTL-body") and not n.startswith(("IK-paw", "IK-pole")): p.lock_location = (True,) * 3
    if n.startswith("IK-pole"): p.lock_rotation = (True,) * 3
    if inside > .5: bad.append("%s %.0f%% buried" % (n, 100 * inside))
bad += ["%s without shape" % p.name for p in arm.pose.bones if p.name not in hidden and not p.custom_shape]
B.save(out); print("SHAPES", made, "bad:", bad)
if bad: sys.exit(1)
