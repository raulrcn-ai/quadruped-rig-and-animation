"""Renders a recorded action for review: one view, one PNG per frame, over a striped floor.

    hython render_action.py <scene.hip> <skin SOP> <view> <output folder> --height H [--travel M --stride-frames N]
                            [--first 1 --last N] [--res 1280 720] [--target x y z]

scene       opened in memory and never saved
skin SOP    the node with the deformed mesh of the recorded clip (for example /obj/char/anim_walk_skin)
view        side (from the character's left), side_right, front, back, top (orthographic) or three_quarter
--height    height of the character (H of the scale card): sizes the camera, the floor and the stripes
--travel    treadmill speed, metres per frame, for a cycle in place: the stripes slide back with it, so a planted paw
            must stay still on its stripe. Leave it out for a clip that travels
--stride-frames  frames of one cycle: the stripe width is chosen so that the pattern closes with the loop. Without it,
            the floor jumps at the seam of the MP4 (references/cases.md, RAC)

Houdini 22 without a window renders one range per process: call the script once per view. The character faces +Z.
Join the frames: ffmpeg -framerate <fps> -i <folder>/f%04d.png -pix_fmt yuv420p out.mp4
"""
import argparse
import math
import os
import sys


def stripe_width(height, travel, cycle):
    """About a quarter of H. With a treadmill, a light + dark pair fits a whole number of times in the travel of a cycle."""
    wanted = 0.25 * height
    if not travel or not cycle:
        return wanted
    total = abs(travel) * cycle
    return total / max(1, round(total / (2 * wanted))) / 2


VIEWS = {  # direction the camera looks from (azimuth from +Z toward +X, elevation), projection
    "side": (90, 3, "perspective"), "side_right": (-90, 3, "perspective"), "three_quarter": (40, 15, "perspective"),
    "front": (0, 0, "ortho"), "back": (180, 0, "ortho"), "top": (90, 90, "ortho"),
}


def main():
    ap = argparse.ArgumentParser(description="review render of a recorded action")
    ap.add_argument("scene"); ap.add_argument("skin"); ap.add_argument("view", choices=sorted(VIEWS)); ap.add_argument("out")
    ap.add_argument("--height", type=float, required=True)
    ap.add_argument("--travel", type=float, default=0.0); ap.add_argument("--stride-frames", type=float, default=0.0)
    ap.add_argument("--first", type=int, default=1); ap.add_argument("--last", type=int)
    ap.add_argument("--res", type=int, nargs=2, default=(1280, 720)); ap.add_argument("--target", type=float, nargs=3)
    a = ap.parse_args()
    if a.travel and not a.stride_frames:
        print("WARNING: --travel without --stride-frames: the floor may jump at the seam of the loop")
    import hou
    if hou.isUIAvailable(): sys.exit("run it with hython: it replaces the scene that is open")
    hou.hipFile.load(a.scene.replace("\\", "/"), suppress_save_prompt=True, ignore_load_warnings=True)
    if "/obj/" in a.skin:                      # Git Bash on Windows turns /obj/... into C:/Program Files/Git/obj/...
        a.skin = a.skin[a.skin.index("/obj/"):]
    skin = hou.node(a.skin)
    if skin is None:
        sys.exit("no node %s in the scene" % a.skin)
    last = a.last or int(hou.playbar.playbackRange()[1])
    obj, char = hou.node("/obj"), skin.parent()
    while char.type().category().name() != "Object":
        char = char.parent()
    skin.setDisplayFlag(True); skin.setRenderFlag(True)
    hou.setFrame(a.first)
    box = skin.geometry().boundingBox()
    if skin.errors() or not box.isValid():
        sys.exit("%s does not cook: %s" % (a.skin, skin.errors()))
    target = hou.Vector3(a.target) if a.target else box.center()

    width = stripe_width(a.height, a.travel, a.stride_frames)
    floor = obj.createNode("geo", "review_floor")
    grid = floor.createNode("grid"); grid.parmTuple("size").set((8 * a.height, 8 * a.height))
    grid.parm("rows").set(401); grid.parm("cols").set(5)
    paint = floor.createNode("attribwrangle", "sliding_stripes"); paint.setInput(0, grid); paint.parm("class").set("point")
    paint.parm("snippet").set(
        "// Stripes that slide back at the treadmill speed: a planted paw must stay still on its stripe.\n"
        "float treadmillShift = %.8f * (@Frame - %d);\n"
        "int stripeIndex = int(floor((@P.z + treadmillShift) / %.8f));\n"
        "@Cd = (stripeIndex %% 2 == 0) ? set(0.62, 0.60, 0.55) : set(0.40, 0.39, 0.36);\n" % (a.travel, a.first, width))
    paint.setDisplayFlag(True); paint.setRenderFlag(True)

    azimuth, elevation, kind = VIEWS[a.view]
    cam = obj.createNode("cam", "review_camera")
    turn = hou.hmath.buildRotate(-elevation, azimuth, 0)
    size = box.sizevec()
    long_side = max(size[0] if a.view in ("front", "back") else size[2], size[1] * a.res[0] / a.res[1], 1e-6)
    frame_width = 1.35 * long_side
    focal, aperture = 135.0, 41.4214
    distance = frame_width * focal / aperture if kind == "perspective" else 6 * max(a.height, frame_width)
    cam.parmTuple("t").set(tuple(target + hou.Vector3(0, 0, distance) * turn)); cam.parmTuple("r").set((-elevation, azimuth, 0))
    cam.parm("focal").set(focal); cam.parm("aperture").set(aperture)
    if kind == "ortho":
        cam.parm("projection").set("ortho"); cam.parm("orthowidth").set(frame_width)
    cam.parm("resx").set(a.res[0]); cam.parm("resy").set(a.res[1]); cam.parm("near").set(0.001); cam.parm("far").set(100 * max(1.0, distance))
    sun = obj.createNode("hlight::2.0", "review_sun"); sun.parm("light_type").set("distant"); sun.parm("light_intensity").set(0.8)
    sun.parmTuple("r").set((-50, azimuth - 40, 0))
    fill = obj.createNode("ambient", "review_fill"); fill.parm("light_intensity").set(0.4)

    out = os.path.abspath(a.out).replace("\\", "/"); os.makedirs(out, exist_ok=True)
    rop = hou.node("/out").createNode("opengl", "review_render")
    rop.parm("camera").set(cam.path()); rop.parm("trange").set(1)
    rop.parmTuple("f").deleteAllKeyframes(); rop.parmTuple("f").set((a.first, last, 1))
    rop.parm("tres").set(1); rop.parm("res1").set(a.res[0]); rop.parm("res2").set(a.res[1])
    rop.parm("vobjects").set(char.path() + " " + floor.path()); rop.parm("alights").set(sun.path() + " " + fill.path())
    rop.parm("picture").set(out + "/f$F4.png")
    rop.render()
    missing = [f for f in range(a.first, last + 1) if not os.path.exists("%s/f%04d.png" % (out, f))]
    travel_stripes = a.travel * a.stride_frames / (2 * width) if a.travel and a.stride_frames else 0
    print("view %s, frames %d-%d, missing %s, stripe %.4f m, stripe pairs per cycle %.3f -> %s"
          % (a.view, a.first, last, missing, width, travel_stripes, out))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
