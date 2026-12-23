"""Generated or received quadruped -> clean mesh for the rig, and everything needed to place the joints (Houdini 22, hython).

    hython prep_model.py <model.json>                       import, orient, weld, scale, floor, pads, checks, pictures
    hython prep_model.py <model.json> --joints joints.txt   the joints drawn over the mesh, with the clearance of each one

model.json:
    {"name": "fox", "file": "raw/fox.fbx", "H": 0.40,       H = height at the withers, metres (ask the user)
     "turn": null,        degrees about Y to face +Z; null = guessed from the long axis, then look at the picture
     "scale": null,       metres per unit of the file, when the withers read by the script are wrong
     "tilt": [0, 0],      pitch (X) and roll (Z) of the whole model, degrees, when the support check asks for it
     "claws_touch": false, "pads_snap": true}               pads_snap: pads that hover less than 0.011 H go down to the floor
Writes next to model.json: geo/mesh.bgeo.sc (points P, pieceId; vertices uv, N), docs/model_report.json,
docs/model_views.png (three views with a ruler), docs/model_paws.png (sole of each paw), docs/model_slices.json.
The raw file is only read. Rules: references/method/generated-model.md.
"""
import argparse
import json
import os
import runpy
import sys
import time

import hou
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--joints"); A = ap.parse_args()
T0 = time.time(); base = os.path.dirname(os.path.abspath(A.config)); C = json.load(open(A.config, encoding="utf-8")); H = float(C["H"])
path = lambda *p: os.path.join(base, *p).replace("\\", "/")
for d in ("geo", "docs"): os.makedirs(path(d), exist_ok=True)
MESH = path("geo", "mesh.bgeo.sc")


def arrays(g):
    P = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3); pid = np.array(g.pointIntAttribValues("pieceId"))
    v = [[q.point().number() for q in pr.vertices()] for pr in g.prims()]
    return P, pid, np.array([(f[0], f[i], f[i + 1]) for f in v for i in range(1, len(f) - 1)]), v


def scatter(P, T, n=250000, seed=0):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); rng = np.random.default_rng(seed)
    i = rng.choice(len(T), n, p=ar / ar.sum()); u, v = np.sort(rng.random((2, n)), axis=0); return a[i] * u[:, None] + b[i] * (v - u)[:, None] + c[i] * (1 - v)[:, None], i


def ruler(ax, a, b, S, step=0.05):
    st = step * H; lo, hi = S.min(0), S.max(0); ax.set_aspect("equal"); ax.scatter(S[:, a], S[:, b], s=0.25, c="0.72", linewidths=0, rasterized=True)
    for k, f in ((a, ax.set_xticks), (b, ax.set_yticks)): f(np.arange(np.floor(lo[k] / st) * st, hi[k] + st, 2 * st))
    ax.tick_params(labelsize=7); ax.grid(True, lw=0.3); ax.set_xlabel("xyz"[a] + " (m)"); ax.set_ylabel("xyz"[b] + " (m)")


def islands(Q, cell):                                 # groups of points that touch, in the ground plane
    key = np.floor(Q / cell).astype(int); cells = {tuple(k): -1 for k in key}; n = 0
    for s in cells:
        if cells[s] >= 0: continue
        st = [s]; cells[s] = n
        while st:
            x, z = st.pop()
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    t = (x + dx, z + dz)
                    if cells.get(t, 0) == -1: cells[t] = n; st.append(t)
        n += 1
    return np.array([cells[tuple(k)] for k in key])


