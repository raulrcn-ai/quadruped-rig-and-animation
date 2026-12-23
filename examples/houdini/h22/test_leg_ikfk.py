# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Tests). What it does: leg IK and reverse foot: pivots, pole, switch.
# Where it goes: execute with NODE (path of the rig SOP).
# New character: leg names, PIVOTS, POLE_PARENT; EXAMPLES_DIR must point to this folder (the script runs apex_bench.py from
#   it); RIG_NET (default for NODE) and DATA_DIR (test poses in poses_rig.json). Pose names used: zero, gesture, all_fours
#   (on all fours), run_stretched / run_gathered (run, extended / gathered).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Tests of the IK/FK and the reverse foot of the legs (rig_leg_ikfk / rig_controls), through the test bench.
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
IK = {"L_leg_ikfk_x": 0.0, "R_leg_ikfk_x": 0.0}
FK = {"L_leg_ikfk_x": 1.0, "R_leg_ikfk_x": 1.0}
ORD = {0: "xyz", 1: "xzy", 2: "yxz", 3: "yzx", 4: "zxy", 5: "zyx"}
PIVOTS = ["_heel_piv", "_toetip_piv", "_tiltout_piv", "_tiltin_piv", "_ball_piv"]
POLE_PARENT = "pelvis"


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


def tr_of(ctrl, world, parent):
    loc = world * xf(parent).inverted() if parent else world
    M = loc * rest(ctrl).inverted()
    return tuple(M.extractTranslates()), tuple(M.extractRotates("srt", ORD[rord(ctrl)]))


def parent_of(ctrl):
    for p in G.getInputPorts(IDS[ctrl]):
        if G.portName(p) == "parent":
            for c in G.connectedPorts(p):
                return G.nodeName(G.portNode(c))
    return None


def fk_to_ik(side, parms):
    p = dict(parms); p.update(FK)
    for pv in PIVOTS:
        p[side + pv + "_r"] = (0, 0, 0)               # the callback zeroes the pivots (reset_b)
    evaluate_all(p)
    pe, pole, fingers = side + "_foot_ik", side + "_knee_pole", side + "_toes_ik"
    q = dict(p)
    t, r = tr_of(pe, xf(pe + "_swmatch"), "root"); q[pe + "_t"] = t; q[pe + "_r"] = r
    evaluate_all(q)
    t, _ = tr_of(pole, xf(pole + "_swmatch"), POLE_PARENT); q[pole + "_t"] = t
    evaluate_all(q)
    _, r = tr_of(fingers, xf(fingers + "_swmatch"), parent_of(fingers)); q[fingers + "_r"] = r
    return q


def ik_to_fk(side, parms):
    p = dict(parms); p.update(IK)
    evaluate_all(p)
    targets = {j: xf(side + j + "_swproxy") for j in ("_hip", "_knee", "_ankle", "_ball")}
    q = dict(p); parent = "pelvis"
    for j in ("_hip", "_knee", "_ankle", "_ball"):
        ctrl = side + j + "_fk"
        evaluate_all(q)
        _, r = tr_of(ctrl, targets[j], parent)
        q[side + j + "_r"] = r
        parent = ctrl
    return q


def compare(XA, XB, joints):
    return (max(np.linalg.norm(P(XA[j]) - P(XB[j])) * 1000 for j in joints), max(ang_rel(XA[j], XB[j]) for j in joints))


