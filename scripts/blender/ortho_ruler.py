"""Orthographic pictures of a still mesh with a ruler in metres: to read joints by eye before writing the bone table.
    blender -b <file.blend> --python ortho_ruler.py -- <mesh> <out dir> <spec.json>
spec: [{"name": "front_leg", "view": "left|right|front|back|top", "box": [a0, b0, a1, b1], "keep_x": [0, 9], "bones": "joints.json"}]
box = the two axes seen (left/right: Y, Z; front/back: X, Z; top: X, Y), metres. keep_x hides the other side of the body.
bones (optional): {"name": [[head], [tail]]}, drawn over the picture. The grid itself is drawn by ortho_grid.py (PIL is not in Blender)."""
import json, math, os, sys
import bpy
from mathutils import Euler
mesh, out, spec = sys.argv[sys.argv.index("--") + 1:][:3]; sc = bpy.context.scene; o = bpy.data.objects[mesh]; os.makedirs(out, exist_ok=True)
TURN = {"left": (90, 0, 90), "right": (90, 0, -90), "front": (90, 0, 0), "back": (90, 0, 180), "top": (0, 0, 0)}
cd = bpy.data.cameras.new("ruler"); cam = bpy.data.objects.new("ruler", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "ORTHO"; cd.clip_end = 100
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True; sh.show_backface_culling = False
for q in bpy.data.objects: q.hide_render = q is not o
for s in json.load(open(spec, encoding="utf-8")):
    a0, b0, a1, b1 = s["box"]; w, h = a1 - a0, b1 - b0; k = 1100 / max(w, h); sc.render.resolution_x, sc.render.resolution_y = int(w * k), int(h * k)
    cd.ortho_scale = max(w, h); v = s["view"]; cam.rotation_euler = Euler([math.radians(t) for t in TURN[v]]); ca, cb = (a0 + a1) / 2, (b0 + b1) / 2
    cam.location = {"left": (20, ca, cb), "right": (-20, ca, cb), "front": (ca, -20, cb), "back": (ca, 20, cb), "top": (ca, cb, 20)}[v]
    t = o
    if "keep_x" in s:
        t = o.copy(); t.data = o.data.copy(); sc.collection.objects.link(t); o.hide_render = True; import bmesh
        b = bmesh.new(); b.from_mesh(t.data); lo, hi = s["keep_x"]; bmesh.ops.delete(b, geom=[x for x in b.verts if not lo <= x.co.x <= hi], context="VERTS"); b.to_mesh(t.data); b.free()
    sc.render.filepath = os.path.join(os.path.abspath(out), s["name"] + ".png"); bpy.ops.render.render(write_still=True)
    if t is not o: bpy.data.objects.remove(t); o.hide_render = False
