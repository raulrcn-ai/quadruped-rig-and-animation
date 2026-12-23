"""The rig as a function, for the test and animation scripts (Houdini 22, APEX rig; hython).

    import rig_eval as R; R.load("paw_test.json")          opens the scene in memory; it is never saved
    W = R.evaluate({"L_frontfootBall_ctrl_r": (20, 0, 0)})  world matrices of the joints (about 2.5 ms)
    Pm, M = R.skin(W)                                       deformed points, by the weights of Base.shp

The skin was compared with the one of `sceneinvoke` on the approved fox walk: 0.05 mm at most (22.0.466).
`paw_test.json` (one per character) is described in `references/method/paw-test.md`.
"""
import json
import os
import sys

import hou
import apex
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import check_pose as CP      # noqa: E402
import paw_phases as PP      # noqa: E402

LIMITS = dict(curl_deg=5.0, flipped_pct=0.5, crushed_pct=1.0, estimated_over_deg=5.0, sole_fold_pct=2.0)


def load(config, hip=None, contract=None):
    """Loads the scene and the character; every name below becomes a global of this module."""
    C = json.load(open(config, encoding="utf-8")); base = os.path.dirname(os.path.abspath(config))
    path = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    H = C["H"]; GAP = C.get("stance_gap", 0.0045 * H); LIMITS["gap_mm"] = GAP * 1000; LIMITS.update(C.get("limits", {}))
    hip = os.path.abspath(hip or path(C["hip"])); contract = contract or (path(C["contract"]) if C.get("contract") else None)
    if hou.isUIAvailable(): sys.exit("run it with hython: it replaces the scene that is open")
    hou.hipFile.load(hip.replace("\\", "/"), suppress_save_prompt=True, ignore_load_warnings=True)
    globals().update(C=C, base=base, path=path, H=H, GAP=GAP, hip=hip, contract=contract)
    global rig_geo, part, G, JOINTS, PARMS, ZERO, W0, shp, tmp, ug, P0, N, cap, Wt, TRI, B0inv, P0h, tab, LOCK, PAWS, W0h, BODY, REST_OUT
    # ---------------------------------------------------------------- rig graph, rest pose, skin weights
    rig_geo = hou.node(C["rig_node"]).geometry()
    part = {p.attribValue("name"): p for p in rig_geo.prims()}
    G = apex.Graph(); G.loadFromGeometry(part["Base.rig"].getEmbeddedGeometry()); G.compileProgram()
    JOINTS = part["Base.skel"].getEmbeddedGeometry().pointStringAttribValues("name")
    PARMS = set(part["Base.rig"].getEmbeddedGeometry().pointStringAttribValues("name"))
    ZERO = {}                                     # every channel the test touches goes back to 0 between poses
    evaluate({}); W0 = evaluate({})
    shp = part["Base.shp"].getEmbeddedGeometry().freeze()
    tmp = hou.node("/obj").createNode("geo", "paw_test"); st = tmp.createNode("stash"); st.parm("stash").set(shp)
    un = tmp.createNode("captureattribunpack"); un.setInput(0, st); ug = un.geometry()
    P0 = np.array(ug.pointFloatAttribValues("P")).reshape(-1, 3); N = len(P0)
    cap = [c.split("/")[-1] for c in ug.attribValue("boneCapture_pCaptPath")]
    Wt = np.zeros((N, len(cap)))
    for i, pt in enumerate(ug.points()):
        for k, w in zip(pt.attribValue("boneCapture_index"), pt.attribValue("boneCapture_data")):
            if k >= 0: Wt[i, k] += w
    Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-9)
    TRI = np.array([[p.number() for p in (pr.points()[0], pr.points()[j], pr.points()[j + 1])]
                    for pr in ug.prims() for j in range(1, len(pr.points()) - 1)])
    B0inv = np.stack([np.linalg.inv(W0[c]) for c in cap]); P0h = np.c_[P0, np.ones(N)]
    tab = CP.load_table(path(C["range_table"])) if C.get("range_table") else None
    LOCK = {}
    if contract:
        for c in json.load(open(contract))["controls"].values(): LOCK.update(c.get("limits", {}))
    else:                                         # no contract yet: the locks written on the controls of the rig
        for n in G.allNodes():
            q = G.getNodeProperties(n)
            for k in "tr":
                if "min_lock:" + k in q.keys(): LOCK["%s_%s" % (G.nodeName(n), k)] = [list(q["min_lock:" + k]), list(q["max_lock:" + k])]
    # ---------------------------------------------------------------- the paws: joints, controls, regions of the sole
    PAWS = {}
    for name, spec in C["paws"].items():
        js = spec["joints"]                       # [upper (elbow/knee), wrist/hock, toe base, toe tip]
        ctl = spec["controls"]
        missing = [c for c in ctl.values() if c[:-2] not in PARMS and c not in PARMS]
        cof = ctl["hoof"][:-2] if "hoof" in ctl else None      # coffin joint: the hoof turns against the pastern
        own = [i for i, c in enumerate(cap) if c in js[1:] + [cof]]
        w = Wt[:, own].sum(1)
        sole = np.where((w > 0.5) & (P0[:, 1] < 0.12 * H))[0]
        z0, z1 = P0[sole, 2].min(), P0[sole, 2].max(); t = (P0[:, 2] - z0) / (z1 - z0)
        insole = np.zeros(N, bool); insole[sole] = True
        reg = {"pad": np.where(insole & (t > 0.30) & (t < 0.50))[0]}
        toes = insole & (t > 0.55) & (t < 0.90); q = np.quantile(P0[toes, 0], [0, .25, .5, .75, 1])
        for d in range(4): reg["toe%d" % (d + 1)] = np.where(toes & (P0[:, 0] >= q[d]) & (P0[:, 0] <= q[d + 1]))[0]
        tri = TRI[(w[TRI] > 0.3).all(1)]
        PAWS[name] = dict(spec, coffin=cof, carrier=cof or js[2], reg=reg, sole=sole, tri=tri, missing=missing, kind=spec["kind"], hoofed=spec["kind"] in C.get("hoofed", []), sg=1 if spec["side"] == "L" else -1)
    W0h = {k: hou.Matrix4(v.tolist()) for k, v in W0.items()}
    BODY = {k: np.array(v, float) for k, v in C.get("body", {}).items()}
    evaluate({})
    for n, s in PAWS.items():                     # a hoof is rigid: its pivots are points of the hoof itself, carried by the coffin joint (by the toe-base joint in a rig without one)
        if s["hoofed"]: q = {w: pivot(n, w) for w in ("heel", "tip")}; s["hoof"] = {w: np.r_[q["heel" if w == "heel" else "tip"], 1.0] @ np.linalg.inv(W0[s["carrier"]]) for w in ("heel", "ball", "tip")}
    REST_OUT = {n: inside(W0, P0, s["joints"][:3]) for n, s in PAWS.items()}


