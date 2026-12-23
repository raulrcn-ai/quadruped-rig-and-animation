# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 7 (Face). Does: mouth test through the rig: closes the jaw with the jaw control and measures the lips on the
#   deformed mesh, from the side and from the front.
# Where it goes: execute.
# Change for a new character: EXAMPLES_DIR (where pose_mesh.py lives); the sign of jaw r.z that closes.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Mouth test of the rig: closes the jaw with the "jaw" control (negative r.z closes) and measures, on the mesh deformed
by the rig itself (pose_mesh.py):
  - lips: outside rays (front, sides and 3/4 from below) over the mouth; a ray that reaches the skin inside the mouth
    is a hole between the lips. Only the skin enters the scene (a tooth going through a tooth does not count);
  - teeth outside: a tooth or gum point with no skin in any of 5 directions (front, sides, down, up) within
    6 cm is outside the mouth. This counts (a tooth going through the mouth and showing outside).
The skin inside the mouth is the face, inside the mouth box, whose normal followed for up to 3 cm hits another wall.
args: [angles] (default 0 -4 -8 -12 -16). Runs in Houdini (MCP execute)."""
import runpy
import sys

import hou
import numpy as np

EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where the skill's examples live
H = EXAMPLES_DIR + "/"
PM = runpy.run_path(H + "pose_mesh.py", run_name="lib")
A = globals().get("args") or sys.argv[1:]
ANGLES = [float(a) for a in A] or [0, -4, -8, -12, -16]
STEP = 0.0015
J0 = {n: np.array(PM["REST"][n]) for n in PM["J"]}
CENTER = (J0["jaw_end"] + J0["head_end"]) / 2
BOX = ((-0.05, 0.05), (CENTER[1] - 0.07, CENTER[1] + 0.05), (J0["jaw"][2] - 0.02, J0["head_end"][2] + 0.02))

rest = PM["mesh"]({})
names = [pr.attribValue("name") for pr in rest.prims()]
skinInside = set()
_p, _n, _u = hou.Vector3(), hou.Vector3(), hou.Vector3()
for pr in rest.prims():
    if pr.attribValue("name") != "body":
        continue
    c = sum((v.point().position() for v in pr.vertices()), hou.Vector3()) / len(pr.vertices())
    if not all(lo <= c[i] <= hi for i, (lo, hi) in enumerate(BOX)):
        continue
    nm = pr.normal()
    if rest.intersect(c + nm * 0.0005, nm, _p, _n, _u, min_hit=0.0002, max_hit=0.03) >= 0:
        skinInside.add(pr.number())
teeth = sorted({v.point().number() for pr in rest.prims() if pr.attribValue("name").startswith(("tooth", "gum"))
                 for v in pr.vertices()})


def views():
    xs = np.arange(-0.045, 0.0451, STEP)
    ys = np.arange(BOX[1][0], BOX[1][1], STEP)
    zs = np.arange(BOX[2][0], BOX[2][1], STEP)
    out = {"front": (np.array([[x, y, 0.8] for x in xs for y in ys]), np.array([0, 0, -1.0])),
           "side L": (np.array([[0.3, y, z] for z in zs for y in ys]), np.array([-1.0, 0, 0])),
           "side R": (np.array([[-0.3, y, z] for z in zs for y in ys]), np.array([1.0, 0, 0]))}
    for name, sx in (("3/4 lower L", 1), ("3/4 lower R", -1)):
        d = np.array([-sx, 0.5, -1.0])
        d /= np.linalg.norm(d)
        target = np.array([[x, y, CENTER[2]] for x in xs for y in ys])
        out[name] = (target - d * 0.4, d)
    return out


VIEWS = views()
DIRS = [hou.Vector3(*d) for d in ((0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 1, 0))]
print("faces inside the mouth: %d | tooth/gum points: %d | rays: %d" % (
    len(skinInside), len(teeth), sum(len(v[0]) for v in VIEWS.values())))
for degrees in ANGLES:
    geo = PM["mesh"]({"jaw_r": [0, 0, degrees]})
    P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
    skin = hou.Geometry()
    skin.merge(geo)
    ids = [pr.number() for pr in skin.prims() if pr.attribValue("name") == "body"]
    skin.deletePrims([pr for pr in skin.prims() if pr.attribValue("name") != "body"])
    pos, nml, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
    holes, where = {}, []
    for name, (origins, d) in VIEWS.items():
        dv = hou.Vector3(*d)
        n = 0
        for o in origins:
            prim = skin.intersect(hou.Vector3(*o), dv, pos, nml, uvw)
            if prim >= 0 and ids[prim] in skinInside:
                n += 1
                where.append(np.array(pos))
        holes[name] = n
    outside = []
    for k in teeth:
        q = hou.Vector3(*P[k])
        if any(skin.intersect(q, d, pos, nml, uvw, min_hit=0.0, max_hit=0.06) < 0 for d in DIRS):
            outside.append(P[k])
    lab = ""
    if where:
        F = np.array(where)
        lab = "holes at z %.3f..%.3f y %.3f..%.3f |x| up to %.3f" % (F[:, 2].min(), F[:, 2].max(), F[:, 1].min(), F[:, 1].max(),
                                                                   np.abs(F[:, 0]).max())
    print("jaw r.z %6.1f° | lips: %s %s | teeth outside the skin: %d points%s" % (
        degrees, holes, lab, len(outside), (" at z %.3f..%.3f" % (np.array(outside)[:, 2].min(), np.array(outside)[:, 2].max())) if outside else ""))
