"""Joint angles and places of an action every 1/4 frame, for a graph.  blender -b <blend> --python dump_motion.py -- <config> <action> <out.json>"""
import json, os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B, step_lib as SL
cfg, act, out = sys.argv[sys.argv.index("--") + 1:][:3]; C = json.load(open(cfg)); arm = bpy.data.objects["rig"]; ad = arm.animation_data_create(); ad.action = bpy.data.actions[act]; ad.action_slot = ad.action_suitable_slots[0]; L = SL.Legs(arm, C); N = bpy.context.scene.frame_end; R = []
for i in range(4 * N + 1):
    f = 1 + i / 4; B.at(f); B.update(); d = {"f": f}
    for t in C["legs"]:
        J = L.joints(t, "L"); d[t] = dict(L.angles(t, "L"), **{n: [J[k].y, J[k].z] for k, n in enumerate(("root", "j1", "j2", "fet", "cof", "tip"))})
    d["body"] = arm.pose.bones["chest"].head.z; R.append(d)
json.dump(R, open(out, "w"))
