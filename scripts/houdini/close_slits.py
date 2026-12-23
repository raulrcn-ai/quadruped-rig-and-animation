"""Closes the slits a generated mesh keeps after the weld: an edge split on both sides by two points that almost coincide.
At rest they do not show; when the skin bends they open as black lines (seen on a horse, 17 slits).

    hython close_slits.py <mesh.bgeo.sc> <out.bgeo.sc> [largest gap, fraction of the height, default 0.004]

Open contour of 4 points where one pair of opposite points is closer than the gap: that pair becomes one point. UVs stay on
the vertices. The report lists what stays open.
"""
import os, sys
import hou
import numpy as np

src, dst = sys.argv[1:3]
if os.path.exists(dst): sys.exit("exists, not overwritten: " + dst)
g = hou.Geometry(); g.loadFromFile(src); P = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3); gap = float(sys.argv[3] if len(sys.argv) > 3 else 0.004) * np.ptp(P[:, 1])


def contours(g):
    n = {}
    for p in g.prims():
        i = [v.point().number() for v in p.vertices()]
        for a, b in zip(i, i[1:] + i[:1]): e = (min(a, b), max(a, b)); n[e] = n.get(e, 0) + 1
    adj = {}
    for (a, b), k in n.items():
        if k == 1: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, out = set(), []
    for s in adj:
        if s in seen: continue
        c, q = [s], [s]; seen.add(s)
        while q:
            for b in adj[q.pop()]:
                if b not in seen: seen.add(b); c.append(b); q.append(b)
        out.append((c, adj))
    return out


pairs, wide = [], []
for c, adj in contours(g):
    if len(c) != 4 or any(len(adj[a]) != 2 for a in c): continue
    a = c[0]; b = [x for x in c if x not in adj[a] and x != a][0]; m, n = adj[a]; d1, d2 = np.linalg.norm(P[a] - P[b]), np.linalg.norm(P[m] - P[n])
    pr, d = ((a, b), d1) if d1 < d2 else ((m, n), d2)
    (pairs if d < gap else wide).append((pr, d))
to = {b: a for (a, b), _ in pairs}; pts = g.points()
for (a, b), _ in pairs: pts[a].setPosition(hou.Vector3(*(0.5 * (P[a] + P[b]))))
tmp = hou.node("/obj").createNode("geo", "slits"); st = tmp.createNode("stash"); g.addAttrib(hou.attribType.Point, "slit", -1)
for k, ((a, b), _) in enumerate(pairs): pts[a].setAttribValue("slit", k); pts[b].setAttribValue("slit", k); pts[b].setPosition(pts[a].position())
gr = g.createPointGroup("slits"); gr.add([pts[i] for (a, b), _ in pairs for i in (a, b)]); st.parm("stash").set(g)
f = tmp.createNode("fuse::2.0"); f.setInput(0, st); f.parm("querygroup").set("slits"); f.parm("tol3d").set(1e-6); f.parm("usematchattrib").set(1); f.parm("matchattrib").set("slit")
cl = tmp.createNode("attribdelete"); cl.setInput(0, f); cl.parm("ptdel").set("slit"); gd = tmp.createNode("groupdelete"); gd.setInput(0, cl); gd.parm("group1").set("slits"); o = gd.geometry(); o.saveToFile(dst)
print("slits closed: %d, gaps %.2f to %.2f mm | points %d -> %d, faces %d -> %d | 4-point contours left open (gap over the limit): %d | open contours before %d, after %d" % (len(pairs), 1000 * min([d for _, d in pairs] or [0]), 1000 * max([d for _, d in pairs] or [0]),
      len(P), o.intrinsicValue("pointcount"), g.intrinsicValue("primitivecount"), o.intrinsicValue("primitivecount"), len(wide), len(contours(g)), len(contours(o)))); sys.stdout.flush(); hou.exit(0, suppress_save_prompt=True)
