# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Tests). What it does: spine: rest, fixed length, what each control moves, sweeps, FK/spline switch.
# Where it goes: execute with NODE (path of the rig SOP).
# New character: spine names; EXAMPLES_DIR must point to this folder (the script runs apex_bench.py from it);
#   RIG_NET (default for NODE) and DATA_DIR (test poses in poses_rig.json). Pose names used: zero, gesture, all_fours
#   (on all fours), run_stretched / run_gathered (run, extended / gathered); spine_curve (spine curved) and
#   spine_crooked (spine twisted) are defined in the code.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Tests of the spine with an FK / spline switch (rig_spine_ikfk), through the test bench.
# 1) rest: spline at zero = FK at zero
# 2) length: the spine segments do not change (fixed-length spline); the chest rotates with the control
# 3) each control moves what it should (hip carries the pelvis and the base of the lumbar; middle arches; chest carries the shoulders)
# 4) sweeps of the controls: look for a jump or a flip
# 5) FK -> spline and spline -> FK switch, like the callback (control goes to the xform of the matching target)
# Use: exec with NODE (SOP of the rig).
import hou, numpy as np, json
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
DATA_DIR = "$HIP/../rig_data/"  # change: folder of the rig data (JSON)
POSES_JSON = DATA_DIR + "poses_rig.json"  # list of {"name": pose name, "parms": {parm: value}}
exec(open(hou.text.expandString(EXAMPLES_DIR + "/apex_bench.py")).read())
NODE = globals().get("NODE", RIG_NET + "/rig_controls")
B = Bench(NODE)
G = B.G
IDS = {G.nodeName(n): n for n in G.allNodes()}
P = lambda m: np.array(m.extractTranslates())
SPL = {"spine_ikfk_x": 0.0}
FK = {"spine_ikfk_x": 1.0}
ORD = {0: "xyz", 1: "xzy", 2: "yxz", 3: "yzx", 4: "zxy", 5: "zyx"}
COL = ["pelvis", "spine1", "spine2", "spine3", "chest"]
BODY = COL + ["neck1", "neck2", "head", "L_scapula", "R_scapula", "L_shoulder", "R_shoulder", "tail1", "L_hip", "R_hip"]


def rest(n):
    return G.getNodeParms(IDS[n])["restlocal"]


def rord(n):
    pr = G.getNodeParms(IDS[n])
    return int(pr["rord"]) if "rord" in pr.keys() else 0


def evaluate_all(parms):
    d = __import__("apex").Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    G.setParms(d); G.executeProgram()


def xf(n):
    return G.getNodeOutputData(n, "xform")


def parent_of(ctrl):
    for p in G.getInputPorts(IDS[ctrl]):
        if G.portName(p) == "parent":
            for c in G.connectedPorts(p):
                return G.nodeName(G.portNode(c))
    return None


def tr_of(ctrl, world, parent):
    loc = world * xf(parent).inverted() if parent else world
    M = loc * rest(ctrl).inverted()
    return tuple(M.extractTranslates()), tuple(M.extractRotates("srt", ORD[rord(ctrl)]))


def fk_to_spline(parms):
    # like the native callback: read all the targets in the FK state BEFORE moving any control, then apply
    p = dict(parms); p.update(FK)
    evaluate_all(p)
    targets = {c: xf(c + "_swmatch") for c in ("spine_hip_ik", "spine_chest_ik", "spine_mid_ik")}
    q = dict(p)
    for ctrl, fields in (("spine_hip_ik", "tr"), ("spine_chest_ik", "tr"), ("spine_mid_ik", "t")):
        evaluate_all(q)
        t, r = tr_of(ctrl, targets[ctrl], parent_of(ctrl))
        if "t" in fields: q[ctrl + "_t"] = t
        if "r" in fields: q[ctrl + "_r"] = r
    return q


def spline_to_fk(parms):
    p = dict(parms); p.update(SPL)
    evaluate_all(p)
    targets = {j: xf(j + "_swproxy") for j in COL}
    q = dict(p)
    for j in COL:
        ctrl = j + "_fk"
        evaluate_all(q)
        t, r = tr_of(ctrl, targets[j], parent_of(ctrl))
        q[j + "_r"] = r
        if j in ("pelvis", "spine1"):
            q[j + "_t"] = t
    return q


def compare(XA, XB, joints):
    return (max(np.linalg.norm(P(XA[j]) - P(XB[j])) * 1000 for j in joints), max(ang_rel(XA[j], XB[j]) for j in joints))


def segs(X):
    return [np.linalg.norm(P(X[a]) - P(X[b])) * 1000 for a, b in (("spine1", "spine2"), ("spine2", "spine3"), ("spine3", "chest"))]


