"""One table for a step cycle, keys or in-betweens (method/blocking.md E5, method/polish.md). Reads the ACTION, not the numbers it was made from.
    blender -b <file.blend> --python clip_check.py -- <config.json> <step.json> <ref.json> <action> <out.json> [--sub 1|4] [--frames keys|all]
Leg angles are compared with the marks of the near leg; the far leg with the same marks half a cycle later."""
import json, math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B, step_lib as SL
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); import step_ref as SR
a = sys.argv[sys.argv.index("--") + 1:]; C, D, R = (json.load(open(f, encoding="utf-8")) for f in a[:3]); R = {k: {int(f): v for f, v in d.items()} for k, d in R.items()}
opt = lambda n, d: a[a.index(n) + 1] if n in a else d; sub = int(opt("--sub", 1)); N = D["cycle"]; arm, mesh = bpy.data.objects["rig"], bpy.data.objects[C["mesh"]]; act = bpy.data.actions[a[3]]
ad = arm.animation_data_create(); ad.action = act; ad.action_slot = ad.action_suitable_slots[0]; L = SL.Legs(arm, C); K = SL.PawSkin(mesh, arm, C); lim = D["limits"]
fs = [f for h in (0, N // 2) for f in [k + h for k in D["keys"]]] if opt("--frames", "all") == "keys" else [1 + i / sub for i in range(N * sub)]
fail, note, row = [], [], {}; wr = SL.wrap; legs = [(t, s) for t in C["legs"] for s in "LR"]; hist = {}; curls = {k: [] for k in legs}; worst = {}
def top(k, v, f): worst[k] = max(worst.get(k, (-1e9, 0)), (v, f))
def bones(): return {p.name: (arm.matrix_world @ p.matrix).copy() for p in arm.pose.bones if p.bone.use_deform}
par = {p.name: p.parent.name for p in arm.pose.bones if p.bone.use_deform and p.parent and p.parent.bone.use_deform}; prev = first = None
for f in fs:
    B.at(f); B.update(); Q = K.S.points(); W = bones()
    for (t, s) in legs:
        g = f if s == "L" else f + N / 2; S = D["legs"][t]; q = SR.leg_at(D, R, t, g); J = L.joints(t, s); P = [np.array((v.y, v.z)) for v in J]; r = L.P[t]; m = K.measure(t, s, Q); n = "%s.%s" % (t, s)
        for x in L.out_of_table(t, s, D["table"]): fail.append("E5.1 %s f%g %s" % (n, f, x))
        if L.missed(t, s) > 1: fail.append("reach %s f%g %.1f mm short" % (n, f, L.missed(t, s)))
        top("reach " + n, L.reach(t, s), f); an = L.angles(t, s); top(("elbow " if t == "front" else "stifle ") + n, an["elbow" if t == "front" else "stifle"], f)
        dc = wr(SL.ang(P[2], P[3]) - SL.ang(r[2], r[3])); dq = wr(SL.ang(P[3], P[5]) - SL.ang(r[3], r[5])); curls[t, s].append((f, wr(dq - dc)))
        for nm, v, w in (("cannon", dc, q["dc"]), ("fetlock-toe", dq, q["dq"])):
            top("marks %s %s" % (nm, t), abs(wr(v - w)), f)
            if abs(wr(v - w)) > 12: fail.append("E5.9 %s f%g %s %.0f deg off the marks" % (n, f, nm, wr(v - w)))
        if q["stance"]:
            pv = np.array(L.heel[t]) if q["dh"] < 0 else r[5]; got = arm.pose.bones[("IK-heel_" if q["dh"] < 0 else "IK-tip_") + n].head; want = pv + np.array(q["tip"]) - r[5]; sl = 1000 * float(np.hypot(got.y - want[0], got.z - want[1])); top("slide mm " + n, sl, f)
            if sl > D.get("slip_mm", 7.5): fail.append("E5.6 %s f%g pivot %.1f mm off the floor line" % (n, f, sl))
            ph = "tips" if q["dh"] > 3 else "any" if q["dh"] < -.5 else "all"; h = m["heights"]; v = {"tips": m["lowest_mm"], "any": min(h.values()), "all": max(h.values())}[ph]
            top("gap mm " + n, v, f)
            if v > lim["gap_mm"]: fail.append("E5.6 %s f%g %s in the air %.1f mm" % (n, f, ph, v))
        else:
            z = SL.PP.z_shape(SL.PP.paw_angles([B.y_up(p) for p in (J[1], J[2], J[3], J[5])]), SL.PP.paw_angles([(0, y, -x) for x, y in (r[1], r[2], r[3], r[5])]), "mid_swing", True)
            if t == "front" and z and an["carpus"] < 175: fail.append("E5.10 %s f%g Z" % (n, f))
            row.setdefault("air " + n, []).append((f, round(m["lowest_mm"], 1)))
        top("into the floor mm " + n, -m["lowest_mm"], f)
        if m["lowest_mm"] < -D.get("floor_mm", 2.0): fail.append("E5.6 %s f%g %.1f mm into the floor" % (n, f, -m["lowest_mm"]))
        for k in ("flipped_pct", "crushed_pct"):
            top(k + " " + t, m[k], f)
            if m[k] > lim[k]: fail.append("skin %s f%g %s %.2f" % (n, f, k, m[k]))
    H = [arm.pose.bones[b] for b in D["tail"]["bones"]]; d = H[-1].tail - H[0].head; r0 = H[0].parent.matrix.to_3x3() @ H[0].parent.bone.matrix_local.to_3x3().inverted(); d = r0.inverted() @ d
    row.setdefault("tail", []).append((math.degrees(math.atan2(d.x, math.hypot(d.y, d.z))), math.degrees(math.atan2(d.z, d.y)), sum(math.degrees(h.rotation_euler.x) for h in H[1:]), sum(math.degrees(h.rotation_euler.z) for h in H[1:])))
    if prev:
        for b, p in par.items():
            e = math.degrees(((prev[p].to_3x3().inverted() @ prev[b].to_3x3()).inverted() @ (W[p].to_3x3().inverted() @ W[b].to_3x3())).to_quaternion().angle); e = min(e, 360 - e) / (f - fp); top("speed deg/frame " + b[:-2] if b[-2:] in (".L", ".R") else "speed deg/frame " + b, e, f)
    prev, fp = W, f; first = first or W
B.at(N + 1); B.update(); e = bones(); loop = max(1000 * (e[b].translation - first[b].translation).length for b in e)
if loop > .05: fail.append("loop: frame %d differs from 1 by %.2f mm" % (N + 1, loop))
for k, v in curls.items():
    x = [c for _, c in v]; need = 15 if k[0] == "front" else 12.5
    if max(x) - min(x) < need: fail.append("E5.8 %s.%s toe base moves only %.0f" % (k + (max(x) - min(x),)))
T = np.array(row.pop("tail")); swing = np.ptp(T[:, :2], axis=0); bend = np.ptp(T[:, 2:], axis=0)
if swing.max() < 12 or bend.max() < 8: fail.append("tail: swing %s bend %s" % (swing.round(1), bend.round(1)))
fc = B.fcurves(arm); essential = ["IK-%s_%s.%s" % (k, t, s) for k in ("paw", "heel", "tip", "pastern", "ball") for t, s in legs]
for b in essential:
    if not any('"%s"' % b in c.data_path and np.ptp([k.co[1] for k in c.keyframe_points]) > 1e-4 for c in fc): fail.append("E5.4 %s does not move" % b)
print("CLIP", a[3], "samples", len(fs), "| tail swing side %.1f up %.1f bend up %.1f side %.1f | loop %.4f mm" % (*swing, *bend, loop))
for k in sorted(worst): print("  %-34s %8.2f  f%g" % (k, *worst[k]))
print("FAILS %d" % len(fail)); [print("  ", x) for x in fail[:40]]
json.dump(dict(action=a[3], fails=fail, worst={k: [round(float(v[0]), 3), v[1]] for k, v in worst.items()}, air=row, tail=dict(side=float(swing[0]), up=float(swing[1]), bend_up=float(bend[0]), bend_side=float(bend[1])), loop_mm=loop), open(a[4], "w"), indent=1)
