# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Tests). What it does: wrist rotation in FK and on the IK hand, split into twist, flexion and
#   deviation, compared with what was asked.
# Where it goes: execute with NODE (path of the rig SOP).
# New character: arm names; EXAMPLES_DIR must point to this folder (the script runs apex_bench.py from it);
#   RIG_NET (default for NODE).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Test of the wrist rotation in FK and on the IK hand (rig_controls), evaluating the graph through the test bench.
# Measures the wrist rotation relative to the forearm, split into twist (around the forearm, swing-twist),
# flexion (around the wrist Z, towards the palm) and deviation (around Y), and compares it with what was asked.
# Also: twist of the forearm joints (FK x IK), sweeps of the hand target, and orientation held.
import hou, numpy as np, json
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
exec(open(hou.text.expandString(EXAMPLES_DIR + "/apex_bench.py")).read())
NODE = globals().get("NODE", RIG_NET + "/rig_controls")
B = Bench(NODE)
G = B.G
IDS = {G.nodeName(n): n for n in G.allNodes()}
IK = {"L_arm_ikfk_x": 0.0, "R_arm_ikfk_x": 0.0}
FK = {"L_arm_ikfk_x": 1.0, "R_arm_ikfk_x": 1.0}
ORD = {0: "xyz", 1: "xzy", 2: "yxz", 3: "yzx", 4: "zxy", 5: "zyx"}


def R3(m):
    a = np.array(m.asTuple()).reshape(4, 4)[:3, :3]
    return a / np.linalg.norm(a, axis=1, keepdims=True)


def relative_rotation(X, X0, side):
    # wrist rotation in the forearm frame: (wrist relative to the elbow) now x inverse of the rest
    rel = R3(X[side + "_wrist"]) @ R3(X[side + "_elbow"]).T
    rel0 = R3(X0[side + "_wrist"]) @ R3(X0[side + "_elbow"]).T
    # localxform = control_rotation x restlocal (rows) -> rotation = rel x inverse(rel0)
    return rel @ rel0.T


def decompose(Rl):
    # Rl: local rotation of the wrist (Houdini row convention). Twist = swing-twist around the local X;
    # the remaining swing becomes flexion (Z) and deviation (Y) through the angles of the carried X axis.
    x = Rl[0]                                   # where the wrist X axis went
    flex = np.degrees(np.arctan2(x[1], x[0]))   # X towards local +Y = rotation in +Z
    deviation = np.degrees(np.arctan2(-x[2], np.hypot(x[0], x[1])))
    # twist: rotation around X after removing the swing (smallest rotation that takes X0 to x)
    x0 = np.array([1.0, 0, 0]); ax = np.cross(x0, x); s = np.linalg.norm(ax); c = x0 @ x
    if s < 1e-9:
        Sw = np.eye(3)
    else:
        k = ax / s; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Sw = (np.eye(3) + s * K + (1 - c) * K @ K).T   # row matrix (row vectors)
    T = Rl @ Sw.T
    tw = np.degrees(np.arctan2(T[1, 2], T[1, 1]))
    return tw, deviation, flex


def evaluate(p):
    return B.evaluate(p)


def rord(n):
    pr = G.getNodeParms(IDS[n])
    return int(pr["rord"]) if "rord" in pr.keys() else 0


if __name__ == "__main__":
    X0f = evaluate(dict(FK)); X0i = evaluate(dict(IK))
    requests = [(70, 0, 0), (-60, 0, 0), (0, 0, 60), (0, 0, -60), (0, 30, 0), (70, 0, 60), (-60, 20, -50), (90, -20, 45)]
    print("rord of the wrist FK: %d (%s) | rord of the IK hand: %d (%s)" % (rord("L_wrist_fk"), ORD[rord("L_wrist_fk")], rord("L_hand_ik"), ORD[rord("L_hand_ik")]))
    print("%-16s | %-26s | %-26s" % ("asked (X,Y,Z)", "FK: twist deviation flexion", "IK: twist deviation flexion"))
    for v in requests:
        pf = dict(FK); pf["L_wrist_r"] = v
        Xf = evaluate(pf)
        pi = dict(IK); pi["L_hand_ik_r"] = v
        Xi = evaluate(pi)
        f = decompose(relative_rotation(Xf, X0f, "L")); i = decompose(relative_rotation(Xi, X0i, "L"))
        print("%-16s | %7.1f %7.1f %7.1f    | %7.1f %7.1f %7.1f" % (str(v), *f, *i))
    # forearm twist: rotation of each twist joint around the forearm, FK x IK, wrist supinated 70
    print("\nforearm twist with X = 70 (degrees around the forearm):")
    for mode, p in (("FK", dict(FK, L_wrist_r=(70, 0, 0))), ("IK", dict(IK, L_hand_ik_r=(70, 0, 0)))):
        X = evaluate(p); X0 = X0f if mode == "FK" else X0i
        vals = []
        for k in range(4):
            j = "L_forearmTwist%d" % k
            rel = (R3(X[j]) @ R3(X["L_elbow"]).T); rel0 = (R3(X0[j]) @ R3(X0["L_elbow"]).T)
            vals.append(decompose(rel @ rel0.T)[0])
        print("  %s: %s" % (mode, " ".join("%.1f" % a for a in vals)))
    # sweeps of the IK hand rotation (target still): look for a jump in the wrist and the twist joints
    for axis, name in ((0, "X (twist)"), (2, "Z (flexion)"), (1, "Y (deviation)")):
        prev = None; steps = []
        for a in range(-120 if axis == 0 else -90, 121 if axis == 0 else 91, 2):
            r = [0, 0, 0]; r[axis] = a
            X = evaluate(dict(IK, L_hand_ik_r=tuple(r)))
            cur = [R3(X[j]) for j in ("L_wrist", "L_forearmTwist1", "L_forearmTwist3", "L_elbow")]
            if prev is not None:
                steps.append(max(np.degrees(np.arccos(np.clip((np.trace(a_.T @ b_) - 1) / 2, -1, 1))) for a_, b_ in zip(prev, cur)))
            prev = cur
        steps = np.array(steps)
        print("IK hand sweep in %-11s median step %.2f, largest %.2f degrees (%.1fx)" % (name, np.median(steps), steps.max(), steps.max() / np.median(steps)))
    # orientation held: the target moves, the hand (wrist in the world) does not rotate
    worst = 0
    for dt in ((0, 0.03, 0.02), (0.02, 0.04, 0.03), (-0.02, 0.05, 0.0)):
        M = B.evaluate(dict(IK))["L_wrist"]
        p = dict(IK, L_hand_ik_t=dt); X = evaluate(p)
        worst = max(worst, np.degrees(np.arccos(np.clip((np.trace(R3(M).T @ R3(X["L_wrist"])) - 1) / 2, -1, 1))))
    print("IK hand: target moving 3-5 cm, wrist rotation in the world: %.4f degrees" % worst)