def pos(W, j):
    return W[j][3, :3]


def pivot(name, which):
    """World position of a reverse-foot pivot (heel, ball, tip) after the last evaluate()."""
    if "hoof" in PAWS[name]: return (PAWS[name]["hoof"][which] @ np.array(G.getNodeOutputData(PAWS[name]["carrier"], "xform").asTupleOfTuples()))[:3]
    n = PAWS[name].get("pivots", {}).get(which) or PAWS[name]["controls"][which][:-2]
    n = n + "_pivot" if n + "_pivot" in PARMS else n
    t = G.getNodeOutputData(n, "xform").extractTranslates(); return np.array([t[0], t[1], t[2]])



def hoof_rest(name):
    """Fetlock, coffin joint and tip pivot of a hoof at rest, (y, z). Without a coffin joint, any point of the line does."""
    s = PAWS[name]; b = pos(W0, s["joints"][2])[1:]; t = (s["hoof"]["tip"] @ W0[s["carrier"]])[1:3]; j = pos(W0, s["joints"][3])[1:]
    return b, (pos(W0, s["coffin"])[1:] if s["coffin"] else (b + j) / 2), t, j


def pastern(name, line, hoof=0.0):
    """Turn of the pastern that puts the line fetlock > toe joint at `line` degrees from rest with the hoof at `hoof` (0 = flat);
    + = the front end goes up, so a sinking fetlock is +. Stops where the pastern cannot go further."""
    b, c, _, j = hoof_rest(name); C_, D = c - b, j - c; v = C_ + D; n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
    if n[0] * C_[1] - n[1] * C_[0] < 0: n = -n
    d = np.radians(hoof - line); D = np.array([D[0] * np.cos(d) + D[1] * np.sin(d), D[1] * np.cos(d) - D[0] * np.sin(d)])
    q = np.clip(-(n @ D) / np.linalg.norm(C_), -1, 1); return float(np.degrees(np.arcsin(q) - np.arctan2(n @ C_, n[0] * C_[1] - n[1] * C_[0]))) + line


def evaluate(parms):
    d = apex.Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    G.setParms(d); G.executeProgram()
    return {j: np.array(G.getNodeOutputData(j, "xform").asTupleOfTuples()) for j in JOINTS}


def skin(W):
    M = np.einsum("bij,bjk->bik", B0inv, np.stack([W[c] for c in cap]))
    return np.einsum("nb,ni,bij->nj", Wt, P0h, M, optimize=True)[:, :3], M


def curl(W, js):                              # toe base bend from rest, + = palmar (the tip goes down)
    p = [pos(W, j) for j in js]; r = [pos(W0, j) for j in js]
    return -(PP.paw_angles(p)[1] - PP.paw_angles(r)[1])


def clip(d):                                  # what the animator would really get: every value stops at its lock
    got, cut = {}, {}
    for k, v in d.items():
        if k in LOCK:
            lo, hi = np.array(LOCK[k][0]), np.array(LOCK[k][1]); u = np.clip(v, lo, hi)
            for i in range(3):
                if abs(u[i] - v[i]) > 0.5: cut[k + "xyz"[i]] = (float(v[i]), float(u[i]))
            v = u
        got[k] = v
    return got, cut


