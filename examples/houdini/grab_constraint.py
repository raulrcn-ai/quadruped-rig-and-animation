"""Ball-in-hand constraint for scene_animate_grab, built the way the animate
state builds an Offset constraint (apex.constraintutils), and its blend keys.

static_driver_xform = R_wrist evaluated at the grab frame, static_driven_xform =
the ball at rest, so at the grab frame the ball is exactly where it was and from
then on it rides with the hand. Control_blend: 0 until GRAB-1, 1 from GRAB.

Workflow step: 12 (animation, props). Houdini 21 model.
New character: set NET, HERE, NODE, GRAB, DRIVER, DRIVEN, BALL_REST (the prop's rest
position in your scene) and the joint name in wrist_at.
Check: scrub across GRAB; the prop must not move on the grab frame and must follow the hand after it.
How to load and run the examples: examples/houdini/h22/README.md."""
import sys
import numpy as np
import hou
from apex.scene_2 import Scene
import apex.constraintutils as acu

HERE = "<path-to-skill>/scripts/houdini"  # change: folder that holds scene_keys.py
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import scene_keys as SK

NET = hou.node("/obj/char_rig")  # change to your rig network
NODE = NET.node("scene_animate_grab")
GRAB = 15
DRIVER = "/scene_add_character.char/Base.rig/R_wrist_fk"
DRIVEN = "/ball.char/Base.rig/Control"
BALL_REST = (0.0, 1.29656, 0.467754)


def wrist_at(frame):
    for p in NET.node("grab_eval_skel").geometryAtFrame(frame).points():
        if p.attribValue("name") == "R_wrist":
            m = hou.Matrix4(hou.Matrix3(p.attribValue("transform")))
            pos = p.position()
            for i in range(3):
                m.setAt(3, i, pos[i])
            return m


def build_constraint():
    input_geo = NODE.inputs()[0].geometry()
    sc = Scene(); sc.loadFromGeometry(NODE.geometry())
    for rp in sc.findDataPaths("*.rig"):
        sc.addControlGraphForRig(rp)
    mgr = acu.constraintManager(sc)
    if mgr.getConstraintForControl(DRIVEN, False) is not None:
        acu.popConstraint(sc, DRIVEN, mgr)
    parms = {"blend": 1.0, "components": 7, "offsettype": "static",
             "static_driven_xform": hou.hmath.buildTranslate(*BALL_REST),
             "static_driver_xform": wrist_at(GRAB),
             "static_driver_local": hou.Matrix4(1)}
    c = acu.buildConstraint(sc, DRIVEN, {"Driver": DRIVER}, "Offset", parms, compute_matrices=False)
    acu.pushConstraint(sc, c, mgr)
    acu.loadConstraint(sc, manager=mgr)
    out = hou.Geometry(); out.merge(NODE.parm("animation").eval())
    sc.saveToGeometry(out, "/constraints/** /scene.graph", input_geo)
    NODE.parm("animation").set(out)


def key_blend():
    clip = SK.Clip(NODE)
    prim = SK._packed(clip.clip, "_constraints_ball_Base")
    g = hou.Geometry()
    g.addAttrib(hou.attribType.Global, "rig_path", "")
    g.setGlobalAttribValue("rig_path", "/constraints/ball/Base.rig")
    g.addAttrib(hou.attribType.Prim, "name", "")
    ch = g.createChannelPrim(); ch.setAttribValue("name", "Control_blend")
    for f, v in ((1, 0.0), (GRAB - 1, 0.0), (GRAB, 1.0)):
        ch.insertKey(float(f), False); ch.setKeyValue(float(f), v); ch.setKeySlope(float(f), 0.0)
    if prim is None:
        tmp = hou.Geometry(); tmp.merge(clip.clip)
        tmp.deletePrims([q for q in tmp.prims() if q.attribValue("name") != clip.char_prim.attribValue("name")])
        clip.clip.merge(tmp)
        prim = clip.clip.prims()[-1]; prim.setAttribValue("name", "_constraints_ball_Base")
    prim.setEmbeddedGeometry(g)
    clip.commit()


if __name__ == "__main__":
    key_blend()
    build_constraint()
    print("constraint rebuilt with the wrist of frame", GRAB)
