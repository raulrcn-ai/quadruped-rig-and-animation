"""Quadruped rig from one config, on a cleaned mesh file. Stages 2-3 of references/blender/rig-build.md.
    blender -b <clean mesh.blend> --python-exit-code 1 --python build_rig.py -- <config.json> <out.blend> <bones.json>
config: trunk/left = [name, head, tail, parent, deform]; legs = {tag: bones, points (hip..tip), parent, ground, heel, pole}; limits = {bone: [x, y, z]}
Left only; the right side is mirrored. The bend axis of a leg is the normal of its own IK plane (not plain world X), so the pole keeps the rest."""
import json, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
cfg, out, bones_out = sys.argv[sys.argv.index("--") + 1:][:3]; C = json.load(open(cfg, encoding="utf-8"))
rows = [B.world_row(n, h, p, Vector(t).y - Vector(h).y) if n == "CTL-body" else B.row(n, h, t, p, False, deform=bool(d)) for n, h, t, p, d in C["trunk"]]
left = [B.row(n, h, t, p, False, deform=bool(d)) for n, h, t, p, d in C["left"]]
for tag, L in C["legs"].items():
    P = [Vector(p) for p in L["points"]]; n = (P[1] - P[0]).cross(P[2] - P[1]); n = (n if n.x > 0 else -n).normalized()
    pole = Vector(L["pole"]); pole -= n * (pole - P[0]).dot(n)      # exactly on the plane of the leg, or the rest pose turns
    left += B.leg_rows(tag + ".L", [b + ".L" for b in L["bones"]], P, L["parent"], "CTL-body", L["ground"], L["heel"], P[-1], pole, n, C["H"] * .04)
arm = B.make_armature("rig", rows + left + B.mirror_rows(left)); worst = 0
for tag, L in C["legs"].items():
    for s in "LR":
        a, e = B.leg_constraints(arm, "%s.%s" % (tag, s), ["%s.%s" % (b, s) for b in L["bones"]]); worst = max(worst, e); print("pole", tag, s, a, "%.4f mm" % e)
for b, l in C.get("limits", {}).items():
    for n in ([b] if b in arm.pose.bones else [b + ".L", b + ".R"]): B.limit(arm, n, *l)
B.update(); err = max(1000 * (p.head - p.bone.head_local).length for p in arm.pose.bones); print("REST worst %.4f mm, %d bones, %d deform" % (err, len(arm.pose.bones), sum(b.use_deform for b in arm.data.bones)))
left_c, right_c, mid = arm.data.collections.new("L"), arm.data.collections.new("R"), arm.data.collections.new("C"); mch = arm.data.collections.new("MCH"); mch.is_visible = False; dfl = arm.data.collections.new("deform_legs"); dfl.is_visible = False
legb = {"%s.%s" % (b, s) for L in C["legs"].values() for b in L["bones"] for s in "LR"}
for p in arm.pose.bones:
    n = p.name; (mch if n.startswith("MCH") else dfl if n in legb else left_c if n.endswith(".L") else right_c if n.endswith(".R") else mid).assign(p.bone)
    p.color.palette = "THEME04" if n.endswith(".L") else "THEME01" if n.endswith(".R") else "THEME09"
arm.show_in_front = True; arm.data.display_type = "STICK"
json.dump({b.name: [list(b.head_local), list(b.tail_local)] for b in arm.data.bones if b.use_deform or b.name.startswith(("IK-", "CTL"))}, open(bones_out, "w"))
B.save(out)
if err > .05: sys.exit(1)
