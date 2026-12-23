"""Records the keys in a new scene and proves them: keys read back, and the pose of the scene against the evaluated rig.

    hython clip_record.py <clip.json> <keys.json> <new scene.hip> [--name walk] [--curve]
    hython clip_record.py --read <scene.hip> <clip.json> <keys_out.json> [--name walk]     keys of a scene, for clip_check.py

Writes `anim_<name>` (apex::sceneanimate with a stash of its own), `anim_<name>_skin` and `anim_<name>_skel` next to the
rig, constant keys (or the cubic of blocking_lib.curve with --curve), IK/FK switches at the values of clip.json
("switches"). Refuses to write over an existing file.
"""
import argparse
import json
import os
import sys

import hou
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("args", nargs=3); ap.add_argument("--read", action="store_true"); ap.add_argument("--name", default="walk"); ap.add_argument("--curve", action="store_true"); a = ap.parse_args()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_eval as R         # noqa: E402
import scene_keys as SK      # noqa: E402
import blocking_lib as BL    # noqa: E402
from apex.scene_2 import Scene  # noqa: E402
hipf, clipf, keysf = (a.args[0], a.args[1], a.args[2]) if a.read else (a.args[2], a.args[0], a.args[1])
K = json.load(open(clipf, encoding="utf-8")); base = os.path.dirname(os.path.abspath(clipf)); node = "anim_" + a.name


def read(an):
    out = {}
    for n, ch in SK.Clip(an).existing.items():
        fs = [float(f) for f in ch.keyFrames()]
        if fs: out[n] = [[int(f) if f == int(f) else f, float(ch.keyValue(f))] for f in fs]
    return out


if hou.isUIAvailable(): sys.exit("run it with hython: it replaces the scene that is open")
if a.read:
    hou.hipFile.load(hipf.replace("\\", "/"), suppress_save_prompt=True, ignore_load_warnings=True)
    an = [n for n in hou.node("/obj").allSubChildren() if n.name() == node][0]; ks = {n: v for n, v in read(an).items() if n[-3:-1] in ("_r", "_t")}
    fr = sorted({f for v in ks.values() for f, _ in v}); json.dump({"scene": hipf, "frames": fr, "cycle": K["cycle"], "speed": K["speed"], "keys": ks}, open(keysf, "w"), indent=1)
    print("read %d channels, keys at %s" % (len(ks), fr)); sys.stdout.flush(); hou.exit(0, suppress_save_prompt=True)
if os.path.exists(hipf): sys.exit("exists, not overwritten: " + hipf)
Q = json.load(open(keysf)); R.load(os.path.join(base, K["paw_test"])); R.tmp.destroy(); hou.setFps(K["fps"]); FR = Q["frames"]; keys = dict(Q["keys"])
for n, v in K.get("switches", {}).items(): keys[n] = [[f, float(v)] for f in FR]
obj = hou.node(R.C["rig_node"]).parent(); scn = obj.node(R.C.get("scene_node", "scene"))
an = obj.createNode("apex::sceneanimate", node); an.setInput(0, scn); inp = scn.geometry(); sc = Scene(); sc.loadFromGeometry(inp)
rig = R.C.get("rig_path", "/scene.char/Base.rig"); sc.addControlGraphForRig(rig); sc.initializeAnimStack()
root = hou.Geometry(); sc.saveToGeometry(root, "/animation /animation/**", inp); pack = lambda g, n: SK._packed(g, n)
ap_ = pack(root, "animation"); anim = hou.Geometry(); anim.merge(ap_.getEmbeddedGeometry()); cp = pack(anim, "default.clip"); clip = hou.Geometry(); clip.merge(cp.getEmbeddedGeometry())
ch = hou.Geometry(); ch.addAttrib(hou.attribType.Global, "rig_path", ""); ch.setGlobalAttribValue("rig_path", rig); ch.addAttrib(hou.attribType.Prim, "name", "")
pk = clip.createPacked("PackedGeometry"); pk.setAttribValue("name", "_" + rig.split("/")[1] + "_Base"); pk.setEmbeddedGeometry(ch); cp.setEmbeddedGeometry(clip); ap_.setEmbeddedGeometry(anim); an.parm("animation").set(root)
C = SK.Clip(an)
for n in sorted(keys):
    ks = keys[n]
    if a.curve and n not in K.get("switches", {}):
        if Q.get("slopes", {}).get(n): C.set_curve(n, [(f, v, i, o) for (f, v), (i, o) in zip(ks, Q["slopes"][n])]); continue
        fs = [f for f, _ in ks][:-1]; vs = [v for _, v in ks][:-1]; sl = BL.slopes(fs, vs, period=K["cycle"]); sl.append(sl[0]); C.set_curve(n, [(f, v, s, s) for (f, v), s in zip(ks, sl)])
    else:
        c = C.set_channel(n, [(f, v, None) for f, v in ks])
        for f, _ in ks: c.setSegmentType(float(f), hou.segmentType.Constant)
C.commit()
out = {}
for kind in ("skin", "skel"):
    n = out[kind] = obj.createNode("apex::sceneinvoke::2.0", node + "_" + kind); n.setInput(0, an); n.parm("outputmode").set(1); n.parm("frame").setExpression("$FF"); n.parm("enableanimation").set(1)
    if kind == "skin": n.parm("shapepattern").set("*")
    else: n.parm("outputcharactershapes").set(0); n.parm("extraoutputs").set(1); n.parm("enableoutput0").set(1); n.parm("outputpath0").set(rig + "/output"); n.parm("outputkey0").set("Base.skel")
for n in (an, out["skin"], out["skel"]): n.moveToGoodPosition()
out["skin"].setDisplayFlag(True); hou.playbar.setFrameRange(1, 1 + K["cycle"]); hou.playbar.setPlaybackRange(1, K["cycle"])
back = read(an); dk = max(abs(x[1] - y[1]) for n in keys for x, y in zip(keys[n], back[n])); miss = [n for n in keys if len(back.get(n, [])) != len(keys[n])]
wj = ws = 0.0
for f in (FR[:-1] if not a.curve else [x + e for x in FR[:-1] for e in (0, 0.5)]):
    d = {}
    for n, ks in Q["keys"].items(): d.setdefault(n[:-1], np.zeros(3))["xyz".index(n[-1])] = dict(map(tuple, ks))[f] if not a.curve else BL.channel_at(ks, Q.get("slopes", {}).get(n), f, K["cycle"])
    W = R.evaluate(d); Pm, _ = R.skin(W); hou.setFrame(f); g = out["skel"].geometry(); S = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3); nm = g.pointStringAttribValues("name")
    wj = max(wj, max(np.linalg.norm(S[i] - R.pos(W, j)) for i, j in enumerate(nm) if j in W)); ws = max(ws, np.linalg.norm(np.array(out["skin"].geometry().pointFloatAttribValues("P")).reshape(-1, 3) - Pm, axis=1).max())
hou.setFrame(1); hou.hipFile.save(hipf.replace("\\", "/")); ok = dk < 1e-5 and not miss and wj < 1e-4 and ws < 3e-4
print("%s: %s | %d channels, keys read back off by %.1e, missing %s | scene against evaluated rig: joints %.4f mm, skin %.3f mm" % ("RECORDED" if ok else "RECORDED WITH DIFFERENCES", hipf, len(keys), dk, miss, wj * 1000, ws * 1000)); sys.stdout.flush()
hou.exit(0 if ok else 1, suppress_save_prompt=True)
