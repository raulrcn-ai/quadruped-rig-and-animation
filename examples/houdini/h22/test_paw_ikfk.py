# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Tests). What it does: planted paw: the pivot stays still, the hand is rigid around it,
#   positive = the useful motion, fingers on the ground, switch.
# Where it goes: execute with NODE (path of the rig SOP).
# New character: arm and finger names; EXAMPLES_DIR must point to this folder (the script runs apex_bench.py from it);
#   RIG_NET (default for NODE) and DATA_DIR (test poses in poses_rig.json). Pose names used: zero, gesture, all_fours
#   (on all fours), run_stretched / run_gathered (run, extended / gathered).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Tests of the planted front paw (palm pivots and finger roots in the arm IK), through the test bench.
# 1) rest: IK with everything at zero = FK at zero (fingers included)
# 2) pivots: the pivot point stays still, the hand rotates rigidly around it, and positive = the useful motion
#    (sign measured by the palm normal at rest: "rises" = leaves the ground)
# 3) knuckles: the palm rises and the 4 fingers stay on the ground; the FK rotation of the fingers still works in IK
# 4) FK->IK and IK->FK switch (like the callback: pivots zeroed when going to IK) with fingers rotated and pivots moved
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
IK = {"L_arm_ikfk_x": 0.0, "R_arm_ikfk_x": 0.0}
FK = {"L_arm_ikfk_x": 1.0, "R_arm_ikfk_x": 1.0}
ORD = {0: "xyz", 1: "xzy", 2: "yxz", 3: "yzx", 4: "zxy", 5: "zyx"}
PIVOTS = ["_palmheel_piv", "_palmtip_piv", "_palmout_piv", "_palmin_piv", "_palmknuckle_piv"]
FINGERS = ("index", "middle", "ring", "pinky")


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
    # (node, port) wired to parent: once spaces are added, the parent of the IK hand is the "result" output of a blend
    for p in G.getInputPorts(IDS[ctrl]):
        if G.portName(p) == "parent":
            for c in G.connectedPorts(p):
                return (G.nodeName(G.portNode(c)), G.portName(c))
    return None


def tr_of(ctrl, world, parent):
    wp = (xf(parent) if isinstance(parent, str) else G.getNodeOutputData(parent[0], parent[1])) if parent else None
    loc = world * wp.inverted() if parent else world
    M = loc * rest(ctrl).inverted()
    return tuple(M.extractTranslates()), tuple(M.extractRotates("srt", ORD[rord(ctrl)]))


def fk_to_ik(side, parms):
    p = dict(parms); p.update(FK)
    for pv in PIVOTS:
        p[side + pv + "_r"] = (0, 0, 0)                  # reset_b of the callback
    evaluate_all(p)
    q = dict(p)
    for ctrl, fields in ((side + "_hand_ik", "tr"), (side + "_elbow_pole", "t"), (side + "_fingers_ik", "r")):
        evaluate_all(q)
        t, r = tr_of(ctrl, xf(ctrl + "_swmatch"), parent_of(ctrl))
        if "t" in fields: q[ctrl + "_t"] = t
        if "r" in fields: q[ctrl + "_r"] = r
    return q


def ik_to_fk(side, parms):
    p = dict(parms); p.update(IK)
    evaluate_all(p)
    targets = {j: xf(side + j + "_swproxy") for j in ("_shoulder", "_elbow", "_wrist") + tuple("_" + f + "1" for f in FINGERS)}
    q = dict(p)
    parent = side + "_scapula"
    for j in ("_shoulder", "_elbow", "_wrist"):
        ctrl = side + j + "_fk"
        evaluate_all(q)
        _, r = tr_of(ctrl, targets[j], parent)
        q[side + j + "_r"] = r
        parent = ctrl
    for f in FINGERS:
        ctrl = side + "_" + f + "1_fk"
        evaluate_all(q)
        _, r = tr_of(ctrl, targets["_" + f + "1"], parent_of(ctrl))
        q[side + "_" + f + "1_r"] = r
    return q


def compare(XA, XB, joints):
    return (max(np.linalg.norm(P(XA[j]) - P(XB[j])) * 1000 for j in joints), max(ang_rel(XA[j], XB[j]) for j in joints))


