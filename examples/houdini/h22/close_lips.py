# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 2 (Face). What it does: closes the mouth by rotating the jaw through jawWeight and measures whether the
#   lips seal (rays from outside against the skin inside the mouth).
# Where it goes: execute.
# New character: EXAMPLES_DIR (it imports rig_joint_table.py from this folder; that table holds another character's
#   joints, so replace it with yours), LOW_MESH (low-res mesh with the jawWeight point attribute and the piece names),
#   the head centre and the mouth box (BOX) and the ray grids in views(), all in the original mesh's metres.
#   Piece names are those of the mesh: "body" = body skin, "tooth*" = teeth, "gum_*" = gums, "tongue" = tongue.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Closes the mouth by rotating the jaw (jawWeight, x axis through the pivot) and measures whether the lips seal.
Rays from outside (front, sides and 3/4 from below) against the mouth region: a ray that passes between the lips and
hits the interior (tooth, gum, tongue or the skin inside the mouth) is a hole. The inner skin is the skin whose
normal faces the head axis (head -> head_end). A tooth crossing a tooth does not count (by choice: teeth may touch).
Use: evaluate(pivot, degrees) -> (holes per view, entry points of the holes).
Run directly: sweeps the angles with the pivot from the joint table. args: [y z of the pivot], optional."""
import sys

import hou
import numpy as np

EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
LOW_MESH = "<path-to>/char_low.bgeo.sc"  # change: low-res mesh in rest pose, with jawWeight and the piece names
sys.path.insert(0, EXAMPLES_DIR)
import importlib

import rig_joint_table as TAB

importlib.reload(TAB)
TAB.VERSION = "tmj"
J = {n: np.array(TAB.position(n, xyz)) for n, _, xyz, _ in TAB.TABLE}
STEP = 0.0015

g = hou.Geometry()
g.loadFromFile(LOW_MESH)
# head only (up to 12 cm from the middle of the mouth; not from the pivot, which may sit at the joint, far from the muzzle)
P0 = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3)
# point number in the whole low mesh (deleting points changes the order of the ones left)
g.addAttrib(hou.attribType.Point, "originalPoint", 0)
g.setPointIntAttribValues("originalPoint", list(range(len(P0))))
far = set(np.nonzero(np.linalg.norm(P0 - np.array([0.0, 0.52, 0.36]), axis=1) > 0.12)[0].tolist())
g.deletePrims([pr for pr in g.prims() if any(v.point().number() in far for v in pr.vertices())])
used = {v.point().number() for pr in g.prims() for v in pr.vertices()}
g.deletePoints([p for p in g.points() if p.number() not in used])
keptIds = np.array(g.pointIntAttribValues("originalPoint"))
P0 = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3)
jw = np.array(g.pointFloatAttribValues("jawWeight"))
inner = {"gum_upper", "gum_lower", "tongue"}
# skin inside the mouth (at rest): a face in the mouth box whose normal, followed for up to 3 cm, hits another
# wall (the mouth is a cavity; the outer skin faces the air)
BOX = ((-0.05, 0.05), (0.465, 0.57), (0.26, 0.46))
skinInside = set()
_p, _n, _u = hou.Vector3(), hou.Vector3(), hou.Vector3()
for pr in g.prims():
    if pr.attribValue("name") != "body":
        continue
    c = sum((v.point().position() for v in pr.vertices()), hou.Vector3()) / len(pr.vertices())
    if not all(lo <= c[i] <= hi for i, (lo, hi) in enumerate(BOX)):
        continue
    nm = pr.normal()
    hit = g.intersect(c + nm * 0.0005, nm, _p, _n, _u, min_hit=0.0002, max_hit=0.03)
    if hit >= 0:
        skinInside.add(pr.number())


def views():
    """Origins and direction of the rays of each view, covering the mouth."""
    out = {}
    xs, ys, zs = np.arange(-0.045, 0.0451, STEP), np.arange(0.47, 0.565, STEP), np.arange(0.27, 0.45, STEP)
    out["front"] = (np.array([[x, y, 0.65] for x in xs for y in ys]), np.array([0, 0, -1.0]))
    out["side L"] = (np.array([[0.25, y, z] for z in zs for y in ys]), np.array([-1.0, 0, 0]))
    out["side R"] = (np.array([[-0.25, y, z] for z in zs for y in ys]), np.array([1.0, 0, 0]))
    for name, sx in (("3/4 below L", 1), ("3/4 below R", -1)):
        d = np.array([-sx, 0.5, -1.0])
        d /= np.linalg.norm(d)
        target = np.array([[x, y, 0.40] for x in xs for y in ys])
        out[name] = (target - d * 0.4, d)
    return out


VIEWS = views()


def turn(Q, piv, degrees, weight):
    a = np.radians(degrees) * weight
    y, z = Q[:, 1] - piv[1], Q[:, 2] - piv[2]
    o = Q.copy()
    o[:, 1] = piv[1] + y * np.cos(a) - z * np.sin(a)
    o[:, 2] = piv[2] + y * np.sin(a) + z * np.cos(a)
    return o


def evaluate_points(Qfull, skinOnly=True):
    """Holes, given the positions of the whole low mesh already deformed (for example by the rig's Bone Deform).
    skinOnly: only the skin counts (teeth, gums and tongue are left out of the ray scene)."""
    geo = hou.Geometry()
    geo.merge(g)
    geo.setPointFloatAttribValues("P", np.asarray(Qfull)[keptIds].ravel().tolist())
    original = [pr.number() for pr in geo.prims()]
    if skinOnly:
        bodyIds = [pr.number() for pr in geo.prims() if pr.attribValue("name") == "body"]
        geo.deletePrims([pr for pr in geo.prims() if pr.attribValue("name") != "body"])
        original = bodyIds
    pos, nml, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
    count, holes = {}, []
    for name, (origins, d) in VIEWS.items():
        dv = hou.Vector3(*d)
        n = 0
        for o in origins:
            prim = geo.intersect(hou.Vector3(*o), dv, pos, nml, uvw)
            if prim >= 0 and original[prim] in skinInside:
                n += 1
                holes.append(np.array(pos))
        count[name] = n
    return count, holes


def evaluate(piv, degrees):
    Q = turn(P0, piv, degrees, jw)
    geo = hou.Geometry()
    geo.merge(g)
    geo.setPointFloatAttribValues("P", Q.ravel().tolist())
    count, holes = {}, []
    pos, nml, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
    for name, (origins, d) in VIEWS.items():
        dv = hou.Vector3(*d)
        n = 0
        for o in origins:
            prim = geo.intersect(hou.Vector3(*o), dv, pos, nml, uvw)
            if prim < 0:
                continue
            pr = geo.prim(prim)
            nm = pr.attribValue("name")
            inside = nm.startswith("tooth") or nm in inner or prim in skinInside
            if inside:
                n += 1
                holes.append(np.array(pos))
        count[name] = n
    return count, holes


if __name__ == "__main__":
    A = globals().get("args") or sys.argv[1:]
    piv = np.array([0.0, float(A[0]), float(A[1])]) if A else J["jaw"]
    print("pivot", np.round(piv, 4), "| faces inside the mouth:", len(skinInside), "| rays per view:", {k: len(v[0]) for k, v in VIEWS.items()})
    for degrees in (0, -10, -15, -18.5, -22, -26, -30):
        c, f = evaluate(piv, degrees)
        where = ""
        if f:
            F = np.array(f)
            where = "z %.3f..%.3f  y %.3f..%.3f  |x| up to %.3f" % (F[:, 2].min(), F[:, 2].max(), F[:, 1].min(), F[:, 1].max(), np.abs(F[:, 0]).max())
        print("%6.1f° | %s | %s" % (degrees, c, where))
