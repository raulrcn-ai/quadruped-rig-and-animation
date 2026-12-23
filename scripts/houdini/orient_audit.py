"""Audit the orientation convention of a KineFX skeleton:
which local axis points to the child, which local axis is normal to the limb
plane (the hinge axis of knee/elbow/fingers), and how left/right compare."""
import sys
import numpy as np
import hou

AX = ["+X", "-X", "+Y", "-Y", "+Z", "-Z"]
VEC = [np.array(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def load(path, output=0):
    g = hou.node(path).geometry(output)
    J = {}
    for p in g.points():
        J[p.attribValue("name")] = {"P": np.array(p.position()), "R": np.array(p.attribValue("transform")).reshape(3, 3),
                                    "pt": p.number()}
    parent = {}
    for pr in g.prims():
        a, b = pr.vertex(0).point(), pr.vertex(1).point()
        parent[b.attribValue("name")] = a.attribValue("name")
    return J, parent


def best_axis(R, d):
    """Local axis (row of R) closest to world direction d, and the cosine."""
    d = d / np.linalg.norm(d)
    scores = [float((s * R[i]) @ d) for i in range(3) for s in (1, -1)]
    k = int(np.argmax(scores))
    return AX[[0, 1, 2, 3, 4, 5][k]], scores[k]


def audit(path, chains, output=0):
    J, parent = load(path, output)
    children = {}
    for c, p in parent.items():
        children.setdefault(p, []).append(c)
    print(f"== {path} ({len(J)} joints)")
    for chain in chains:
        if not all(n in J for n in chain):
            print("  missing", [n for n in chain if n not in J]); continue
        a, b, c = (J[n]["P"] for n in chain)
        normal = np.cross(b - a, c - b)           # limb plane normal
        for n, nxt in zip(chain[:-1], chain[1:]):
            R = J[n]["R"]
            aim, ca = best_axis(R, J[nxt]["P"] - J[n]["P"])
            hinge, ch = best_axis(R, normal) if np.linalg.norm(normal) > 1e-6 else ("-", 0)
            print(f"  {n:22s} aim {aim} ({ca:.3f})  plane-normal {hinge} ({ch:.3f})")
    return J, parent


if __name__ == "__main__":
    pass
