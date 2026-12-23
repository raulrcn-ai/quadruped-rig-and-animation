"""Renders an action for review in Blender: one view, one PNG per frame, over a striped floor. Also the pose bench.

    blender -b <copy.blend> --python render_action.py -- <armature> <mesh> <view> <output folder> --height H
            [--action NAME] [--travel M --stride-frames N] [--first 1 --last N] [--res 1280 720]

Same views and options as scripts/houdini/render_action.py. The character faces -Y, +Z is up. Nothing is saved.
Workbench: thin open pieces (whiskers) may drag a vertical shadow; it is the render, not the rig.

Pose bench (inside Blender): evaluate(armature, channels) sets channels from the rest pose and returns the world matrix of
each bone, for scripts/common/blocking_lib.solve (which wants them TRANSPOSED: pass transposed=True). The pose checker also needs
the axes in another order: use pose_world of checker_matrices.py for it.
    W = evaluate(arm, {"IK-foot.L": {"location": (0, 0.02, 0)}, "thigh.L": {"rotation_euler": (0.3, 0, 0)}})
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def evaluate(armature, channels, transposed=False):
    """channels: {bone: {"location" | "rotation_euler" | "rotation_quaternion" | "scale" | custom property: value}}.
    Every other control goes to rest. Take the action off first, or its keys win over the values written here."""
    if armature.animation_data and armature.animation_data.action:
        raise RuntimeError("unlink the action before using the bench (work on a copy)")
    for bone in armature.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    for name, values in channels.items():
        bone = armature.pose.bones[name]
        for channel, value in values.items():
            if hasattr(bone, channel):
                setattr(bone, channel, value)
            else:
                bone[channel] = value
    armature.update_tag()
    bpy.context.view_layer.update()
    done = armature.evaluated_get(bpy.context.evaluated_depsgraph_get())
    world = {b.name: done.matrix_world @ b.matrix for b in done.pose.bones}
    return {n: [list(r) for r in (m.transposed() if transposed else m)] for n, m in world.items()}


def stripe_width(height, travel, cycle):
    """About a quarter of H. With a treadmill, a light + dark pair fits a whole number of times in the travel of a cycle."""
    wanted = 0.25 * height
    if not travel or not cycle:
        return wanted
    total = abs(travel) * cycle
    return total / max(1, round(total / (2 * wanted))) / 2


VIEWS = {  # azimuth from the front (-Y) toward the character's left (+X), elevation, orthographic?
    "side": (90, 3, False), "side_right": (-90, 3, False), "three_quarter": (40, 15, False),
    "front": (0, 0, True), "back": (180, 0, True), "top": (90, 90, True),
}


def main(argv):
    ap = argparse.ArgumentParser(prog="render_action.py")
    ap.add_argument("armature"); ap.add_argument("mesh"); ap.add_argument("view", choices=sorted(VIEWS)); ap.add_argument("out")
    ap.add_argument("--height", type=float, required=True); ap.add_argument("--action")
    ap.add_argument("--travel", type=float, default=0.0); ap.add_argument("--stride-frames", type=float, default=0.0)
    ap.add_argument("--first", type=int, default=1); ap.add_argument("--last", type=int)
    ap.add_argument("--margin", type=float, default=1.35, help="frame width / size of the character")
    ap.add_argument("--texture", action="store_true", help="show the texture of the character")
    ap.add_argument("--res", type=int, nargs=2, default=(1280, 720))
    a = ap.parse_args(argv)
    scene, arm, mesh = bpy.context.scene, bpy.data.objects[a.armature], bpy.data.objects[a.mesh]
    if a.action:
        arm.animation_data_create(); arm.animation_data.action = bpy.data.actions[a.action]
        slots = getattr(arm.animation_data, "action_suitable_slots", None)
        if slots and not arm.animation_data.action_slot:
            arm.animation_data.action_slot = slots[0]
    last = a.last or scene.frame_end
    for o in scene.objects:
        o.hide_render = o is not mesh and (o.parent is not arm or o.type != 'MESH')
    mesh.hide_render = False
    scene.frame_set(a.first)
    ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    corners = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)]); high = Vector([max(c[i] for c in corners) for i in range(3)])
    target, size = (low + high) / 2, high - low

    width, half = stripe_width(a.height, a.travel, a.stride_frames), 4 * a.height
    n = 2 * (int(half / width / 2) + 1)                                    # stripes on each side of the origin
    verts, faces = [], []
    for i in range(-n, n):
        k = len(verts)
        verts += [(-half, i * width, 0), (half, i * width, 0), (half, (i + 1) * width, 0), (-half, (i + 1) * width, 0)]
        faces.append((k, k + 1, k + 2, k + 3))
    data = bpy.data.meshes.new("review_floor"); data.from_pydata(verts, [], faces)
    for name, colour in (("review_light", (0.62, 0.60, 0.55, 1)), ("review_dark", (0.36, 0.35, 0.32, 1))):
        mat = bpy.data.materials.new(name); mat.diffuse_color = colour; data.materials.append(mat)
    for i, poly in enumerate(data.polygons):
        poly.material_index = i % 2
    floor = bpy.data.objects.new("review_floor", data); scene.collection.objects.link(floor)

    azimuth, elevation, ortho = VIEWS[a.view]
    cam_data = bpy.data.cameras.new("review_camera"); cam = bpy.data.objects.new("review_camera", cam_data)
    scene.collection.objects.link(cam); scene.camera = cam
    turn = Euler((math.radians(90 - elevation), 0, math.radians(azimuth)), "XYZ")
    long_side = max(size[0] if a.view in ("front", "back") else size[1], size[2] * a.res[0] / a.res[1], 1e-6)
    frame_width = a.margin * long_side
    cam_data.lens, cam_data.sensor_width = 135.0, 41.4214
    distance = 6 * max(a.height, frame_width) if ortho else frame_width * cam_data.lens / cam_data.sensor_width
    if ortho:
        cam_data.type = "ORTHO"; cam_data.ortho_scale = frame_width
    cam_data.clip_start, cam_data.clip_end = 0.001, 100 * max(1.0, distance)
    cam.rotation_euler = turn; cam.location = target + turn.to_matrix() @ Vector((0, 0, distance))

    scene.render.engine = "BLENDER_WORKBENCH"                              # solid view: no lights or materials needed
    scene.display.shading.light = "STUDIO"; scene.display.shading.color_type = "TEXTURE" if a.texture else "MATERIAL"
    scene.world = bpy.data.worlds.new("review"); scene.world.color = (0.32, 0.36, 0.42); scene.display.shading.background_type = "WORLD"
    arm.hide_render = True
    scene.display.shading.show_shadows = True
    scene.display.shading.show_xray = False; scene.display.shading.show_backface_culling = False
    scene.render.resolution_x, scene.render.resolution_y = a.res; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    missing = []
    for f in range(a.first, last + 1):
        scene.frame_set(f)
        shift = a.travel * (f - a.first)
        floor.location.y = shift % (2 * width)                             # the floor goes back (+Y) with the treadmill
        scene.render.filepath = os.path.join(out, "f%04d.png" % f)
        bpy.ops.render.render(write_still=True)
        if not os.path.exists(scene.render.filepath):
            missing.append(f)
    print("view %s, frames %d-%d, missing %s, stripe %.4f m -> %s" % (a.view, a.first, last, missing, width, out))
    return 1 if missing else 0


if __name__ == "__main__" and "--" in sys.argv:
    code = main(sys.argv[sys.argv.index("--") + 1:])
    if code:
        sys.exit(code)
