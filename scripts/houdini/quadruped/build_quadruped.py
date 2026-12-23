"""Builds the whole rig of a quadruped from a clean mesh and a joint table (Houdini 22, APEX; hython). About 20 s.

    hython build_quadruped.py <rig.json> <out.hip>

Skeleton, final weights, native components (Root, Spine, Neck, Limb, Foot), the corrections the native components need, controls,
range-of-motion table, locks, scene. Every distance scales with H. Also writes next to the .hip, in docs/: range_of_motion.json,
paw_test.json (for paw_phase_test.py, rig_check.py and the clip scripts) and build_report.json.

rig.json (paths relative to it):
    {"name": "fox", "mesh": "geo/mesh.bgeo.sc", "joints": "joints.txt", "H": 0.40,
     "skin": {"mouth_line": [[z, y], ...], "rigid_pieces": {"0": "head", "2": "mouth"}, "patch": <own weights script>},   (optional)
     "range_changes": {"L_frontball": {"flexion": [-98.4, null, "source"]}}, "swing_curl": {"front": 64, "hind": 66},   (optional)
     "plantigrade": ["hind"],          (optional: the pairs of feet that stand on the whole sole)
     "hoofed": ["front", "hind"]}      (optional: the pairs of feet that stand on a hoof; give them a coffin joint, L_frontcoffin and
                                        L_hindcoffin, between ball and toe in the joint table, and "coronet" in "skin":
                                        {"front": [[z, y] at the heel, [z, y] at the front], "hind": ...}, the top edge of the hoof)
Mesh: +Z forward, +X the character's left, floor at y = 0, metres, welded, point attribute pieceId (prep_model.py leaves it so).
Joint table: the names of examples/houdini/h22/joints_quadruped.txt. Another set of joints needs another assembly.
"""
import json
import math
import os
import shutil
import sys
import time

import hou
import apex
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [os.path.join(ROOT, "scripts", "common")]
import check_pose as CP       # noqa: E402
import range_table as RT      # noqa: E402

FEET = (("frontfoot", "carpus", "frontball", "fronttoe"), ("hindfoot", "hock", "hindball", "hindtoe"))
L_FK, R_FK, C_FK, C_STRONG = (0.45, 0.75, 1.0), (1.0, 0.55, 0.5), (1.0, 0.92, 0.45), (1.0, 0.8, 0.1)
L_IK, R_IK = (0.15, 0.4, 1.0), (1.0, 0.25, 0.15)
LEGFK = ("scapula", "shoulder", "elbow", "carpus", "frontball", "hip", "knee", "hock", "hindball")
CHILD = {"scapula": "shoulder", "shoulder": "elbow", "elbow": "carpus", "carpus": "frontball", "frontball": "fronttoe",
         "hip": "knee", "knee": "hock", "hock": "hindball", "hindball": "hindtoe"}


class Rig:
    """Evaluates the Base.rig of a node."""
    def __init__(self, node):
        geo = node.geometry(); self.part = {p.attribValue("name"): p for p in geo.prims()}
        self.G = apex.Graph(); self.G.loadFromGeometry(self.part["Base.rig"].getEmbeddedGeometry()); self.G.compileProgram()
        self.joints = self.part["Base.skel"].getEmbeddedGeometry().pointStringAttribValues("name"); self.set({})

    def set(self, parms):
        d = apex.Dict()
        for k, v in parms.items(): d[k] = hou.Vector3(v)
        self.G.setParms(d); self.G.executeProgram()
        return self

    def m(self, name): return np.array(self.G.getNodeOutputData(name, "xform").asTupleOfTuples())
    def p(self, name): return self.m(name)[3, :3]
    def world(self): return {j: self.G.getNodeOutputData(j, "xform") for j in self.joints}


def surface(P, T, n, seed=1):
    """n points spread evenly over the triangles."""
    r = np.random.default_rng(seed); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    w = np.linalg.norm(np.cross(b - a, c - a), axis=1); k = r.choice(len(T), n, p=w / w.sum())
    u, v = r.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    return a[k] + u[:, None] * (b[k] - a[k]) + v[:, None] * (c[k] - a[k])


