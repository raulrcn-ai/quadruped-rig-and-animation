"""Stage 5 of references/blender/rig-build.md: the 7 phases of the four hooves, body still, judged by scripts/common/paw_phases.py.
    blender -b <skin.blend> --python-exit-code 1 --python paw_test.py -- <config.json> <step.json> <ref.json> <out dir> [--no-images]
step.json and ref.json: scripts/common/step_ref.py. Each phase is the pose of the reference on its frame ("phases"), with the body still at "body_offset".
Writes result.json and one close-up per pose (paw_test_sheet.py joins them)."""
import json, math, os, sys
import bpy
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B, step_lib as SL
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); import step_ref as SR
a = sys.argv[sys.argv.index("--") + 1:]; C, D, R = (json.load(open(f, encoding="utf-8")) for f in a[:3]); R = {k: {int(f): v for f, v in d.items()} for k, d in R.items()}; out = os.path.abspath(a[3]); os.makedirs(out, exist_ok=True)
arm, mesh = bpy.data.objects["rig"], bpy.data.objects[C["mesh"]]; L = SL.Legs(arm, C); K = SL.PawSkin(mesh, arm, C); pb = arm.pose.bones; res = []; n_bad = 0
def clear():
    for p in pb: p.location = (0, 0, 0); p.rotation_euler = (0, 0, 0)
rest_out = {k: [n for n, ok in SL.inside(mesh, {b + "." + k[1]: arm.data.bones[b + "." + k[1]].head_local for b in C["legs"][k[0]]["bones"]}).items() if not ok] for k in K.paw}
clear(); B.update(); turns0 = {k: SL.PP.paw_angles([B.y_up(p) for p in (lambda J: (J[1], J[2], J[3], J[5]))(L.joints(*k))]) for k in K.paw}; Q0 = K.S.points(); print("rest lowest", {("%s.%s" % k): round(K.measure(*k, Q0)["lowest_mm"], 1) for k in K.paw})
if "--no-images" not in a:
    sc = bpy.context.scene; cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "ORTHO"; cd.ortho_scale = 1.0; cd.clip_end = 100
    sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True; sc.render.resolution_x = 360; sc.render.resolution_y = 460; arm.hide_render = True
    sc.world = bpy.data.worlds.new("w"); sc.world.color = (.35, .37, .4); sh.background_type = "WORLD"
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -.0005)); fl = bpy.context.object; hide = mesh.vertex_groups.new(name="one_leg"); mk = mesh.modifiers.new("one_leg", "MASK"); mk.vertex_group = "one_leg"
for (t, s) in K.paw:
    g = 1 if s == "L" else -1
    if "--no-images" not in a: hide.remove(range(len(K.S.P))); hide.add([int(i) for i in (K.S.P[:, 0] * g > .02).nonzero()[0]], 1, "REPLACE")
    for ph in SL.PP.PHASES:
        q = SR.leg_at(D, R, t, D["legs"][t]["phases"][ph]); q["dp"], q["dh"] = L.pastern(t, q["dq"], q.get("dh"), q.get("coffin")); clear(); pb["CTL-body"].location.z = D.get("body_offset", 0); ch = L.channels(t, q["dc"], q["dp"], q["dh"], q.get("tip"), q.get("fet")); cut = L.apply(t, s, ch)
        if t == "front": pb["scapula." + s].rotation_euler.x = math.radians(q.get("scapula", 0))
        B.update(); J = L.joints(t, s); an = L.angles(t, s); m = K.measure(t, s, K.S.points()); q4 = [B.y_up(p) for p in (J[1], J[2], J[3], J[5])]; tr = SL.PP.paw_angles(q4); curl = turns0[t, s][1] - tr[1]
        m.update(curl=curl, curl_target=None if q["stance"] else q["curl"], turns=tr, rest_turns=turns0[t, s], hoofed=True, outside=rest_out[t, s], table_out=L.out_of_table(t, s, D["table"]), clipped=cut, reach_mm=L.missed(t, s))
        j = SL.PP.judge(ph, t, m, D["limits"]); bad = [(gr, i, tx) for gr, i, ok, tx in j if not ok]; n_bad += bool(bad)
        res.append(dict(leg=t + "." + s, phase=ph, ok=not bad, bad=bad, reach=round(L.reach(t, s), 3), angles={k: round(v, 1) for k, v in an.items()}, m={k: m[k] for k in ("heights", "lowest_mm", "flipped_pct", "crushed_pct", "curl")}))
        print("%-4s %s.%s %-9s reach %.3f " % ("ok" if not bad else "FAIL", t, s, ph, L.reach(t, s)), " ".join("%s %.0f" % kv for kv in an.items()), bad or "")
        if "--no-images" not in a:
            c = (J[2] + J[3]) / 2; cd.ortho_scale = 1.05; cam.location = (g * 20, (c.y + J[5].y) / 2, .40); cam.rotation_euler = Euler((math.pi / 2, 0, g * math.pi / 2)); sc.render.filepath = os.path.join(out, "%s.%s_%s.png" % (t, s, ph)); bpy.ops.render.render(write_still=True)
json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1); print("PAW TEST %d of %d" % (len(res) - n_bad, len(res)))
