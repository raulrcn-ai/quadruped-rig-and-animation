"""Skin of a region over an action: how much the faces shrink, stretch and fold.  blender -b <blend> --python region_skin.py -- <mesh> <action> <regions.json> <out.json>
regions: {name: {"x": [..], "y": [..], "z": [..]}} at rest, metres. Prints the worst frame of each: faces turned over, area ratio (1% and 99%), folds
(edges whose angle closes by more than 50 degrees against the rest)."""
import json, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
m, act, reg, out = sys.argv[sys.argv.index("--") + 1:][:4]; arm, o = bpy.data.objects["rig"], bpy.data.objects[m]; ad = arm.animation_data_create(); ad.action = bpy.data.actions[act]; ad.action_slot = ad.action_suitable_slots[0]
S = B.Skin(o, arm); me = o.data; me.calc_loop_triangles(); T = np.array([t.vertices[:] for t in me.loop_triangles]); P = S.P; R0 = [np.array(r)[:3, :3] for r in S.rest]; own = S.W.argmax(1)[T[:, 0]]
def nr(Q): q = Q[T]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a
ed = {}
for f, t in enumerate(T):
    for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): ed.setdefault((min(a, b), max(a, b)), []).append(f)
E = np.array([v for v in ed.values() if len(v) == 2]); opp = lambda Q: Q[T].mean(1)
def dih(N, Q): c = opp(Q); a = np.degrees(np.arccos(np.clip((N[E[:, 0]] * N[E[:, 1]]).sum(1), -1, 1))); return a * np.sign(((c[E[:, 1]] - c[E[:, 0]]) * N[E[:, 0]]).sum(1))      # + = concave
N0, A0 = nr(P); D0 = dih(N0, P); c = opp(P); regs = json.load(open(reg)); sel = {k: np.all([(c[:, i] >= r["xyz"[i]][0]) & (c[:, i] <= r["xyz"[i]][1]) for i in range(3) if "xyz"[i] in r], 0) for k, r in regs.items()}; res = {k: [] for k in regs}
for f in np.arange(1, bpy.context.scene.frame_end + 1):
    B.at(float(f)); B.update(); Q = S.points(); N, A = nr(Q); R = np.array([np.array(arm.pose.bones[b].matrix)[:3, :3] for b in S.bones]); t = np.einsum("nij,njk,nk->ni", R[own], np.array(R0)[own], N0); flip = (t * N).sum(1) < 0; D = dih(N, Q) - D0
    for k, s in sel.items(): e = s[E[:, 0]]; g = A[s] / A0[s]; res[k].append([int(f), int(flip[s].sum()), float(np.percentile(g, 1)), float(np.percentile(g, 99)), int((D[e] > 50).sum()), float(np.abs(np.log(g)).mean())])
for k, r in res.items(): r = np.array(r); print("REGION %-8s faces %d | turned max %d | area 1%% %.2f 99%% %.2f | folds max %d (f%d) sum %d | mean strain %.3f" % (k, sel[k].sum(), r[:, 1].max(), r[:, 2].min(), r[:, 3].max(), r[:, 4].max(), r[r[:, 4].argmax(), 0], r[:, 4].sum(), r[:, 5].mean()))
json.dump(res, open(out, "w"))