def seg_dist(Q, a, b):
    ab = b - a; t = np.clip((Q - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(Q - (a + t[:, None] * ab), axis=1)


def main():
    t0 = time.time(); cfg, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    if os.path.exists(out): sys.exit("never overwrite: " + out)
    C = json.load(open(cfg, encoding="utf-8")); base = os.path.dirname(cfg); at = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    H, name = C["H"], C["name"]; K = H / 0.4; docs = os.path.join(os.path.dirname(out), "docs"); os.makedirs(docs, exist_ok=True)
    text = open(at(C["joints"]), encoding="utf-8").read(); J, ntail = RT.read_joints(text)
    CHILD.update({k + "ball": k + "coffin" for k in ("front", "hind") if "L_%scoffin" % k in J}); CHILD.update(frontcoffin="fronttoe", hindcoffin="hindtoe")
    table = RT.build(text, C.get("range_changes"), name); report = {"notes": table["warnings"], "seconds": {}}
    say = lambda k: (report["seconds"].__setitem__(k, round(time.time() - t0, 1)), print("%6.1f s  %s" % (time.time() - t0, k), flush=True))
    if hou.isUIAvailable(): sys.exit("run it with hython: it clears the scene that is open")
    hou.hipFile.clear(suppress_save_prompt=True)
    g = hou.node("/obj").createNode("geo", name)

    def null(n, inp): x = g.createNode("null", n); x.setInput(0, inp); return x

    def pysop(n, file, inputs, strings=None, floats=None):
        x = g.createNode("python", n); t = x.parmTemplateGroup()
        for k, v in (strings or {}).items():
            q = hou.StringParmTemplate(k, k, 1); q.setTags({"editor": "1"}); t.append(q)
        for k, v in (floats or {}).items(): t.append(hou.FloatParmTemplate(k, k, 1, default_value=(float(v),)))
        x.setParmTemplateGroup(t)
        for k, v in (strings or {}).items(): x.parm(k).set(v)
        path = os.path.join(HERE, file) if not file.startswith("examples") else os.path.join(ROOT, file)
        x.parm("python").set(open(path, encoding="utf-8").read())
        for i, a in enumerate(inputs): x.setInput(i, a)
        return x

    # ---------------------------------------------------------------- mesh, skeleton, final weights
    f = g.createNode("file", "mesh"); f.parm("file").set(at(C["mesh"]).replace("\\", "/")); mesh = null("OUT_mesh", f); mg = mesh.geometry()
    P = np.array(mg.pointFloatAttribValues("P")).reshape(-1, 3); pid = np.array(mg.pointIntAttribValues("pieceId")); body = np.bincount(pid).argmax()
    T = np.array([[pr.vertex(a).point().number() for a in (0, i, i + 1)] for pr in mg.prims() for i in range(1, pr.numVertices() - 1)])
    TB = T[pid[T[:, 0]] == body]; S = surface(P, TB, 1000000)
    # ---------------------------------------------------------------- footprint of each paw, and the toe joint on the line ball -> claw tip
    B = P[pid == body]; foot = {}
    for ft, ankle, ball, toe in FEET:
        near = np.minimum(seg_dist(B * [1, 0, 1], J["L_" + ankle] * [1, 0, 1], J["L_" + ball] * [1, 0, 1]),
                          seg_dist(B * [1, 0, 1], J["L_" + ball] * [1, 0, 1], J["L_" + toe] * [1, 0, 1])) < 0.10 * H
        reg = B[near & (B[:, 0] > 0.0125 * H) & (B[:, 1] < 0.075 * H)]; fp = reg[reg[:, 1] < 0.00125 * H]
        if len(fp) < 4: sys.exit("%s: %d points of the sole on the floor; run the support check of the model first" % (ft, len(fp)))
        xc, zb = np.median(fp[:, 0]), J["L_" + ball][2]; band = fp[np.abs(fp[:, 2] - zb) < 0.015 * H]
        if not len(band): band = fp
        low = reg[(reg[:, 1] < 0.03 * H) & (np.abs(reg[:, 0] - xc) < 0.03 * H)]; tip = low[np.argmax(low[:, 2])]
        foot[ft] = dict(reg=reg, centre=fp.mean(0) * [1, 0, 1], goal={"Heel_ctrl": [xc, 0, fp[:, 2].min()], "ToeTip_ctrl": [tip[0], 0, tip[2]],
                        "TiltA_ctrl": [band[:, 0].max(), 0, zb], "TiltB_ctrl": [band[:, 0].min(), 0, zb]})
    for ft, _, ball, toe in FEET:                 # off that line the native Foot turns the toes at rest and the sides stop matching
        q = J["L_" + ball] + 0.85 * (np.array(foot[ft]["goal"]["ToeTip_ctrl"]) - J["L_" + ball]); report["toe_moved_mm_" + ft] = round(float(np.linalg.norm(q - J["L_" + toe])) * 1000, 1)
        put = {"L_" + toe: q}; cof = "L_" + ball[:-4] + "coffin"
        if cof in J: b_ = J["L_" + ball]; n_ = np.cross([0, 1, 0], q - b_); n_ /= np.linalg.norm(n_); put[cof] = J[cof] - n_ * ((J[cof] - b_) @ n_)      # in the upright plane of ball and tip: 0.6 mm out of it turned the fetlock 0.24 deg at rest
        rows_ = text.splitlines()
        for i, l in enumerate(rows_):
            f_ = l.split("|")
            if f_[0].strip() in put: f_[2] = " %.5f %.5f %.5f " % tuple(put[f_[0].strip()]); rows_[i] = "|".join(f_)
        text = "\n".join(rows_)
    J, ntail = RT.read_joints(text); table = RT.build(text, C.get("range_changes"), name); report["notes"] = table["warnings"]
    skel = null("OUT_skel", pysop("tags", "tags_sop.py", [pysop("skeleton", "skeleton_sop.py", [], {"table": text})]))
    shapes = pysop("capture_shapes", "capture_shapes_sop.py", [mesh, skel], floats={"H": H})
    aj = g.createNode("kinefx::attachjointgeo", "capture_shapes_attach"); aj.setInput(0, skel); aj.setInput(1, shapes)
    aj.parm("role").set("capture"); aj.parm("userestposeattrib").set(0); js = "spine1 spine2 spine3 chest pelvis".split(); aj.parm("shapes").set(len(js))
    for i, j in enumerate(js, 1): aj.parm("group%d" % i).set("@name=" + j); aj.parm("shapename%d" % i).set("shape_" + j); aj.parm("shape_worldtrans%d" % i).set(1)
    cap = g.createNode("kinefx::jointcapturebiharmonic", "capture"); cap.setInput(0, mesh); cap.setInput(1, aj)
    cap.parm("skelgroup").set("@name!=root"); cap.parm("tetmethod").set(3); cap.parm("maxiter").set(5); cap.parm("useenlargeoffset").set(1)
    up = g.createNode("captureattribunpack", "weights_unpack"); up.setInput(0, cap)
    skin = dict(C.get("skin", {}))
    if skin.get("patch"): skin["patch_rows"] = json.load(open(at(skin["patch"]), encoding="utf-8"))      # travels inside the .hip
    wt = pysop("weights", "weights_sop.py", [up, skel], {"skin": json.dumps(skin)}, {"H": H, "limbFull": 0.075, "limbZero": 0.115, "tailFull": 0.0875, "tailZero": 0.1375})
    pa = g.createNode("captureattribpack", "weights_pack"); pa.setInput(0, wt); capn = null("OUT_capture", pa); capn.cook(force=True)
    report["weights"] = wt.comment().split("\n"); say("skeleton and weights")

    # ---------------------------------------------------------------- native components
    pk = g.createNode("apex::packcharacter", "pack"); pk.setInput(1, capn); pk.setInput(2, skel)
    fk = ["tail%d" % i for i in range(ntail)] + (["jaw"] if "jaw" in J else []) + [s + e for s in ("L_", "R_") for e in ("ear1", "ear2", "ear3", "frontcoffin", "hindcoffin") if "L_" + e in J]
    pk.parm("charname").set(name); pk.parm("addbaserig").set(1); pk.parm("tpromotegroup").set(""); pk.parm("rpromotegroup").set(" ".join(fk))

    def comp(n, src, parms, inp):
        x = g.createNode("apex::autorigcomponent::3.0", n); x.parm("inputguidename").set("Guides.skel")
        x.parm("componentsource").set(src); x.parm("componentsource").pressButton()
        for k, v in parms.items(): x.parm(k).set(v)
        x.setInput(0, inp); return x
    limb = {"leveltip": 1, "levelroot": 1, "usetwist": 0}
    c = comp("c_root", "root", {}, pk); c = comp("c_spine", "spine", {"rootparent": "#root"}, c); c = comp("c_neck", "neck", {"rootparent": "chest"}, c)
    c = comp("c_frontleg", "limb", {"segments": "L_frontleg R_frontleg", "clavicle": "#clavicle", "clavicleamount": 0.0, **limb}, c)
    c = comp("c_hindleg", "limb", {"segments": "L_hindleg R_hindleg", "clavicle": "", **limb}, c)
    c = comp("c_frontfoot", "foot", {"segments": "L_frontfoot R_frontfoot", "toesegments": ""}, c)
    c = comp("c_hindfoot", "foot", {"segments": "L_hindfoot R_hindfoot", "toesegments": ""}, c)

    # ---------------------------------------------------------------- pivots of the reverse foot, fitted to the footprint
    BLOCK = (("heeloffset", "Heel_ctrl", "xyz"), ("toeoffset", "ToeTip_ctrl", "xz"), ("tiltoffseta", "TiltA_ctrl", "xyz"), ("tiltoffsetb", "TiltB_ctrl", "xyz"))
    now = lambda: {ft: {k: r.p("L_" + ft + k) for _, k, _ in BLOCK} for r in [Rig(c)] for ft in foot}
    for it in range(3):                           # both feet move in the same cook
        cur = now(); err = max(np.linalg.norm(cur[ft][k] - np.array(foot[ft]["goal"][k])) for ft in foot for _, k, _ in BLOCK)
        if err < 1e-5 * H: break
        for pn, k, axes in BLOCK:
            cur = now(); cols = {ft: [] for ft in foot}
            for a in axes:
                for ft in foot: q = g.node("c_" + ft).parm(pn + a); q.set(q.eval() + 0.025 * H)
                new = now()
                for ft in foot: q = g.node("c_" + ft).parm(pn + a); q.set(q.eval() - 0.025 * H); cols[ft].append((new[ft][k] - cur[ft][k]) / (0.025 * H))
            for ft in foot:
                d = np.linalg.lstsq(np.array(cols[ft]).T, np.array(foot[ft]["goal"][k]) - cur[ft][k], rcond=None)[0]
                for a, v in zip(axes, d): q = g.node("c_" + ft).parm(pn + a); q.set(q.eval() + float(v))
    report["foot_pivot_error_mm"] = round(err * 1000, 4); say("components and foot pivots")

    # ---------------------------------------------------------------- corrections, in this order
    a, b, d = (P[TB[:, i]] for i in range(3)); v = np.einsum("ij,ij->i", a, np.cross(b, d)); cog = (((a + b + d) / 4) * v[:, None]).sum(0) / v.sum()
    cf, ch = foot["frontfoot"]["centre"], foot["hindfoot"]["centre"]; mir = lambda q: [-float(q[0]), float(q[1]), float(q[2])]
    data = {"main": [0, 0, float(cf[2] + ch[2]) / 2], "cog_centre_of_volume": [0, float(cog[1]), float(cog[2])],
            "L_frontfootAnkle_ik": cf.tolist(), "R_frontfootAnkle_ik": mir(cf), "L_hindfootAnkle_ik": ch.tolist(), "R_hindfootAnkle_ik": mir(ch)}
    s = pysop("rig_reframe", "reframe_sop.py", [c], {"data": json.dumps(data)}); s = pysop("rig_ik_rest_fix", "ik_rest_fix_sop.py", [s])
    s = pysop("rig_scapula_aim", "examples/houdini/h22/scapula_aim_sop.py", [s])

    def is_in(q):
        w = P[TB] - q; n = np.linalg.norm(w, axis=2); num = np.einsum("ij,ij->i", w[:, 0], np.cross(w[:, 1], w[:, 2]))
        den = n.prod(1) + (w[:, 0] * w[:, 1]).sum(1) * n[:, 2] + (w[:, 1] * w[:, 2]).sum(1) * n[:, 0] + (w[:, 2] * w[:, 0]).sum(1) * n[:, 1]
        return abs(np.arctan2(num, den).sum() / (2 * np.pi)) > 0.5
    pole, clear = {}, 0.091 * H
    for leg, (r_, e, t) in {"frontleg": ("L_shoulder", "L_elbow", "L_carpus"), "hindleg": ("L_hip", "L_knee", "L_hock")}.items():
        A, E, Z = J[r_], J[e], J[t]; ln = np.linalg.norm(Z - A); u = (Z - A) / ln; q = A + u * ((E - A) @ u); n = (E - q) / np.linalg.norm(E - q); up_ = np.linalg.norm(E - A)
        for x in np.arange(((E - A) @ u) / ln, 0.98, 0.01):
            q = A + u * x * ln + n * up_; gap = np.linalg.norm(S - q, axis=1).min()
            if gap >= clear and q[1] > clear and not is_in(q): break
        pole["L_" + leg] = {"pole": q.tolist()}; pole["R_" + leg] = {"pole": mir(q)}; report["pole_%s_clearance_mm" % leg] = round(float(gap) * 1000, 1)
    s = pysop("rig_pole", "pole_auto_sop.py", [s], {"data": json.dumps(pole)}); s = pysop("rig_toe_pin", "toe_pin_sop.py", [s])
    s = pysop("rig_paw_switch", "paw_switch_sop.py", [s]); s = pysop("rig_hide", "hide_sop.py", [s]); s.cook(force=True); say("corrections")

    # ---------------------------------------------------------------- controls: shapes, colours, locks of the table
    R = Rig(s); A3 = {j: R.m(j)[:3, :3] for j in R.joints}; PJ = {j: R.p(j) for j in R.joints}
    LOW = np.random.default_rng(2).permutation(len(S))[:300000]

    def section(q, nrm, reach=0.5):               # nearest skin in 36 directions around the bone
        nrm = nrm / np.linalg.norm(nrm); u = np.cross(nrm, [0, 1, 0] if abs(nrm[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(nrm, u)
        o = S - q; o = o[np.abs(o @ nrm) < 0.004 * H]; x, y = o @ u, o @ w; rr = np.hypot(x, y); keep = rr < reach * H
        k = ((np.degrees(np.arctan2(y[keep], x[keep])) + 180) // 10).astype(int) % 36; rr = rr[keep]; near = [rr[k == i].min() for i in range(36) if (k == i).any()]
        return float(np.percentile(near, 75)) if len(near) >= 24 else 0.04 * H

    def child(j):
        s_, b_ = (j[:2], j[2:]) if j[:2] in ("L_", "R_") else ("", j)
        if b_ in CHILD: return s_ + CHILD[b_]
        if b_.startswith("ear"): return s_ + {"ear1": "ear2", "ear2": "ear3", "ear3": "ear_end"}[b_]
        if b_.startswith("tail"): i = int(b_[4:]) + 1; return "tail%d" % i if i < ntail else "tail_end"
        return {"jaw": "jaw_end"}.get(b_)
    CONFIG, ring = [], (0, 90, 0); unit = 0.125   # the native shapes are 0.125 m wide

    def add(grp, shape, size, col, t=(0, 0, 0), r=(0, 0, 0)):
        size = size if isinstance(size, tuple) else (size,) * 3; CONFIG.append((grp, shape, t, r, tuple(x / unit for x in size), col))

    def loop(j, grp, col, scale=1.15, frac=0.35):
        k = child(j); q = PJ[j] + frac * (PJ[k] - PJ[j]) if k in PJ else PJ[j]; rad = min(scale * section(q, A3[j][0]), 0.25 * H); add(grp, "circle_wires", 2 * rad, col, r=ring); return rad
    add("C_main", "circle_wires", 2.25 * H, C_STRONG, r=(90, 0, 0)); add("C_cog_ctrl", "circle_wires", 0.75 * H, C_STRONG, r=(90, 0, 0))
    for j in ("pelvis", "chest"): add("C_%s_ctrl" % j, "circle_wires", 2 * min(1.15 * section(PJ[j], np.array([0, 0, 1.0])), 0.25 * H), C_FK)
    for j in [x for x in fk if x[:2] not in ("L_", "R_")]: loop(j, j, C_FK)
    for grp, j in (("C_spineMid_ctrl", "spine2"), ("C_neckRoot_ctrl", "neck1"), ("C_neckMid_ctrl", "neck2"), ("C_head_ctrl", "head")): loop(j, grp, C_FK, frac=0)
    for sd, cfk, cik in (("L_", L_FK, L_IK), ("R_", R_FK, R_IK)):
        for j in [x for x in fk if x[:2] == sd]: loop(j, j, cfk)
        rad = {j: loop(sd + j, sd + j + "_fk", cfk) for j in LEGFK}
        add(sd + "frontlegRoot_ik", "box_wires", 0.0625 * H, cik)
        for leg in ("frontleg", "hindleg"): add(sd + leg + "Polevec_ik", "ball_wires", 0.04 * H, cik)
        for ft, _, ball, _ in FEET:
            q = {k: R.p(sd + ft + k) for k in ("TiltA_ctrl", "TiltB_ctrl", "ToeTip_ctrl", "Heel_ctrl")}
            add(sd + ft + "Ankle_ik", "box_wires", (abs(q["TiltA_ctrl"][0] - q["TiltB_ctrl"][0]) * 1.3, 0.015 * H, abs(q["ToeTip_ctrl"][2] - q["Heel_ctrl"][2]) * 1.2), cik, t=(0, 0.0075 * H, 0))
            for k in q: add(sd + ft + k, "ball_wires", 0.02 * H, cik)
            add(sd + ft + "Ball_ctrl", "ball_wires", 0.03 * H, cik); add(sd + ft + "BallRot_ctrl", "circle_wires", 2.3 * rad[ball], cik, r=ring)
    lock = {}
    for j, l in table["control_limits"].items():
        for jj in ((j, "R_" + j[2:]) if j.startswith("L_") else (j,)): lock[jj + "_fk" if jj[2:] in LEGFK else jj] = l
    lock.update(table["control_limits_trunk"])
    cc = g.createNode("apex::configurecontrols", "rig_controls"); cc.setInput(0, s); cc.parm("controls").set(0); cc.parm("controls").set(len(CONFIG))
    for i, (grp, shape, t, r, sz, col) in enumerate(CONFIG, 1):
        for k, v_ in (("control_group", grp), ("use_shapeoverride", 1), ("shapename", shape), ("use_shapeoffset", 1), ("mode", "override"), ("use_color", 1)): cc.parm("%s%d" % (k, i)).set(v_)
        for k, v_ in (("t", t), ("r", r), ("s", sz), ("color", col)): cc.parmTuple("%s%d" % (k, i)).set(v_)
        if grp in lock:
            q = "%d_1" % i; cc.parm("use_parmlimits%d" % i).set(1); cc.parm("parmlimits%d" % i).set(1); cc.parm("parmname_" + q).set("r")
            for k, e in (("min", 0), ("max", 1)): cc.parm("use_%slockv3_%s" % (k, q)).set(1); cc.parmTuple("%slockv3_%s" % (k, q)).set(tuple(lock[grp][x][e] for x in "XYZ"))
    s = cc; s.cook(force=True)

    # ---------------------------------------------------------------- world axes, claw-tip and sole-edge pivots
    TH = math.tan(math.radians(40)); piv = {}
    for ft in foot:
        reg = foot[ft]["reg"]; tip = reg[np.argmax(reg[:, 2])]; row = {"ToeTip_ctrl": tip}
        for k, sg in (("TiltA_ctrl", 1), ("TiltB_ctrl", -1)):
            m = R.m("L_" + ft + k); p0 = m[3, :3]; ax = m[2, :3] * [1, 0, 1]; ax /= np.linalg.norm(ax); lat = np.cross([0, 1, 0], ax); lat *= 1 if lat[0] * sg > 0 else -1
            low = reg[reg[:, 1] < 0.05 * H]; row[k] = (p0 + float(((low - p0) @ lat - low[:, 1] / TH).max()) * lat) * [1, 0, 1]     # nothing below the floor up to 40 deg
        piv["L_" + ft] = row; piv["R_" + ft] = {"ToeTip_ctrl": row["ToeTip_ctrl"] * [-1, 1, 1], "TiltA_ctrl": row["TiltB_ctrl"] * [-1, 1, 1], "TiltB_ctrl": row["TiltA_ctrl"] * [-1, 1, 1]}
    data = {"H": H, "rings": {}, "pivots": {f_: {k: {"new": [float(x) * 1000 for x in q]} for k, q in r_.items()} for f_, r_ in piv.items()}}
    s = pysop("rig_world_axes", "reframe_world_sop.py", [s], {"data": json.dumps(data)}); s.cook(force=True)
    last = pysop("rig_channels", "channels_sop.py", [s], {"locks": "{}"}); last.cook(force=True); say("controls")

    # carpus and hock: a paw that points outward puts the joint's bend axis off the plane of the leg (carpus 22 deg, hock 12 on a
    # fox), and plain flexion would be read as twist and deviation; the table measures these two in the plane of the leg
    X0 = Rig(last)
    for a_, b_, c_ in (("L_shoulder", "L_elbow", "L_carpus"), ("L_hip", "L_knee", "L_hock")):
        p_, m_ = X0.p, X0.m(c_)[:3, :3]; x = m_[0] / np.linalg.norm(m_[0]); n = np.cross(p_(b_) - p_(a_), p_(c_) - p_(b_)); n = n if n[0] > 0 else -n
        n -= x * (n @ x); n /= np.linalg.norm(n); fl = np.cross(n, x); dv = np.cross(fl, x); dv = dv if m_[2] @ dv < 0 else -dv
        loc = lambda q: [round(float(e), 5) for e in m_ @ q]
        table["joints"][c_]["axes"] = {"twist_on_bone": [b_, c_], "flexion_toward": loc(fl), "deviation_toward": loc(dv)}

    # ---------------------------------------------------------------- locks of the reverse foot: how far each pivot goes inside the table
    for f in ("range_of_motion", "paw_test"):            # rewritten below: what was approved or edited by hand stays in the _previous file
        if os.path.exists(os.path.join(docs, f + ".json")): shutil.copy2(os.path.join(docs, f + ".json"), os.path.join(docs, f + "_previous.json")); print(f + ".json rewritten, the old one is " + f + "_previous.json")
    tmp = os.path.join(docs, "range_of_motion.json"); json.dump(table, open(tmp, "w", encoding="utf-8"), indent=1); tab = CP.load_table(tmp)
    R = Rig(last); W0 = R.world(); locks = {}

    def reach(ft, ctl, axis, sign, joint, top, only=None):
        sub = dict(tab, joints={k: v for k, v in tab["joints"].items() if k[2:] == joint}); ok = lambda v_: all(
            l["ok"] for l in CP.check(R.set({sd + ft + ctl + "_r": tuple(sign * v_ if i == axis else 0 for i in range(3)) for sd in ("L_", "R_")}).world(), W0, sub) if not only or only in l["item"])
        good = 0
        for v_ in range(3, top + 1, 3):
            if not ok(v_): break
            good = v_
        for v_ in range(good + 1, min(good + 3, top + 1)):
            if not ok(v_): break
            good = v_
        return good
    for ft, ankle, ball, _ in FEET:
        bend = table["joints"]["L_" + ball]["motions"]["flexion"]["name"]
        q = {k: reach(ft, *x) for k, x in {"ball": ("Ball_ctrl", 0, 1, ball, 60), "up": ("BallRot_ctrl", 0, -1, ball, 60), "curl": ("BallRot_ctrl", 0, 1, ball, 100, bend),
             "ry": ("BallRot_ctrl", 1, 1, ball, 10), "ry2": ("BallRot_ctrl", 1, -1, ball, 10), "rz": ("BallRot_ctrl", 2, 1, ball, 10), "rz2": ("BallRot_ctrl", 2, -1, ball, 10),
             "hy": ("Heel_ctrl", 1, 1, ankle, 30), "hy2": ("Heel_ctrl", 1, -1, ankle, 30), "ty": ("ToeTip_ctrl", 1, 1, ankle, 30), "ty2": ("ToeTip_ctrl", 1, -1, ankle, 30),
             "a": ("TiltA_ctrl", 2, -1, ankle, 40), "b": ("TiltB_ctrl", 2, 1, ankle, 40)}.items()}
        y, z, h, t = min(q["ry"], q["ry2"]), min(q["rz"], q["rz2"]), min(q["hy"], q["hy2"]), min(q["ty"], q["ty2"])
        for sd in ("L_", "R_"):                   # the zero side of each pivot is the floor
            locks.update({sd + ft + "Ball_ctrl": [[0, 0, 0], [q["ball"], 0, 0]], sd + ft + "BallRot_ctrl": [[-q["up"], -y, -z], [q["curl"], y, z]],
                          sd + ft + "Heel_ctrl": [[-45, -h, 0], [0, h, 0]], sd + ft + "ToeTip_ctrl": [[0, -t, 0], [60, t, 0]],
                          sd + ft + "TiltA_ctrl": [[0, 0, -q["a"]], [0, 0, 0]], sd + ft + "TiltB_ctrl": [[0, 0, 0], [0, 0, q["b"]]]})
        report["locks_" + ft] = q
    last.parm("locks").set(json.dumps(locks)); last.cook(force=True)
    table["reverse_foot_limits"] = {k: {x: [v_[0][i], v_[1][i]] for i, x in enumerate("XYZ")} for k, v_ in locks.items()}
    json.dump(table, open(tmp, "w", encoding="utf-8"), indent=1); say("locks of the reverse foot")

    # ---------------------------------------------------------------- scene and the config of the tests
    rig = null("OUT_rig", last); sc = g.createNode("apex::sceneaddcharacter", "scene"); sc.setInput(1, rig)
    an = g.createNode("apex::sceneanimate", "animate"); an.setInput(0, sc); an.setDisplayFlag(True)
    bad = {n.name(): n.errors() for n in g.children() if n.errors()}; report["node_errors"] = bad
    hou.hipFile.save(out.replace("\\", "/"))
    curl = C.get("swing_curl", {}); paws = {}
    for sd in "LR":
        for kind, ft, js in (("front", "frontfoot", ["elbow", "carpus", "frontball", "fronttoe"]), ("hind", "hindfoot", ["knee", "hock", "hindball", "hindtoe"])):
            q = "%s_%s" % (sd, ft); ctl = {"paw_t": "Ankle_ik_t", "paw_r": "Ankle_ik_r", "heel": "Heel_ctrl_r", "ball": "Ball_ctrl_r", "tip": "ToeTip_ctrl_r", "toes": "BallRot_ctrl_r"}
            ctl = {k: q + v_ for k, v_ in ctl.items()}
            hoof = "%s_%scoffin" % (sd, kind)      # turns the hoof against the pastern, in IK and in FK: Z, + = tip down
            if "L" + hoof[1:] in J: ctl["hoof"] = hoof + "_r"
            if kind == "front": ctl["root"] = sd + "_frontlegRoot_ik_t"
            rest = abs(table["rest_toes"][kind]) if "rest_toes" in table else abs(table["joints"]["L_" + js[2]]["motions"]["flexion"]["rest"])
            paws["%s_%s" % (sd, kind)] = {"side": sd, "kind": kind, "swing_curl": curl.get(kind, round(min(rest + 25, report["locks_" + ft]["curl"]), 1)),
                "curl_source": "config" if kind in curl else "rest dorsiflexion + 25 deg plantar (ESTIMATED)", "joints": ["%s_%s" % (sd, x) for x in js],
                "chain": ["%s_%s" % (sd, x) for x in (["shoulder"] if kind == "front" else ["hip"]) + js[:3] + ([kind + "coffin"] if "hoof" in ctl else [])], "ik_hook": q + "Hook_ctrl", "controls": ctl}
    json.dump({"hip": "../" + os.path.basename(out), "rig_node": "/obj/%s/OUT_rig" % name, "scene_node": "/obj/%s/scene" % name, "H": H, "range_table": "range_of_motion.json",
               "plantigrade": C.get("plantigrade", []), "hoofed": C.get("hoofed", []), "body": {"C_cog_ctrl_t": [0, round(-0.025 * H, 4), 0]}, "paws": paws}, open(os.path.join(docs, "paw_test.json"), "w"), indent=1)
    say("saved " + os.path.basename(out)); json.dump(report, open(os.path.join(docs, "build_report.json"), "w"), indent=1)
    print("pivot error %.4f mm; node errors: %s" % (report["foot_pivot_error_mm"], bad or "none")); hou.exit(1 if bad else 0, suppress_save_prompt=True)


main()