# ================================================================ joints over the mesh
if A.joints:
    g = hou.Geometry(); g.loadFromFile(MESH); P, pid, T, _ = arrays(g); body = np.bincount(pid).argmax(); T = T[pid[T[:, 0]] == body]; S, _ = scatter(P, T, 120000)
    JP, PA = {}, {}
    for ln in open(A.joints, encoding="utf-8"):
        q = [x.strip() for x in ln.split("|")]
        if not ln.strip() or ln.startswith("#"): continue
        if q[0] == "tail_line": tail = np.array([[float(v) for v in x.split()] for x in q[2].split(",")]); continue
        JP[q[0]], PA[q[0]] = np.array([float(v) for v in q[2].split()]), q[1]
    def winding(p):
        q = P[T] - p; n = np.linalg.norm(q, axis=2); num = np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2]))
        return abs(np.arctan2(num, n.prod(1) + np.einsum("ij,ij->i", q[:, 0], q[:, 1]) * n[:, 2] + np.einsum("ij,ij->i", q[:, 1], q[:, 2]) * n[:, 0] + np.einsum("ij,ij->i", q[:, 2], q[:, 0]) * n[:, 1]).sum() / (2 * np.pi))
    rep = {j: {"inside": bool(winding(p) > 0.5), "skin_mm": round(float(np.linalg.norm(S - p, axis=1).min()) * 1000, 1)} for j, p in JP.items() if j != "root"}
    fig, ax = plt.subplots(1, 3, figsize=(30, 13), gridspec_kw={"width_ratios": [2.2, 1, 1]})
    for k, (a, b) in enumerate(((2, 1), (0, 1), (0, 2))):
        ruler(ax[k], a, b, S)
        for j, p in JP.items():
            if k and j.startswith("R_"): continue
            if PA[j] in JP: ax[k].plot([p[a], JP[PA[j]][a]], [p[b], JP[PA[j]][b]], "-", c="tab:blue", lw=1)
            bad = j in rep and not rep[j]["inside"]; ax[k].plot(p[a], p[b], "o", ms=4, c="red" if bad else "tab:orange")
            if not j.startswith("R_"): ax[k].annotate(j.replace("L_", ""), (p[a], p[b]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    fig.tight_layout(); fig.savefig(path("docs", "joints_views.png"), dpi=75)
    out = [j for j, r in rep.items() if not r["inside"]]; thin = {j: r["skin_mm"] for j, r in rep.items() if r["inside"] and r["skin_mm"] < 12.5 * H and not j.endswith("_end") and "ear" not in j and "toe" not in j}
    for j in out:                                    # outside: the middle of the thickness at the nearest skin, as a suggestion
        q = S[np.linalg.norm(S - JP[j], axis=1).argmin()]; d = (q - JP[j]) / max(np.linalg.norm(q - JP[j]), 1e-9)
        w = [k for k in np.arange(0.002, 0.10, 0.0025) * H if winding(q + d * k) > 0.5]
        if w: s = q + d * (w[0] + w[next((i for i in range(1, len(w)) if w[i] - w[i - 1] > 0.003 * H), len(w)) - 1]) / 2; rep[j]["try"] = [round(float(v), 4) for v in s]; print("  %s is outside; try %.4f %.4f %.4f" % (j, *s))
    json.dump(rep, open(path("docs", "joints_report.json"), "w"), indent=1)
    for s in ("shoulder elbow carpus frontball", "hip knee hock hindball"):
        k = [JP["L_" + x] for x in s.split() if "L_" + x in JP]
        if len(k) == 4: print("bend ratio %s: %.2f (1.2 or more lets the body rise; under 1.10 is a straight leg)" % ("front" if "elbow" in s else "hind", sum(np.linalg.norm(b - a) for a, b in zip(k, k[1:])) / np.linalg.norm(k[-1] - k[0])))
    print("%d joints; outside the skin: %s; close to the skin (mm): %s\nlook at docs/joints_views.png; %.0f s" % (len(JP), ", ".join(out) or "none", thin or "none", time.time() - T0)); hou.exit(0, suppress_save_prompt=True)

# ================================================================ 1. import and weld
net = hou.node("/obj").createNode("geo", "prep"); f = net.createNode("file"); f.parm("file").set(path(C["file"]) if not os.path.isabs(C["file"]) else C["file"])
if f.errors() or f.geometry() is None:
    sys.exit("cannot read %s\n%s\nA GLB with KHR_mesh_quantization or EXT_meshopt_compression is refused by the importer of 22.0: export the same model as FBX." % (C["file"], " ".join(f.errors())[:300]))
last = f
if any(p.type() == hou.primType.PackedGeometry for p in f.geometry().prims()): u = net.createNode("unpack"); u.setInput(0, last); last = u
g = last.geometry(); size0 = max(g.boundingBox().sizevec()); n0 = len(g.points())
for a in ("uv", "N"):                                 # a file cut at the uv seams carries them on points
    if last.geometry().findPointAttrib(a): p = net.createNode("attribpromote"); p.setInput(0, last); p.parm("inname").set(a); p.parm("inclass").set("point"); p.parm("outclass").set("vertex"); p.parm("deletein").set(a == "uv"); last = p
w = net.createNode("fuse"); w.setInput(0, last); w.parm("tol3d").set(1e-5 * size0)
if last.geometry().findPointAttrib("N"): w.parm("usematchattrib").set(1); w.parm("matchattrib").set("N"); w.parm("matchtol").set(0.01)      # teeth and eyes that touch the skin stay apart
con = net.createNode("connectivity"); con.setInput(0, w); con.parm("attribname").set("pieceId")
w2 = net.createNode("fuse"); w2.setInput(0, con); w2.parm("tol3d").set(1e-5 * size0); w2.parm("usematchattrib").set(1); w2.parm("matchattrib").set("pieceId")      # seams left inside one piece (hard normals)
con = net.createNode("connectivity"); con.setInput(0, w2); con.parm("attribname").set("pieceId")
g = hou.Geometry(); g.merge(con.geometry())
P, pid, T, polys = arrays(g); body = np.bincount(pid).argmax(); notes = []

# ================================================================ 2. orientation, scale, floor
turn = C.get("turn"); guess = turn is None
if guess:
    long_x = np.ptp(P[:, 0]) > np.ptp(P[:, 2]); k = 0 if long_x else 2; Q = P[pid == body]; m = (Q[:, k].min() + Q[:, k].max()) / 2; ext = np.ptp(Q[:, k])
    vol = [np.ptp(Q[np.abs(Q[:, k] - e) < 0.12 * ext][:, 2 - k]) * (Q[np.abs(Q[:, k] - e) < 0.12 * ext][:, 1].mean() - Q[:, 1].min()) for e in (m + 0.40 * ext, m - 0.40 * ext)]
    plus = vol[0] > vol[1]                            # the head end is wider and higher than the tail end
    turn = (-90 if plus else 90) if long_x else (0 if plus else 180)
R = hou.hmath.buildRotate(0, turn, 0) * hou.hmath.buildRotate(C.get("tilt", [0, 0])[0], 0, 0) * hou.hmath.buildRotate(0, 0, C.get("tilt", [0, 0])[1])
RM = np.array(R.asTuple()).reshape(4, 4)[:3, :3]; P = P @ RM; P[:, 1] -= P[pid == body][:, 1].min()


def feet(P, S):                                       # the four paws: islands of the skin near the floor
    top = np.ptp(P[pid == body][:, 1]); Q = S[S[:, 1] < 0.05 * top]; lab = islands(Q[:, [0, 2]], 0.02 * top); big = [i for i in range(lab.max() + 1) if (lab == i).sum() > 0.03 * len(Q)]
    c = {i: Q[lab == i].mean(0) for i in big}; mid = np.median([v[2] for v in c.values()]); out = {}
    for i, v in c.items(): out.setdefault(("L" if v[0] > 0 else "R") + ("F" if v[2] > mid else "H"), []).append(Q[lab == i])
    return {k: np.concatenate(v) for k, v in out.items()}


TB = T[pid[T[:, 0]] == body]; S, _ = scatter(P, TB); F = feet(P, S)
if sorted(F) != ["LF", "LH", "RF", "RH"]: notes.append("found the paws %s instead of four: the paws are fused, or the model is not upright or not facing Z" % sorted(F))
up = np.ptp(P[pid == body][:, 1])


def leg(S, start, H):                                 # center line of one leg, slice by slice from the paw up to the trunk
    rows = []; prev = start
    for y in np.arange(0.01, 0.75, 0.02) * H:
        Q = S[np.abs(S[:, 1] - y) < 0.006 * H][:, [0, 2]]
        if len(Q) < 20: break
        lab = islands(Q, 0.02 * H); cs = {i: Q[lab == i] for i in range(lab.max() + 1) if (lab == i).sum() > 8}
        if not cs: break
        i = min(cs, key=lambda i: np.linalg.norm(np.median(cs[i], 0) - prev)); q = cs[i]
        if np.ptp(q[:, 0]) > 0.3 * H or q[:, 0].min() * q[:, 0].max() < 0: break        # joined the trunk
        mid = (q.min(0) + q.max(0)) / 2; prev = mid; rows.append([round(float(v), 4) for v in (y, mid[0], mid[1], *np.ptp(q, axis=0))])
    return rows


tops = [leg(S, F[k][:, [0, 2]].mean(0), 0.8 * up)[-1][2] for k in F if k[1] == "F"]; zw = float(np.mean(tops))      # the withers are above the forearm, not above the paw
m = (np.abs(S[:, 0]) < 0.02 * up) & (np.abs(S[:, 2] - zw) < 0.03 * up); withers = float(np.percentile(S[m, 1], 99.5))
s = float(C.get("scale") or H / withers); P *= s; S *= s
x0 = float(np.mean([(F[a][:, 0].mean() + F[b][:, 0].mean()) / 2 * s for a, b in (("LF", "RF"), ("LH", "RH")) if a in F and b in F] or [0])); P[:, 0] -= x0; S[:, 0] -= x0

# ================================================================ 3. pads to the floor, support check
def regions(P):
    out = {}; PB = P[pid == body]
    for k, q in F.items():
        lo, hi = (q.min(0) * s - [x0, 0, 0]), (q.max(0) * s - [x0, 0, 0]); Q = PB[(PB[:, 0] >= lo[0] - 1e-4) & (PB[:, 0] <= hi[0] + 1e-4) & (PB[:, 2] >= lo[2] - 1e-4) & (PB[:, 2] <= hi[2] + 1e-4) & (PB[:, 1] < 0.12 * H)]
        L = hi[2] - lo[2]; low = lambda m: [round(float(x), 5) for x in Q[m][Q[m][:, 1].argmin()]]; r = {}; fr = (Q[:, 2] - lo[2]) / L
        r["back_pad"] = low((fr > 0.2) & (fr < 0.5)); t = (fr > 0.55) & (fr < (1.0 if C.get("claws_touch") else 0.88)); e = np.quantile(q[:, 0] * s - x0, [0.12, 0.37, 0.63, 0.88])          # the inner digit (thumb, dewclaw) stays out
        for i, nm in enumerate(("toes_a", "toes_b", "toes_c")): r[nm] = low(t & (Q[:, 0] >= e[i]) & (Q[:, 0] <= e[i + 1]))
        out[k] = r
    return out


moved = 0.0
if C.get("pads_snap", True):
    Rr, top = 0.015 * H, 0.011 * H; i = np.where((pid == body) & (P[:, 1] < 0.015 * H))[0]; dy = np.zeros(len(P))
    for j in i:
        lowv = P[i[np.hypot(P[i, 0] - P[j, 0], P[i, 2] - P[j, 2]) < Rr], 1].min()
        if lowv <= top: dy[j] = -lowv * np.clip(1 - (P[j, 1] - lowv) / Rr, 0, 1)
    P += np.outer(dy, [0, 1, 0]); moved = float(-dy.min() * 1000)
SC = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common", "support_check.py"), run_name="lib")
reg = regions(P) if len(F) == 4 else {}
pieces = []
for c in np.argsort(-np.bincount(pid)):
    Q = P[pid == c]; pieces.append({"pieceId": int(c), "points": int(len(Q)), "center": Q.mean(0).round(3).tolist(), "size": np.ptp(Q, axis=0).round(3).tolist()})
round_ = [p for p in pieces[1:] if min(p["size"]) > 0.55 * max(p["size"]) and p["center"][1] > 0.4 * H and max(p["size"]) > 0.02 * H]
pairs = [[a["center"], b["center"]] for a in round_ for b in round_ if a["center"][0] > 0 > b["center"][0] and np.linalg.norm(np.array(a["center"]) * [-1, 1, 1] - b["center"]) < 0.03 * H][:1]
for z in (np.mean([v["back_pad"][2] for k, v in reg.items() if k[1] == e]) for e in "FH") if reg else ():
    m = np.abs(S[:, 2] - z) < 0.02 * H; hi = [S[m & (np.sign(S[:, 0]) == sg) & (np.abs(np.abs(S[:, 0]) - 0.06 * H) < 0.015 * H)] for sg in (1, -1)]
    if all(len(h) for h in hi): pairs.append([h[h[:, 1].argmax()].tolist() for h in hi])
sup = SC["check"]({"paws": reg, "pairs": pairs}, H=H) if reg else None
ed = {}
for q in polys:
    for a, b in zip(q, q[1:] + q[:1]): ed[(min(a, b), max(a, b))] = ed.get((min(a, b), max(a, b)), 0) + 1
openb = sum(1 for (a, b), n in ed.items() if n == 1 and pid[a] == body); nonman = sum(1 for n in ed.values() if n > 2)
rng = np.random.default_rng(1); qs = S[rng.choice(len(S), 1500)] * [-1, 1, 1]; Sv = S[::6]; asym = np.array([np.linalg.norm(Sv - q, axis=1).min() for q in qs]); body_ = (qs[:, 1] > 0.02 * H)
sym = {"median_mm": round(float(np.median(asym[body_])) * 1000, 1), "p95_mm": round(float(np.percentile(asym[body_], 95)) * 1000, 1)}

# ================================================================ 4. slices, pictures, files
sl = {"legs": {}, "midline": []}
for k in F:
    rows = leg(S, F[k].mean(0)[[0, 2]] * s - [x0, 0], H)
    sl["legs"][k + "_[y,x,z,width_x,width_z]"] = rows
for z in np.arange(S[:, 2].min(), S[:, 2].max(), 0.025 * H):
    q = S[(np.abs(S[:, 0]) < 0.01 * H) & (np.abs(S[:, 2] - z) < 0.006 * H), 1]
    if len(q) > 3: sl["midline"].append([round(float(v), 4) for v in (z, q.min(), q.max())])
json.dump(sl, open(path("docs", "model_slices.json"), "w"))
fig, ax = plt.subplots(1, 3, figsize=(30, 13), gridspec_kw={"width_ratios": [2.2, 1, 1]})
for k, (a, b) in enumerate(((2, 1), (0, 1), (0, 2))): ruler(ax[k], a, b, S[::2])
for k, r in sl["legs"].items():
    r = np.array(r)
    if len(r): ax[0].plot(r[:, 2], r[:, 0], ".-", ms=4, lw=0.8, label=k[:2]); ax[1].plot(r[:, 1], r[:, 0], ".-", ms=4, lw=0.8)
for p in pieces[1:]: ax[0].plot(p["center"][2], p["center"][1], "x", c="k", ms=5); ax[0].annotate(str(p["pieceId"]), (p["center"][2], p["center"][1]), fontsize=7)
ax[0].legend(); ax[0].set_title("side: the head must be on the RIGHT (+z); x = loose pieces"); ax[1].set_title("front/back"); ax[2].set_title("top: head up"); fig.tight_layout(); fig.savefig(path("docs", "model_views.png"), dpi=75)
if reg:
    fig, ax = plt.subplots(1, 4, figsize=(24, 8)); TT = T[pid[T[:, 0]] == body]
    for a, k in zip(ax, ("LF", "RF", "LH", "RH")):
        q = F[k] * s - [x0, 0, 0]; m = (P[TT][:, :, 1].max(1) < 0.08 * H); t = TT[m]; hgt = P[t][:, :, 1].mean(1); o = np.argsort(-hgt)
        pc = a.tripcolor(P[:, 0], P[:, 2], t[o], facecolors=np.clip(hgt[o] / H, 0, 0.02), cmap="viridis", edgecolors="k", linewidth=0.15); a.set_xlim(q[:, 0].min() - 0.01 * H, q[:, 0].max() + 0.01 * H); a.set_ylim(q[:, 2].min() - 0.01 * H, q[:, 2].max() + 0.01 * H)
        a.set_aspect("equal"); a.set_title(k + " sole: dark = on the floor"); [a.plot(v[0], v[2], "r+", ms=12) for v in reg[k].values()]
    fig.tight_layout(); fig.savefig(path("docs", "model_paws.png"), dpi=60)
g.setPointFloatAttribValues("P", P.astype(float).ravel().tolist())
if g.findVertexAttrib("N"):
    N = np.array(g.vertexFloatAttribValues("N")).reshape(-1, 3) @ RM; g.setVertexFloatAttribValues("N", N.astype(float).ravel().tolist())
for a in list(g.pointAttribs()):
    if a.name() not in ("P", "pieceId"): a.destroy()
g.saveToFile(MESH)
if guess: notes.append("the direction was guessed (turn %d): look at docs/model_views.png and write it in the config" % turn)
if openb: k = P[[a for (a, b), n in ed.items() if n == 1 and pid[a] == body]]; notes.append("%d open edges on the body, around %s (spread %s): a mouth or nostril left open is normal, seams that did not weld are not" % (openb, np.median(k, 0).round(3).tolist(), np.ptp(k, axis=0).round(3).tolist()))
if max(np.ptp(P[:, 2]), 1e-9) < np.ptp(P[:, 0]): notes.append("wider than long: is it facing +Z?")
rep = {"name": C["name"], "H": H, "scale": s, "turn": turn, "points": [n0, len(P)], "triangles": len(T), "body_piece": int(body), "open_edges": openb, "nonmanifold_edges": nonman, "pads_moved_mm": round(moved, 1), "symmetry": sym,
       "size_m": np.ptp(P, axis=0).round(4).tolist(), "support": reg, "support_check": sup, "pieces": pieces, "notes": notes}
json.dump(rep, open(path("docs", "model_report.json"), "w"), indent=1, default=str)
print("withers read at z %.3f: %.4f of the file = %.3f m" % (zw * s, withers, withers * s))
print("%s: %d points after the weld (%d before), %d triangles, %d pieces; size %s m; turn %d" % (C["name"], len(P), n0, len(T), len(pieces), rep["size_m"], turn))
print("body: %d open edges, %d non-manifold; mirror error median %.1f mm, p95 %.1f mm; pads lowered up to %.1f mm" % (openb, nonman, sym["median_mm"], sym["p95_mm"], moved))
if sup is not None: print(SC["report"](sup))
for x in notes: print("NOTE " + x)
print("saved geo/mesh.bgeo.sc; %.0f s" % (time.time() - T0)); hou.exit(0, suppress_save_prompt=True)
