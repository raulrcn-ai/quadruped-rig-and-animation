"""Picture of the controls over the character: the viewport overlay does not exist in -b, so the shapes become thin tubes.
    blender -b <blend> --python shapes_picture.py -- <mesh> <out dir> [action frame]"""
import math, os, sys
import bpy
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
a = sys.argv[sys.argv.index("--") + 1:]; arm, o, sc = bpy.data.objects["rig"], bpy.data.objects[a[0]], bpy.context.scene; ad = arm.animation_data_create()
if len(a) > 2: ad.action = bpy.data.actions[a[2]]; ad.action_slot = ad.action_suitable_slots[0]; B.at(float(a[3]))
elif ad: ad.action = None
B.update(); COL = {".L": (.1, .35, 1, 1), ".R": (1, .12, .1, 1)}; hidden = {b.name for c in arm.data.collections if not c.is_visible for b in c.bones}
for p in arm.pose.bones:
    if p.name in hidden or not p.custom_shape: continue
    me = p.custom_shape.data; cu = bpy.data.curves.new("x", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0045; M = arm.matrix_world @ p.matrix
    for e in me.edges:
        s = cu.splines.new("POLY"); s.points.add(1)
        for i, v in enumerate(e.vertices): s.points[i].co = (*(M @ me.vertices[v].co), 1)
    m = bpy.data.materials.new("x"); m.diffuse_color = COL.get(p.name[-2:], (1, .75, 0, 1)); cu.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("x", cu))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "ORTHO"; cd.clip_end = 100; cd.ortho_scale = 3.1; arm.hide_render = True; os.makedirs(a[1], exist_ok=True)
for m in o.data.materials: m.diffuse_color = (.5, .5, .52, 1)
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sc.world = bpy.data.worlds.new("w"); sc.world.color = (.35, .37, .4); sh.background_type = "WORLD"; sc.render.resolution_x, sc.render.resolution_y = 1100, 860
for n, az, el in (("side", 90, 4), ("front34", 40, 14)):
    e = Euler((math.radians(90 - el), 0, math.radians(az))); cam.rotation_euler = e; cam.location = Vector((0, -.02, 1.0)) + e.to_matrix() @ Vector((0, 0, 20)); sc.render.filepath = os.path.abspath(os.path.join(a[1], n + ".png")); bpy.ops.render.render(write_still=True)
