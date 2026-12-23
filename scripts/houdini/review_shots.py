"""Many poses and many cameras in ONE OpenGL render (Houdini 22 without a window renders one range per process).

    shots = render(R, out, poses, shots, res=(480, 400), speed=0, cycle=0)

poses   list of deformed point arrays (rig_eval.skin)
shots   list of dicts: pose (index), target (x, y, z), width (metres seen), az, el (degrees; 0 = from the front, 90 = from
        the character's left), near_cut (metres hidden in front of the target, so another leg does not cover the paw),
        joints (points to project), time (frames, for the sliding floor)
speed   treadmill, metres per frame, with cycle in frames: the floor gets stripes that slide with it
Each shot gets "frame" (image img/sNNNN.png) and "px" (the joints in the image). Written to <out>/shots.json by the caller.
"""
import os
import re

import hou
import numpy as np


def _key(parm, f, v):
    k = hou.Keyframe(); k.setFrame(f); k.setValue(float(v)); k.setExpression("constant()", hou.exprLanguage.Hscript); parm.setKeyframe(k)


def render(R, out, poses, shots, res=(480, 400), speed=0.0, cycle=0.0, color=(0.62, 0.62, 0.64)):
    H, N, TRI = R.H, R.N, R.TRI; od = os.path.abspath(out).replace("\\", "/"); RX, RY = res
    os.makedirs(od + "/geo", exist_ok=True); os.makedirs(od + "/img", exist_ok=True)
    for f in os.listdir(od + "/img"):
        if re.fullmatch(r"s\d{4}\.png", f): os.remove(od + "/img/" + f)      # only the pictures of an earlier run
    geo = hou.Geometry(); geo.merge(R.shp)
    for at in list(geo.pointAttribs()):
        if at.name() != "P": at.destroy()
    for at in list(geo.primAttribs()): at.destroy()
    geo.addAttrib(hou.attribType.Point, "N", (0.0, 1.0, 0.0)); geo.addAttrib(hou.attribType.Point, "Cd", color)
    for i, Pm in enumerate(poses):
        fn = np.cross(Pm[TRI[:, 1]] - Pm[TRI[:, 0]], Pm[TRI[:, 2]] - Pm[TRI[:, 0]]); vn = np.zeros((N, 3))
        for k in range(3): np.add.at(vn, TRI[:, k], -fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
        geo.setPointFloatAttribValues("P", Pm.ravel()); geo.setPointFloatAttribValues("N", vn.ravel()); geo.saveToFile(od + "/geo/p%03d.bgeo.sc" % i)
    obj = hou.node("/obj"); body = obj.createNode("geo", "review_body"); fl = body.createNode("file")
    pg = fl.parmTemplateGroup(); pg.append(hou.IntParmTemplate("pose", "Pose", 1)); fl.setParmTemplateGroup(pg)
    fl.parm("file").set(od + "/geo/p`padzero(3, ch('pose'))`.bgeo.sc")
    mt = hou.node("/mat").createNode("principledshader::2.0", "review_matte"); mt.parm("basecolor_usePointColor").set(1); mt.parmTuple("basecolor").set((1, 1, 1))
    mt.parm("rough").set(1); mt.parm("reflect").set(0); body.parm("shop_materialpath").set(mt.path())
    floor = obj.createNode("geo", "review_floor"); gr = floor.createNode("grid"); gr.parmTuple("size").set((8 * H, 8 * H)); gr.parm("rows").set(801 if speed else 2); gr.parm("cols").set(2)
    wr = floor.createNode("attribwrangle"); wr.setInput(0, gr); pg = wr.parmTemplateGroup(); pg.append(hou.FloatParmTemplate("shift", "Shift", 1)); wr.setParmTemplateGroup(pg)
    total = abs(speed) * cycle; stripe = total / max(1, round(total / (0.5 * H))) / 2 if total else 1e6
    wr.parm("snippet").set("// Stripes that slide back at the treadmill speed: a planted paw stays still on its stripe.\n"
                           "int stripeIndex = int(floor((@P.z + chf('shift')) / %.8f));\n@Cd = (stripeIndex %% 2 == 0) ? set(0.60, 0.62, 0.58) : set(0.42, 0.44, 0.42);\n" % stripe)
    wr.setDisplayFlag(True); wr.setRenderFlag(True)
    cam = obj.createNode("cam", "review_cam"); cam.parm("resx").set(RX); cam.parm("resy").set(RY); cam.parm("focal").set(100); cam.parm("aperture").set(41.4214); cam.parm("far").set(100)
    sun = obj.createNode("hlight::2.0", "review_sun"); sun.parm("light_type").set("distant"); sun.parm("light_intensity").set(0.62)
    if sun.parm("shadow_intensity"): sun.parm("shadow_intensity").set(0.45)
    fil = obj.createNode("hlight::2.0", "review_back"); fil.parm("light_type").set("distant"); fil.parm("light_intensity").set(0.28); fil.parm("shadow_type").set("off")
    amb = obj.createNode("ambient", "review_fill"); amb.parm("light_intensity").set(0.42)
    for n, sh in enumerate(shots):
        f = sh["frame"] = n + 1; el, az, side = sh["el"], sh["az"], 1 if sh["az"] >= 0 else -1
        dist = sh["width"] * 100 / 41.4214; Rm = hou.hmath.buildRotate(-el, az, 0); off = hou.Vector3(0, 0, dist) * Rm; tgt = np.array(sh["target"], float)
        for i, x in enumerate("xyz"): _key(cam.parm("t" + x), f, tgt[i] + off[i])
        _key(cam.parm("rx"), f, -el); _key(cam.parm("ry"), f, az); _key(cam.parm("near"), f, max(0.001, dist - sh["near_cut"]) if sh.get("near_cut") else 0.01)
        _key(sun.parm("rx"), f, -40); _key(sun.parm("ry"), f, az + 35 * side); _key(fil.parm("rx"), f, -15); _key(fil.parm("ry"), f, az - 60 * side); _key(fl.parm("pose"), f, sh["pose"]); _key(wr.parm("shift"), f, speed * sh.get("time", 0.0))
        inv = np.linalg.inv(np.array(Rm.asTupleOfTuples())); cp = tgt + np.array([off[0], off[1], off[2]]); px = []
        for q in sh.get("joints", []):
            v = np.r_[np.array(q) - cp, 0] @ inv; px.append([RX / 2 + v[0] / -v[2] * 100 / 41.4214 * RX, RY / 2 - v[1] / -v[2] * 100 / 41.4214 * RX])
        sh["px"] = px
    rop = hou.node("/out").createNode("opengl", "review_render"); rop.parm("camera").set(cam.path()); rop.parm("trange").set(1)
    rop.parmTuple("f").deleteAllKeyframes(); rop.parmTuple("f").set((1, len(shots), 1)); rop.parm("vobjects").set(body.path() + " " + floor.path())
    rop.parm("alights").set(sun.path() + " " + fil.path() + " " + amb.path()); rop.parm("picture").set(od + "/img/s$F4.png"); rop.render()
    missing = [s["frame"] for s in shots if not os.path.exists("%s/img/s%04d.png" % (od, s["frame"]))]
    if missing: raise RuntimeError("frames not rendered: %s" % missing[:5])
    return shots