def rows(W, js):
    if not tab: return []
    return [l for l in CP.check({k: hou.Matrix4(v.tolist()) for k, v in W.items()}, W0h, tab)
            if any(l["item"].startswith(j + " ") for j in js)]


def split_rows(W, chain):
    """Rows out of the table. A limit that is only ESTIMATED does not fail a pose for a small excess: it becomes a note."""
    bad, note = [], []
    for l in rows(W, chain):
        if l["ok"]: continue
        j = l["item"].split(" ")[0]; lo, hi = l["span"]; over = max(lo - l["value"], l["value"] - hi)
        mv = next((m for m in tab["joints"][j]["motions"].values() if m["name"] in l["item"]), {})
        soft = "ESTIMATED" in mv.get("source", "") and over <= LIMITS["estimated_over_deg"]
        (note if soft else bad).append("%s %.0f, limit %g to %g%s" % (l["item"], l["value"], lo, hi, " (estimated)" if soft else ""))
    return bad, note


def lowest(Pm, s):
    return {r: float(Pm[i, 1].min() - P0[i, 1].min()) for r, i in s["reg"].items()}


def inside(W, Pm, js):                        # joints out of the deformed skin: winding number of the closed body mesh
    out = []; V = Pm[TRI]
    for j in js:
        q = V - pos(W, j); n = np.linalg.norm(q, axis=2)
        num = np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2]))
        den = n.prod(1) + np.einsum("ij,ij->i", q[:, 0], q[:, 1]) * n[:, 2] + np.einsum("ij,ij->i", q[:, 1], q[:, 2]) * n[:, 0] + np.einsum("ij,ij->i", q[:, 2], q[:, 0]) * n[:, 1]
        if abs(np.arctan2(num, den).sum() / (2 * np.pi)) < 0.5: out.append(j)
    return out


def measure(name, ph, got, cut, target, W=None):
    s = PAWS[name]; js = s["joints"]
    W = W or evaluate({**ZERO, **BODY, **got}); Pm, M = skin(W)
    tri = s["tri"]; cr = lambda Q: np.cross(Q[tri[:, 1]] - Q[tri[:, 0]], Q[tri[:, 2]] - Q[tri[:, 0]])
    n0, n1 = cr(P0), cr(Pm); area0, area1 = np.linalg.norm(n0, axis=1), np.linalg.norm(n1, axis=1)
    own = Wt[tri].mean(1).argmax(1); nr = np.einsum("ni,nij->nj", n0, M[own][:, :3, :3])        # rest normal carried by its bone
    cosine = np.einsum("ij,ij->i", nr, n1) / np.maximum(area0 * area1, 1e-20); big = area0 > 0.05 * np.median(area0)
    # reach: the IK chain that does not get to its target leaves the paw short along the leg
    goal = pos(W, js[1]); probe = s.get("ik_hook"); reach = 0.0
    if probe: h = G.getNodeOutputData(probe, "xform").extractTranslates(); reach = float(np.linalg.norm(goal - np.array([h[0], h[1], h[2]]))) * 1000
    hts = {k: v * 1000 for k, v in lowest(Pm, s).items()}; out_rows, note_rows = split_rows(W, s.get("chain", js))
    flip = big & (cosine < -0.2); fold = np.zeros(len(tri), bool)
    if curl(W, js) > 30:                      # (faces wind clockwise: n0 points inward) the sole folds under curled toes: its crease is a note, up to sole_fold_pct
        fold = flip & (n0[:, 1] > 0.5 * area0) & (np.linalg.norm(P0[tri].mean(1) - pos(W0, js[2]), axis=1) < 0.12 * H)
        if 100.0 * fold.sum() / big.sum() > LIMITS["sole_fold_pct"]: fold[:] = False
    worst = P0[tri[flip]].mean(1) if flip.any() else np.zeros((0, 3))
    m = dict(hoofed=s["hoofed"], curl=curl(W, js), curl_target=target, turns=PP.paw_angles([pos(W, j) for j in js]), rest_turns=PP.paw_angles([pos(W0, j) for j in js]),
             outside=inside(W, Pm, js[:3]), table_out=out_rows, table_notes=note_rows,
             clipped=dict(cut, **{"no control for " + c: (1, 0) for c in s["missing"]}), reach_mm=reach, heights=hts,
             lowest_mm=float((Pm[s["sole"], 1] - P0[s["sole"], 1].min()).min()) * 1000,
             flipped_pct=100.0 * float((flip & ~fold).sum() / big.sum()), sole_fold_faces=int(fold.sum()), crushed_pct=100.0 * float((area1[big] < 0.1 * area0[big]).mean()),
             flipped_at_rest_m=[[round(float(x), 3) for x in q] for q in worst[:12]], flipped_count=int(flip.sum()),
             stretched_pct=100.0 * float((area1[big] > 2.5 * area0[big]).mean()))
    return m, W, Pm