if __name__ == "__main__":
    joints = [j for j in B.joints if j[:2] in ("L_", "R_") and any(k in j for k in ("hip", "knee", "ankle", "ball", "toe"))]
    # 1) reach and side of the bend
    evaluate_all(IK); h0 = P(xf("L_hip")); a0 = P(xf("L_ankle"))
    for dt in ((0, 0.02, 0.02), (0, 0.04, -0.02), (0.02, 0.01, 0.03), (0, -0.01, 0.0), (-0.015, 0.03, 0.0)):
        p = dict(IK, L_foot_ik_t=dt); evaluate_all(p)
        target = P(xf("L_ankle_goal")); w = P(xf("L_ankle")); k = P(xf("L_knee"))
        u = (w - h0) / np.linalg.norm(w - h0); off = (k - h0) - ((k - h0) @ u) * u
        pd = P(xf("L_knee_pole")) - h0; pd -= (pd @ u) * u
        print("IK foot %s: ankle %.3f mm from the target | knee towards the pole: %s" % (dt, np.linalg.norm(w - target) * 1000, bool(off @ pd > 0)))
    # 2) foot sweeps (target on arcs around the rest position)
    for rot, f in (("front-back", lambda a: (0, 0.02 * (1 - np.cos(a)), 0.05 * np.sin(a))), ("up-down", lambda a: (0, 0.03 * (np.sin(a) + 1), 0.02 * np.cos(a))),
                   ("side", lambda a: (0.03 * np.sin(a), 0.02 * (1 - np.cos(a)), 0))):
        prev = None; steps = []
        for k in range(0, 61):
            a = np.radians(-90 + 3 * k)
            X = B.evaluate(dict(IK, L_foot_ik_t=tuple(f(a))))
            cur = [X[j] for j in ("L_hip", "L_knee", "L_ankle", "L_hipHalf")]
            if prev is not None: steps.append(max(ang_rel(a_, b_) for a_, b_ in zip(prev, cur)))
            prev = cur
        steps = np.array(steps)
        print("foot sweep %-12s median step %.2f, largest %.2f degrees (%.1fx)" % (rot, np.median(steps), steps.max(), steps.max() / np.median(steps)))
    # 3) pivots: the pivot point stays still and the foot rotates around it
    X0 = B.evaluate(dict(IK))
    for pv, r, rot in (("_heel_piv", (25, 0, 0), "heel X+25 (lifts the toe tip)"), ("_toetip_piv", (25, 0, 0), "toe tip X+25 (lifts the heel)"),
                       ("_tiltout_piv", (0, 0, 20), "outer edge Z+20 (rolls outward)"), ("_tiltin_piv", (0, 0, 20), "inner edge Z+20 (rolls inward)"),
                       ("_ball_piv", (25, 0, 0), "ball X+25 (heel rises, toes on the ground)"), ("_toes_ik", (0, 0, -30), "toes Z-30")):
        evaluate_all(dict(IK)); c = P(xf("L" + pv))
        X = B.evaluate(dict(IK, **{"L" + pv + "_r": r}))
        evaluate_all(dict(IK, **{"L" + pv + "_r": r})); c1 = P(xf("L" + pv))
        motion = {j: np.linalg.norm(P(X[j]) - P(X0[j])) * 1000 for j in ("L_ankle", "L_ball", "L_ball_end", "L_toe3_3")}
        dist = max(abs(np.linalg.norm(P(X[j]) - c) - np.linalg.norm(P(X0[j]) - c)) * 1000 for j in ("L_ball", "L_ball_end"))
        print("%-42s pivot moved %.4f mm | distance to the pivot changes %.3f mm | moves: ankle %.1f ball %.1f tip %.1f toe %.1f mm" % (rot, np.linalg.norm(c1 - c) * 1000, dist, motion["L_ankle"], motion["L_ball"], motion["L_ball_end"], motion["L_toe3_3"]))
    # 4) switch both ways
    poses = {p["name"]: {k: tuple(v) for k, v in p["parms"].items()} for p in json.load(open(hou.text.expandString(POSES_JSON)))}
    for name in ("zero", "gesture", "all_fours", "run_stretched", "run_gathered"):
        base = dict(poses[name])
        XF = B.evaluate(dict(base, **FK))
        q = fk_to_ik("L", base); q = fk_to_ik("R", q); q.update(IK); XI = B.evaluate(q)
        d1, g1 = compare(XF, XI, joints)
        q2 = dict(q, L_ball_piv_r=(20, 0, 0), L_heel_piv_r=(-10, 0, 0), R_tiltout_piv_r=(0, 0, -10), R_toes_ik_r=(0, 0, -20))
        XI2 = B.evaluate(q2)
        z = ik_to_fk("L", q2); z = ik_to_fk("R", z); z.update(FK); XV = B.evaluate(z)
        d2, g2 = compare(XI2, XV, joints)
        print("%-18s FK->IK: %.4f mm %.4f degrees | IK (pivots moved)->FK: %.4f mm %.4f degrees" % (name, d1, g1, d2, g2))
