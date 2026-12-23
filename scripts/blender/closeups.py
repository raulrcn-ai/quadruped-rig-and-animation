"""Close-ups of folds: blender -b <blend> --python closeups.py -- <mesh> <action> <out dir> <spec.json>
spec: [[name, frame, view azimuth (0 front, 90 left, 180 back), elevation, [x, y, z], width m], ...]. Also prints the flipped / crushed faces of the whole skin."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
m, act, out, spec = sys.argv[sys.argv.index("--") + 1:][:4]; arm, o, sc = bpy.data.objects["rig"], bpy.data.objects[m], bpy.context.scene; ad = arm.animation_data_create(); ad.action = bpy.data.actions[act]; ad.action_slot = ad.action_suitable_slots[0]; os.makedirs(out, exist_ok=True)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "ORTHO"; cd.clip_end = 100; arm.hide_render = True
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True; sc.world = bpy.data.worlds.new("w"); sc.world.color = (.35, .37, .4); sh.background_type = "WORLD"; sc.render.resolution_x = sc.render.resolution_y = 640
for n, f, az, el, p, w in json.load(open(spec)):
    B.at(f); e = Euler((math.radians(90 - el), 0, math.radians(az))); cam.rotation_euler = e; cam.location = Vector(p) + e.to_matrix() @ Vector((0, 0, 20)); cd.ortho_scale = w; sc.render.filepath = os.path.abspath(os.path.join(out, n + ".png")); bpy.ops.render.render(write_still=True)
K = B.Skin(o, arm); o.data.calc_loop_triangles(); T = np.array([t.vertices[:] for t in o.data.loop_triangles]); own = K.W.argmax(1)[T[:, 0]]
def nr(P): q = P[T]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a
N0, A0 = nr(K.P); R0 = np.array([np.array(r)[:3, :3] for r in K.rest])
for f in range(1, sc.frame_end + 1, 2):
    B.at(f); B.update(); Q = K.points(); N, A = nr(Q); R = np.array([np.array(arm.pose.bones[b].matrix)[:3, :3] for b in K.bones]); t = np.einsum("nij,njk,nk->ni", R[own], R0[own], N0); fl = (t * N).sum(1) < 0; cr = A < .2 * A0
    w = {}
    for i in np.nonzero(fl | cr)[0]: w[K.bones[own[i]]] = w.get(K.bones[own[i]], 0) + 1
    print("SKIN f%d flipped %.2f%% crushed %.2f%%" % (f, 100 * fl.mean(), 100 * cr.mean()), w)
