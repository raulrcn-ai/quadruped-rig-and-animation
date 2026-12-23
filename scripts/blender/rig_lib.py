"""Rig, skin and key helpers for Blender 5.x: the pieces that behave differently from Houdini, already proven.

    blender -b --factory-startup --python-exit-code 1 --python rig_lib.py -- --self-test      about 3 s, no file needed
    import sys; sys.path.insert(0, ".../scripts/blender"); import rig_lib as B                inside a script of yours

Verified (Blender 5.2) by the self-test: rest pose, planted hoof, reach, pole, mirror, weights in numpy, curve and loop seam.
World: Z up, the character faces -Y, its left is +X. Metres, degrees at the interface of these functions.
Bone axes: Y along the bone, X = bend, Z = X x Y. A control that translates or pivots uses world axes: a bone that points to +Y
with bend +X has local axes = world axes.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

X = (1.0, 0.0, 0.0)


def update(): bpy.context.view_layer.update()


def save(path):
    """Saves to a new file. Never over the scene that was opened (Blender keeps an older file of the same name as .blend1)."""
    path = os.path.abspath(path)
    if bpy.data.filepath and os.path.normcase(path) == os.path.normcase(os.path.abspath(bpy.data.filepath)): sys.exit("not saved over the open scene: give another output name than " + path)
    bpy.ops.wm.save_as_mainfile(filepath=path)


# ---------------------------------------------------------------- mesh
def clean_mesh(obj, dist=1e-5):
    """Applies the object transform and welds the UV seams of a GLB. UVs are per corner in Blender, so they do not change; the
    custom normals do (they are stored relative to the corner fan) and are written back. Returns a report."""
    bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = obj.data; before = len(me.vertices); n = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get("vector", n); faces = len(me.polygons)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=dist)
    open_edges = sum(1 for e in b.edges if e.is_boundary); volume = b.calc_volume(signed=True); b.to_mesh(me); b.free()
    if len(me.polygons) == faces and len(me.loops) * 3 == len(n): me.normals_split_custom_set(n.reshape(-1, 3).tolist())
    return dict(points=(before, len(me.vertices)), faces=(faces, len(me.polygons)), open_edges=open_edges, volume=volume)   # volume < 0: normals inward


# ---------------------------------------------------------------- bones
def row(name, head, tail, parent=None, connect=False, bend=X, deform=False):
    return dict(name=name, head=Vector(head), tail=Vector(tail), parent=parent, connect=connect, bend=Vector(bend), deform=deform)


def world_row(name, at, parent, size): return row(name, at, Vector(at) + Vector((0, size, 0)), parent)


def mirror_rows(rows):
    """R side by behaviour: bend with the same value, twist and side with the sign flipped (what Symmetrize gives)."""
    m = lambda v: Vector((-v.x, v.y, v.z)); s = lambda n: n[:-2] + ".R" if n and n.endswith(".L") else n
    return [dict(r, name=s(r["name"]), parent=s(r["parent"]), head=m(r["head"]), tail=m(r["tail"]), bend=-m(r["bend"])) for r in rows]


def make_armature(name, rows):
    """A connected bone ignores its location channel and location constraints, with no message: never connect a control that moves."""
    data = bpy.data.armatures.new(name); arm = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for r in rows:
        e = data.edit_bones.new(r["name"]); e.head, e.tail, e.use_deform = r["head"], r["tail"], r["deform"]
        if r["parent"]: e.parent = data.edit_bones[r["parent"]]; e.use_connect = r["connect"]
        y = (e.tail - e.head).normalized(); x = r["bend"] - r["bend"].dot(y) * y
        if x.length < 1e-4: raise ValueError("%s: the bend axis is parallel to the bone" % r["name"])
        e.align_roll(x.normalized().cross(y))
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in arm.pose.bones: p.rotation_mode = "XZY"          # flexion innermost, twist outermost
    return arm


def con(arm, bone, kind, target, **k):
    c = arm.pose.bones[bone].constraints.new(kind); c.target = arm; c.subtarget = target
    for a, v in k.items(): setattr(c, a, v)
    return c


def limit(arm, bone, x=None, y=None, z=None):
    """(min, max) in degrees, or None = free. It cuts the pose and leaves the key as written: clamp before writing."""
    c = arm.pose.bones[bone].constraints.new("LIMIT_ROTATION"); c.owner_space = "LOCAL"; c.use_transform_limit = True
    for a, v in zip("xyz", (x, y, z)):
        if v: setattr(c, "use_limit_" + a, True); setattr(c, "min_" + a, math.radians(v[0])); setattr(c, "max_" + a, math.radians(v[1]))
    return c


# ---------------------------------------------------------------- leg: IK only, reverse foot, optional coffin joint
def leg_rows(tag, bones, points, parent, body, ground, heel, tip, pole, bend=X, sizes=0.05):
    """bones  = deform names, e.g. ["thigh.L", "shin.L", "cannon.L", "pastern.L", "hoof.L"] (paw: the last one is the toes, 4 names)
    points = one joint more than the bones: hip, knee, hock, toe base, [coffin], tip.  tag = "hind.L" (goes into every name)
    ground = under the toe base; heel, tip = the exact contacts; pole = in the plane of the leg, on the side of the bend.
    Chain:  IK-paw > IK-heel > IK-tip > (hoof > IK-pastern at the coffin joint >) IK-ball at the toe base > metapodial (the IK target)
    It is built from the ground up, so what is below a pivot stays still when the pivot turns."""
    P = [Vector(p) for p in points]; n = len(bones); w = lambda k, at, par: world_row("%s_%s" % (k, tag), at, par, sizes); N = lambda k: "%s_%s" % (k, tag)
    R = [row(b, P[i], P[i + 1], parent if i == 0 else bones[i - 1], i > 0, bend, True) for i, b in enumerate(bones)]
    R += [row(N("MCH-IK-up"), P[0], P[1], parent, False, bend), row(N("MCH-IK-low"), P[1], P[2], N("MCH-IK-up"), True, bend), w("MCH-hip", P[0], parent)]
    R += [w("IK-paw", ground, "root"), w("IK-heel", heel, N("IK-paw")), w("IK-tip", tip, N("IK-heel"))]
    if n == 5:
        R += [row(N("MCH-hoof"), P[4], P[5], N("IK-tip"), False, bend), w("IK-pastern", P[4], N("IK-tip")), row(N("MCH-pastern"), P[3], P[4], N("IK-pastern"), False, bend), w("IK-ball", P[3], N("IK-pastern"))]
    else:
        R += [w("IK-toes", P[3], N("IK-tip")), row(N("MCH-toes"), P[3], P[4], N("IK-toes"), False, bend), w("IK-ball", P[3], N("IK-tip"))]
    R += [row(N("MCH-meta"), P[2], P[3], N("IK-ball"), False, bend)]
    R += [w("MCH-pole_frame", (P[0] + Vector(ground)) / 2, body), w("IK-pole", pole, N("MCH-pole_frame"))]      # frame at the exact middle: zero offset at rest
    return R


def leg_constraints(arm, tag, bones):
    """Returns the pole angle that keeps the rest pose (measured, -90 or 90) and its error in mm."""
    N = lambda k: "%s_%s" % (k, tag); D = arm.data.bones; reach = (D[N("MCH-IK-up")].length + D[N("MCH-IK-low")].length) * 0.999
    con(arm, N("MCH-meta"), "LIMIT_DISTANCE", N("MCH-hip"), limit_mode="LIMITDIST_INSIDE", distance=reach)
    con(arm, N("MCH-pole_frame"), "COPY_LOCATION", N("MCH-hip"))                       # MCH-hip, never a bone of the IK chain: dependency cycle
    con(arm, N("MCH-pole_frame"), "COPY_LOCATION", N("IK-paw"), influence=0.5)
    ik = con(arm, N("MCH-IK-low"), "IK", N("MCH-meta"), chain_count=2, use_stretch=False); ik.pole_target = arm; ik.pole_subtarget = N("IK-pole")
    knee = arm.pose.bones[N("MCH-IK-low")]; tries = []
    for a in (-90, 90):
        ik.pole_angle = math.radians(a); update(); tries.append((1000 * (knee.head - knee.bone.head_local).length, a))
    err, a = min(tries); ik.pole_angle = math.radians(a)
    src = ["MCH-IK-up", "MCH-IK-low", "MCH-meta"] + (["MCH-pastern", "MCH-hoof"] if len(bones) == 5 else ["MCH-toes"])
    for b, s in zip(bones, src): con(arm, b, "COPY_TRANSFORMS", N(s))
    update(); return a, err


# ---------------------------------------------------------------- skin in numpy (same result as the Armature modifier, linear)
class Skin:
    def __init__(self, mesh, arm):
        self.mesh, self.arm = mesh, arm; me = mesh.data; self.bones = [b.name for b in arm.data.bones if b.use_deform]
        self.P = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", self.P); self.P = self.P.reshape(-1, 3)
        self.W = np.zeros((len(self.P), len(self.bones))); col = {g.index: self.bones.index(g.name) for g in mesh.vertex_groups if g.name in self.bones}
        for v in me.vertices:
            for g in v.groups:
                if g.group in col: self.W[v.index, col[g.group]] = g.weight
        self.rest = [arm.data.bones[b].matrix_local.inverted() for b in self.bones]

    def write(self, W=None, low=0.005):
        """Cuts below `low`, normalizes and writes the vertex groups of the deform bones (mesh in Object Mode)."""
        W = self.W if W is None else W; W = np.where(W < low, 0, W); s = W.sum(1)
        if (s <= 0).any(): raise ValueError("%d points without weight" % (s <= 0).sum())
        self.W = W / s[:, None]
        for i, b in enumerate(self.bones):
            g = self.mesh.vertex_groups.get(b) or self.mesh.vertex_groups.new(name=b); g.remove(range(len(self.P)))
            for v in np.nonzero(self.W[:, i])[0]: g.add([int(v)], float(self.W[v, i]), "REPLACE")

    def points(self):
        """Deformed points of the current pose, armature space (call after update())."""
        h = np.c_[self.P, np.ones(len(self.P))]; out = np.zeros_like(self.P); s = np.maximum(self.W.sum(1), 1e-9)
        for i, b in enumerate(self.bones): out += self.W[:, i, None] * (h @ np.array(self.arm.pose.bones[b].matrix @ self.rest[i]).T)[:, :3]
        return out / s[:, None]


def bind(mesh, arm):
    """Automatic weights (bone heat); works in -b. The result leaks: clean it by region afterwards."""
    bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO"); s = Skin(mesh, arm); return s, int((s.W.sum(1) < 1e-6).sum())


def y_up(v): return (v[0], v[2], -v[1])          # Blender point -> the world of scripts/common (Y up, the character faces +Z)


def joints_y_up(arm): return {p.name: y_up(arm.matrix_world @ p.head) for p in arm.pose.bones}


# ---------------------------------------------------------------- keys
def write_keys(arm, name, keys, constant=False):
    """keys = {(bone, "rotation_euler" | "location", index): [(frame, value, slope), ...]}, radians and metres, slope per frame, None, or
    (slope in, slope out) where the motion has a corner (touch, lift-off).
    A new action, one curve per channel. With slopes, the handles make the curve the exact cubic Hermite of blocking_lib.curve.
    slope None = AUTO_CLAMPED: it stops at the first and at the last key of a loop, so a cycle always gets slopes."""
    act = bpy.data.actions.new(name); act.use_fake_user = True; ad = arm.animation_data_create(); ad.action = act
    for (bone, channel, index), ks in keys.items():
        fc = act.fcurve_ensure_for_datablock(arm, 'pose.bones["%s"].%s' % (bone, channel), index=index, group_name=bone); fc.keyframe_points.add(len(ks))
        for i, (k, (f, v, s)) in enumerate(zip(fc.keyframe_points, ks)):
            k.co = (f, v); k.interpolation = "CONSTANT" if constant else "BEZIER"
            if s is None: k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"; continue
            k.handle_left_type = k.handle_right_type = "FREE"
            a = (f - ks[i - 1][0]) / 3 if i else 1 / 3; b = (ks[i + 1][0] - f) / 3 if i + 1 < len(ks) else 1 / 3
            si, so = s if isinstance(s, (tuple, list)) else (s, s); k.handle_left, k.handle_right = (f - a, v - si * a), (f + b, v + so * b)
        fc.update()
    slot = ad.action_slot; ad.action = None; ad.action = act; ad.action_slot = slot; return act


def fcurves(arm):
    from bpy_extras import anim_utils
    ad = arm.animation_data; return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves


def at(frame): bpy.context.scene.frame_set(int(math.floor(frame)), subframe=frame - math.floor(frame))


# ---------------------------------------------------------------- self-test: invented measures, no character
def _test():
    bpy.ops.wm.read_factory_settings(use_empty=True); bad = []
    def check(what, value, top): print("%s  %-58s %.4f (max %g)" % ("ok  " if value <= top else "FAIL", what, value, top)); bad.extend([what] if value > top else [])
    hoof = ["thigh.L", "shin.L", "cannon.L", "pastern.L", "hoof.L"]; paw = ["arm.L", "fore.L", "hand.L", "toes.L"]
    A = [(.1, .10, 1.0), (.1, -.08, .72), (.1, .14, .42), (.1, .10, .16), (.1, .04, .07), (.1, -.02, 0)]
    F = [(.1, -.75, .95), (.1, -.60, .70), (.1, -.63, .35), (.1, -.66, .06), (.1, -.74, .01)]
    left = leg_rows("hind.L", hoof, A, "pelvis", "CTL-body", (.1, .03, 0), (.1, .08, 0), A[5], (.1, -.6, .7)) + leg_rows("front.L", paw, F, "pelvis", "CTL-body", (.1, -.66, 0), (.1, -.64, 0), F[4], (.1, 0, .7))
    arm = make_armature("rig", [row("root", (0, 0, 0), (0, .2, 0)), world_row("CTL-body", (0, 0, 1), "root", .2), row("pelvis", (0, .3, 1.05), (0, 0, 1.05), "CTL-body", deform=True)] + left + mirror_rows(left))
    P = arm.pose.bones; rest = lambda n: arm.data.bones[n].head_local; mm = lambda a, b: 1000 * (a - b).length; legs = [("hind", hoof), ("front", paw)]
    for s in "LR":
        for t, bs in legs: a, e = leg_constraints(arm, "%s.%s" % (t, s), [b[:-1] + s for b in bs]); check("pole angle %d of %s.%s keeps the rest, mm" % (a, t, s), e, .01)
    check("rest pose, worst bone, mm", max(mm(p.head, p.bone.head_local) for p in P), .01)
    check("world axes of the pivots", max(abs(arm.data.bones["IK-paw_hind.R"].matrix_local[i][j] - (i == j)) for i in range(3) for j in range(3)), 1e-5)
    P["CTL-body"].location = (.01, .03, -.04); P["IK-pastern_hind.L"].rotation_euler.x = math.radians(-20); P["IK-ball_hind.L"].rotation_euler.x = math.radians(20); update()
    check("hoof still while the body and the pastern move, mm", max(mm(P["hoof.L"].head, rest("hoof.L")), mm(P["hoof.L"].tail, arm.data.bones["hoof.L"].tail_local)), .01)
    check("the fetlock sinks (negative = down), mm", 1000 * (P["pastern.L"].head - rest("pastern.L")).z, -5)
    P["IK-ball_front.L"].rotation_euler.x = math.radians(20); update(); check("toes still while the ball turns, mm", mm(P["toes.L"].tail, arm.data.bones["toes.L"].tail_local), .01)
    P["CTL-body"].location = (0, 0, .4); update(); up, low = P["MCH-IK-up_hind.L"], P["MCH-IK-low_hind.L"]
    check("past the reach: the hock stops at the radius, mm", abs(1000 * ((low.tail - up.head).length - .999 * (up.bone.length + low.bone.length))), .1)
    for p in P: p.location = (0, 0, 0); p.rotation_euler = (0, 0, 0)
    for s, g in (("L", 1), ("R", -1)): q = P["IK-paw_hind." + s]; q.location = (g * .03, -.1, .12); q.rotation_euler = [math.radians(v) for v in (-30, g * 10, g * 8)]; P["IK-ball_hind." + s].rotation_euler.x = .3
    update(); check("mirror: X the same, Y and Z flipped, mm", max(mm(P[b].tail, Vector((-1, 1, 1)) * P[b[:-1] + "R"].tail) for b in hoof), .02)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.07, depth=1.0, location=(.1, .05, .5)); m = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.subdivide(number_cuts=10); bpy.ops.object.mode_set(mode="OBJECT"); clean_mesh(m)
    s, empty = bind(m, arm); check("automatic weights in -b: points without weight", empty, 0); s.write(); update()
    ev = m.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; E = np.array([v.co[:] for v in ev.vertices]); check("skin in numpy against the modifier, mm", 1000 * np.abs(E - s.points()).max(), .01)
    import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); import blocking_lib as BL
    f, v = [1, 5, 10, 14], [0, .5, 0, -.5]; sl = BL.slopes(f, v, period=18); k = [(a, b, float(c)) for a, b, c in zip(f, v, sl)] + [(19, v[0], float(sl[0]))]
    write_keys(arm, "anim_test", {("CTL-body", "location", 2): k}); fc = fcurves(arm)[0]; h = .01
    check("loop seam: speed out of 1 against speed into 19", abs((fc.evaluate(1 + h) - fc.evaluate(1)) / h - (fc.evaluate(19) - fc.evaluate(19 - h)) / h), .01)
    check("curve against blocking_lib.curve", max(abs(fc.evaluate(t) - float(np.ravel(BL.curve(f, v, t, sl, sl, 18))[0])) for t in np.arange(1, 18.9, .25)), 1e-4)
    at(3.5); update(); check("pose at a subframe follows the curve, mm", abs(1000 * (P["CTL-body"].location.z - fc.evaluate(3.5))), .01)
    print("SELF-TEST", "FAILED: " + ", ".join(bad) if bad else "passed"); return not bad


if __name__ == "__main__" and "--self-test" in sys.argv:
    if not _test(): sys.exit(1)