if __name__ != "lib":
    joints = {l: [j for j in B.joints if j.startswith(l + "_") and any(k in j for k in ("shoulder", "elbow", "wrist", "Twist", "index", "middle", "ring", "pinky", "thumb"))] for l in ("L", "R")}
    finger_joints = {l: [j for j in B.joints if j.startswith(l + "_") and any(f in j for f in FINGERS)] for l in ("L", "R")}
    # 1) rest
    XF0 = B.evaluate(dict(FK)); XI0 = B.evaluate(dict(IK))
    print("rest IK x FK: %.5f mm %.5f degrees" % compare(XF0, XI0, joints["L"] + joints["R"]))
    # palm normal (towards the ground) at rest: Y of the L wrist; on R, mirrored in x
    nL = np.array(XI0["L_wrist"].extractRotationMatrix3().asTupleOfTuples())[1]
    normal = {"L": nL, "R": nL * np.array([-1.0, 1.0, 1.0])}
    # 2) pivots, starting from the planted paw (all_fours matched in IK): at rest the nearly straight arm does not
    #    reach the target when the wrist rises, and the rigidity test would measure the reach, not the pivot
    poses = {p["name"]: {k: tuple(v) for k, v in p["parms"].items()} for p in json.load(open(hou.text.expandString(POSES_JSON)))}
    base4 = fk_to_ik("R", fk_to_ik("L", dict(poses["all_fours"]))); base4.update(IK)
    X4 = B.evaluate(base4)
    def normal_at(X, side):
        Rr = np.array(XI0[side + "_wrist"].extractRotationMatrix3().asTupleOfTuples()); Rp = np.array(X[side + "_wrist"].extractRotationMatrix3().asTupleOfTuples())
        return (normal[side] @ Rr.T) @ Rp
    print("palm normal on the planted paw (world): L %s R %s" % (np.round(normal_at(X4, "L"), 2), np.round(normal_at(X4, "R"), 2)))
    cases = (("_palmheel_piv", (0, 0, 20), "palm pad Z+20: the fingertips rise", "L_middle_end"),
             ("_palmtip_piv", (0, 0, 20), "tip Z+20: the wrist rises", "L_wrist"),
             ("_palmknuckle_piv", (0, 0, 20), "knuckles Z+20: the wrist rises, fingers on the ground", "L_wrist"),
             ("_palmout_piv", (20, 0, 0), "little-finger edge X+20: the index side rises", "L_index1"),
             ("_palmin_piv", (20, 0, 0), "index edge X+20: the little-finger side rises", "L_pinky1"))
    for side in ("L", "R"):
        n4 = normal_at(X4, side)
        for pv, r, text, point in cases:
            ctrl = side + pv; pt = point.replace("L_", side + "_", 1)
            evaluate_all(base4); c0 = P(xf(ctrl))
            q = dict(base4, **{ctrl + "_r": r})
            X = B.evaluate(q)
            evaluate_all(q); c1 = P(xf(ctrl))
            rise = -(P(X[pt]) - P(X4[pt])) @ n4 * 1000
            pts = (side + "_wrist", side + "_thumb1", side + "_elbow") if "knuckle" in pv else (side + "_wrist", side + "_middle1", side + "_middle_end", side + "_thumb1")
            rig_ = max(abs(np.linalg.norm(P(X[j]) - c0) - np.linalg.norm(P(X4[j]) - c0)) * 1000 for j in pts[:2])
            extra = ""
            if "knuckle" in pv:
                extra = " | fingers: rotation %.4f degrees, root moves up to %.2f mm, tip up to %.2f mm" % (
                    max(ang_rel(X[j], X4[j]) for j in finger_joints[side]),
                    max(np.linalg.norm(P(X[side + "_" + f + "1"]) - P(X4[side + "_" + f + "1"])) * 1000 for f in FINGERS),
                    max(np.linalg.norm(P(X[j]) - P(X4[j])) * 1000 for j in finger_joints[side] if j.endswith("_end")))
            if "out" in pv or "in" in pv:
                extra = " | index rises %.1f, little finger rises %.1f mm" % tuple(-(P(X[side + j]) - P(X4[side + j])) @ n4 * 1000 for j in ("_index1", "_pinky1"))
            off_target = np.linalg.norm(P(X[side + "_wrist"]) - P(xf(side + "_wrist_goal"))) * 1000
            print("%s %-48s pivot moved %.4f mm | rigid %.4f mm | wrist away from the target %.3f mm | %s rises %.1f mm%s" % (side, text, np.linalg.norm(c1 - c0) * 1000, rig_, off_target, pt, rise, extra))
    # 3) fingers: FK on top of the IK, and the fingers control
    for side in ("L", "R"):
        pf = dict(FK, **{side + "_index1_r": (0, 0, 30)}); pi = dict(IK, **{side + "_index1_r": (0, 0, 30)})
        XF = B.evaluate(pf); XI = B.evaluate(pi)
        print("%s index Z+30 in FK and in IK (palm at rest): difference %.5f mm %.5f degrees" % ((side,) + compare(XF, XI, finger_joints[side])))
        X = B.evaluate(dict(IK, **{side + "_fingers_ik_r": (0, 0, 30)}))
        print("%s fingers control Z+30: wrist moved %.4f mm, middle fingertip moved %.1f mm" % (side, np.linalg.norm(P(X[side + "_wrist"]) - P(XI0[side + "_wrist"])) * 1000, np.linalg.norm(P(X[side + "_middle_end"]) - P(XI0[side + "_middle_end"])) * 1000))
    # 4) switch both ways
    rng = np.random.default_rng(3)
    for name in ("zero", "gesture", "all_fours", "run_stretched", "run_gathered"):
        base = dict(poses[name])
        for side in ("L", "R"):
            for f in FINGERS:
                base[side + "_" + f + "1_r"] = tuple(rng.uniform(-25, 25, 3))
        XF = B.evaluate(dict(base, **FK))
        q = fk_to_ik("L", base); q = fk_to_ik("R", q); q.update(IK); XI = B.evaluate(q)
        d1, g1 = compare(XF, XI, joints["L"] + joints["R"])
        q2 = dict(q, L_palmknuckle_piv_r=(0, 0, 25), L_palmout_piv_r=(10, 0, 0), R_palmtip_piv_r=(0, 0, 15), R_fingers_ik_r=(0, 0, -15), L_palmheel_piv_r=(0, 0, 8))
        XI2 = B.evaluate(q2)
        z = ik_to_fk("L", q2); z = ik_to_fk("R", z); z.update(FK); XV = B.evaluate(z)
        d2, g2 = compare(XI2, XV, joints["L"] + joints["R"])
        print("%-18s FK->IK: %.4f mm %.4f degrees | IK (pivots and fingers moved)->FK: %.4f mm %.4f degrees" % (name, d1, g1, d2, g2))
