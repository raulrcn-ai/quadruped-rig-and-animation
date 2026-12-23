# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 2-11 (Images). What it does: orthographic render in layers (edges, bones, joints, axes) with a new
#   OpenGL ROP for each view, composited with PIL.
# Where it goes: execute with globals (obj_path, layers, center, width, height, views, out_path, tile).
# New character: nothing is fixed: everything comes through globals.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Orthographic render in layers (each SOP node rendered alone, composited in order), with a new OpenGL ROP for each view.
# Why (Houdini 22.0.466): putting the mesh edges and the bone tubes in one merge made OpenGL draw "capsules" on the
# arms that do not exist in the geometry; and transparency kept geometry from the previous render.
# Use (execute with globals): obj_path (object), layers=[SOP paths, from the back to the front] (layers), center (centre),
# width, height, views, out_path (output .png), tile
import hou, os
from PIL import Image, ImageDraw

DIRS = {"front": (0, 0, 0), "back": (0, 180, 0), "right": (0, 90, 0), "left": (0, -90, 0),
        "top": (-90, 0, 0), "bottom": (90, 0, 0), "persp34": (-20, 35, 0), "persp34b": (-20, -35, 0)}

def render(obj_path, layers, center, width, views, out_path, tile=500, height=None, labels=None):
    obj = hou.node("/obj"); out = hou.node("/out")
    height = height or width
    resx, resy = tile, int(round(tile * height / width))
    cam = obj.node("_cam_views") or obj.createNode("cam", "_cam_views")
    cam.parm("projection").set("ortho"); cam.parm("orthowidth").set(width)
    cam.parm("resx").set(resx); cam.parm("resy").set(resy); cam.parm("far").set(100)
    light = obj.node("_light_views") or obj.createNode("hlight::2.0", "_light_views")
    light.setInput(0, cam); light.parmTuple("t").set((0, 0, 0)); light.parmTuple("r").set((0, 0, 0))
    light.parm("light_type").set("distant"); light.parm("light_intensity").set(0.7)
    amb = obj.node("_amb_views") or obj.createNode("ambient", "_amb_views")
    amb.parm("light_intensity").set(0.45)
    obj_node = hou.node(obj_path)
    disp_before, rend_before = obj_node.displayNode(), obj_node.renderNode()
    others = [n for n in obj.children() if n.type().name() == "geo" and n.path() != obj_path]
    vis_before = {n.path(): n.isDisplayFlagSet() for n in others}
    for n in others: n.setDisplayFlag(False)
    obj_node.setDisplayFlag(True)
    tiles = []
    try:
        for v in views:
            rx, ry, rz = DIRS[v]
            cam.parmTuple("r").set((rx, ry, rz))
            back = hou.Vector3(0, 0, 10) * hou.hmath.buildRotate(rx, ry, rz)
            cam.parmTuple("t").set(tuple(c + b for c, b in zip(center, back)))
            img = Image.new("RGBA", (resx, resy), (222, 222, 218, 255))
            for k, layer in enumerate(layers):
                sop = hou.node(layer)
                sop.setDisplayFlag(True); sop.setRenderFlag(True)
                if out.node("_gl_views"): out.node("_gl_views").destroy()
                rop = out.createNode("opengl", "_gl_views")
                rop.parm("camera").set(cam.path()); rop.parm("trange").set(0)
                rop.parm("tres").set(1); rop.parm("res1").set(resx); rop.parm("res2").set(resy)
                rop.parm("transparency").set(0); rop.parm("shadows").set(0) if rop.parm("shadows") else None
                rop.parm("usetextures").set(0)
                rop.parm("vobjects").set(obj_path)
                rop.parm("alights").set(light.path() + " " + amb.path())
                path_ = out_path.replace(".png", "_%s_%d.png" % (v, k))
                rop.parm("picture").set(path_); rop.render()
                img = Image.alpha_composite(img, Image.open(path_).convert("RGBA"))
                os.remove(path_)
            tiles.append((v, img.convert("RGB")))
    finally:
        disp_before.setDisplayFlag(True); rend_before.setRenderFlag(True)
        for p, f in vis_before.items(): hou.node(p).setDisplayFlag(f)
    W = sum(t.width for _, t in tiles); H = max(t.height for _, t in tiles)
    sheet = Image.new("RGB", (W, H + 22), (40, 40, 40)); d = ImageDraw.Draw(sheet); x = 0
    for i, (v, t) in enumerate(tiles):
        sheet.paste(t, (x, 22)); d.text((x + 6, 4), (labels[i] if labels else v), fill=(255, 255, 255)); x += t.width
    sheet.save(out_path)
    return out_path

if "layers" in globals():
    print(render(obj_path, layers, center, width, views, out_path, globals().get("tile", 500), globals().get("height"), globals().get("labels")))