if __name__ != "lib":
    XF0 = B.evaluate(dict(FK)); XS0 = B.evaluate(dict(SPL))
    print("1) rest spline x FK (all joints): %.5f mm %.5f degrees" % compare(XF0, XS0, B.joints))
    s0 = segs(XS0)
    # 2) and 3) controls
    cases = (("chest up 3 cm", {"spine_chest_ik_t": (0, 0.03, 0)}), ("chest down 3 cm", {"spine_chest_ik_t": (0, -0.03, 0)}),
             ("chest forward 3 cm", {"spine_chest_ik_t": (0, 0, 0.03)}), ("chest rotates X +40", {"spine_chest_ik_r": (40, 0, 0)}),
             ("chest rotates Z +30 (side)", {"spine_chest_ik_r": (0, 0, 30)}), ("chest rotates Y +30 (twist)", {"spine_chest_ik_r": (0, 30, 0)}),
             ("hip rotates X +30", {"spine_hip_ik_r": (30, 0, 0)}), ("hip goes 2 cm back", {"spine_hip_ik_t": (0, 0, -0.02)}),
             ("middle back 2 cm (arches)", {"spine_mid_ik_t": (0, 0, -0.02)}), ("middle forward 2 cm", {"spine_mid_ik_t": (0, 0, 0.02)}))
    for name, p in cases:
        X = B.evaluate(dict(SPL, **p)); evaluate_all(dict(SPL, **p))
        dl = max(abs(a - b) for a, b in zip(segs(X), s0))
        rotation_pc = ang_rel(X["chest"], xf("chest_splrot"))
        rotation_pv = ang_rel(X["pelvis"], xf("pelvis_spl"))
        travel = {j: np.linalg.norm(P(X[j]) - P(XS0[j])) * 1000 for j in ("pelvis", "spine1", "spine2", "spine3", "chest", "L_shoulder")}
        dist_ctrl = np.linalg.norm(P(X["chest"]) - P(xf("spine_chest_ik"))) * 1000
        print("%-32s segments change %.4f mm | chest x control %.4f degrees, %.1f mm | pelvis x hip %.4f degrees | moves: %s" % (
            name, dl, rotation_pc, dist_ctrl, rotation_pv, " ".join("%s %.1f" % (k, v) for k, v in travel.items())))
    # 4) sweeps
    for name, key, axis, span in (("chest X", "spine_chest_ik_r", 0, 70), ("chest Z", "spine_chest_ik_r", 2, 50), ("chest Y", "spine_chest_ik_r", 1, 50),
                                     ("hip X", "spine_hip_ik_r", 0, 50), ("chest t.y", "spine_chest_ik_t", 1, 0.04), ("middle t.z", "spine_mid_ik_t", 2, 0.04)):
        prev = None; steps = []
        for k in range(0, 61):
            v = [0.0, 0.0, 0.0]; v[axis] = -span + 2 * span * k / 60
            X = B.evaluate(dict(SPL, **{key: tuple(v)}))
            cur = [X[j] for j in ("spine1", "spine2", "spine3", "chest", "neck1")]
            if prev is not None: steps.append(max(ang_rel(a_, b_) for a_, b_ in zip(prev, cur)))
            prev = cur
        steps = np.array(steps)
        print("sweep %-10s (+-%s) median step %.2f, largest %.2f degrees (%.1fx)" % (name, span, np.median(steps), steps.max(), steps.max() / max(np.median(steps), 1e-9)))
    # 5) switch both ways
    poses = {p["name"]: {k: tuple(v) for k, v in p["parms"].items()} for p in json.load(open(hou.text.expandString(POSES_JSON)))}
    extras = {"spine_curve": {"spine1_r": (0, 0, 15), "spine2_r": (0, 0, 15), "spine3_r": (0, 0, 10), "chest_r": (0, 0, 10)},
              "spine_crooked": {"pelvis_r": (5, 10, -10), "spine1_r": (5, 0, 20), "spine2_r": (8, 5, -10), "spine3_r": (0, -5, 25), "chest_r": (10, 0, 5)}}
    moving = {"spine_hip_ik_r": (10, -5, 0), "spine_hip_ik_t": (0, 0.01, -0.01), "spine_chest_ik_r": (-15, 10, 5), "spine_chest_ik_t": (0, -0.01, 0.015), "spine_mid_ik_t": (0, 0.0, -0.01)}
    for name in ("zero", "gesture", "all_fours", "run_stretched", "run_gathered", "spine_curve", "spine_crooked"):
        base = dict(poses.get(name, extras.get(name, {})))
        XF = B.evaluate(dict(base, **FK))
        q = fk_to_spline(base); q.update(SPL); XS = B.evaluate(q)
        d_pc = compare(XF, XS, ["pelvis", "chest"]); d_col = compare(XF, XS, COL); d_body = compare(XF, XS, BODY)
        q2 = dict(q); q2.update({k: tuple(np.array(q2.get(k, (0, 0, 0))) + np.array(v)) for k, v in moving.items()})
        XS2 = B.evaluate(q2)
        z = spline_to_fk(q2); z.update(FK); XV = B.evaluate(z)
        d2 = compare(XS2, XV, B.joints)
        print("%-18s FK->spline: pelvis/chest %.3f mm %.3f degrees | spine %.2f mm %.2f degrees | body %.2f mm | spline (moved)->FK, all: %.4f mm %.4f degrees" % (
            name, d_pc[0], d_pc[1], d_col[0], d_col[1], d_body[0], d2[0], d2[1]))
