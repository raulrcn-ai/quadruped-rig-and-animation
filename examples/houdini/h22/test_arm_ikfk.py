# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Tests). What it does: arm IK: reach, side of the pole, sweep with no jump, FK/IK switch done the
#   way the callback does it.
# Where it goes: execute with NODE (path of the rig SOP).
# New character: arm names and POLE_PARENT; EXAMPLES_DIR must point to this folder (the script runs apex_bench.py from it);
#   RIG_NET (default for NODE) and DATA_DIR (test poses in poses_rig.json). Pose names used: zero, gesture, all_fours
#   (on all fours), run_stretched / run_gathered (run, extended / gathered).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Tests of the arm IK/FK (rig_arm_ikfk), evaluating the graph through the test bench.
# 1) reach: the wrist gets to the target; 2) the elbow bends towards the pole; 3) sweep with no jump;
# 4) FK -> IK and IK -> FK switch done the way the native callback does it (control goes to the xform of the matching
#    target), comparing all the deform joints before and after. Use: exec with NODE (path of the SOP).
import hou, numpy as np, json
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
DATA_DIR = "$HIP/../rig_data/"  # change: folder of the rig data (JSON)
POSES_JSON = DATA_DIR + "poses_rig.json"  # list of {"name": pose name, "parms": {parm: value}}
exec(open(hou.text.expandString(EXAMPLES_DIR + "/apex_bench.py")).read())
NODE = globals().get("NODE", RIG_NET + "/rig_arm_ikfk")
B = Bench(NODE)
G = B.G
IDS = {G.nodeName(n): n for n in G.allNodes()}
P = lambda m: np.array(m.extractTranslates())
IK = {"L_arm_ikfk_x": 0.0, "R_arm_ikfk_x": 0.0}
FK = {"L_arm_ikfk_x": 1.0, "R_arm_ikfk_x": 1.0}
LOWERED = {"L_shoulder_r": (0, -25, 0), "R_shoulder_r": (0, -25, 0)}
POLE_PARENT = "chest"


def rest(n):
    return G.getNodeParms(IDS[n])["restlocal"]


def rord(n):
    return int(G.getNodeParms(IDS[n]).get("rord", 0)) if "rord" in G.getNodeParms(IDS[n]).keys() else 0


ORD = {0: "xyz", 1: "xzy", 2: "yxz", 3: "yzx", 4: "zxy", 5: "zyx"}


def evaluate_all(parms):
    d = __import__("apex").Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    G.setParms(d); G.executeProgram()


def xf(n):
    return G.getNodeOutputData(n, "xform")


def tr_of(ctrl, world, parent):
    # t and r of the control for the requested world xform: local = world * inv(parent); M = local * inv(restlocal)
    loc = world * xf(parent).inverted() if parent else world
    M = loc * rest(ctrl).inverted()
    return tuple(M.extractTranslates()), tuple(M.extractRotates("srt", ORD[rord(ctrl)]))


def compare(XA, XB, joints):
    d = max(np.linalg.norm(P(XA[j]) - P(XB[j])) * 1000 for j in joints)
    g = max(ang_rel(XA[j], XB[j]) for j in joints)
    return d, g


def fk_to_ik(side, parms):
    # FK pose -> values of the target and the pole (like the callback: control on the xform of the matching target)
    p = dict(parms); p.update(FK)
    evaluate_all(p)
    hand, pole = side + "_hand_ik", side + "_elbow_pole"
    m_hand = xf(hand + "_swmatch"); m_pole = xf(pole + "_swmatch")
    t, r = tr_of(hand, m_hand, "root")
    q = dict(p); q[hand + "_t"] = t; q[hand + "_r"] = r
    evaluate_all(q)                                   # the pole is a child of the target: recompute with the target in place
    tp, _ = tr_of(pole, m_pole, POLE_PARENT)
    q[pole + "_t"] = tp
    return q


def ik_to_fk(side, parms):
    p = dict(parms); p.update(IK)
    evaluate_all(p)
    targets = {j: xf(side + j + "_swproxy") for j in ("_shoulder", "_elbow", "_wrist")}
    q = dict(p)
    parent = side + "_scapula"
    for j in ("_shoulder", "_elbow", "_wrist"):
        ctrl = side + j + "_fk"
        evaluate_all(q)
        _, r = tr_of(ctrl, targets[j], parent)
        q[side + j + "_r"] = r                     # the FK parameter kept the joint's name
        parent = ctrl
    return q


if __name__ == "__main__":
    joints_l = [j for j in B.joints if j.startswith("L_") and any(k in j for k in ("shoulder", "elbow", "wrist", "Twist", "index", "middle", "ring", "pinky", "thumb"))]
    joints_r = [j.replace("L_", "R_", 1) for j in joints_l]
    # 1) reach and 2) side of the bend
    evaluate_all(IK); w0 = P(xf("L_wrist")); e0 = P(xf("L_elbow")); pole0 = P(xf("L_elbow_pole")); s0 = P(xf("L_shoulder"))
    worst_ones = []
    for dt in ((0, 0.03, 0), (0, -0.04, 0.03), (0.02, 0.0, -0.03), (0, 0.06, 0.04), (-0.03, -0.02, 0.02)):
        M = xf("L_hand_ik"); target = P(M) + np.array(dt)
        t, r = tr_of("L_hand_ik", hou.Matrix4(M.extractRotationMatrix3()) * hou.hmath.buildTranslate(*target), "root")
        p = dict(IK); p["L_hand_ik_t"] = t; evaluate_all(p)
        w = P(xf("L_wrist")); e = P(xf("L_elbow"))
        worst_ones.append(np.linalg.norm(w - target) * 1000)
        arm = (w - s0) / np.linalg.norm(w - s0); off = (e - s0) - ((e - s0) @ arm) * arm
        pole_dir = (P(xf("L_elbow_pole")) - s0); pole_dir -= (pole_dir @ arm) * arm
        print("target %s: wrist %.3f mm from the target | elbow towards the pole: %s (%.0f mm from the axis)" % (dt, worst_ones[-1], bool(off @ pole_dir > 0) if np.linalg.norm(off) > 1e-4 else "straight", np.linalg.norm(off) * 1000))
    # 3) sweeps: target on arcs (front, side, backward), looks for a jump
    for rot, f in (("front (up-down)", lambda a: [0.3, np.sin(a), np.cos(a)]), ("side (up-down)", lambda a: [np.cos(a), np.sin(a), 0.2]),
                   ("horizontal (back-front)", lambda a: [0.6, -0.5, 0]) if False else ("horizontal (back-front)", lambda a: [np.cos(a), -0.4, np.sin(a)])):
        prev = None; steps = []
        for k in range(0, 61):
            a = np.radians(-60 + 2 * k)
            v = np.array(f(a)); target = s0 + 0.10 * v / np.linalg.norm(v)
            M = xf("L_hand_ik")
            t, r = tr_of("L_hand_ik", hou.Matrix4(M.extractRotationMatrix3()) * hou.hmath.buildTranslate(*target), "root")
            p = dict(IK); p["L_hand_ik_t"] = t; evaluate_all(p)
            cur = [xf(j) for j in ("L_shoulder", "L_elbow", "L_upperarmTwist2", "L_shoulderHalf")]
            if prev is not None: steps.append(max(ang_rel(a_, b_) for a_, b_ in zip(prev, cur)))
            prev = cur
        steps = np.array(steps)
        print("sweep %-24s median step %.2f degrees, largest %.2f (%.1fx)" % (rot, np.median(steps), steps.max(), steps.max() / np.median(steps)))
    # 4) switch both ways
    poses = {p["name"]: {k: tuple(v) for k, v in p["parms"].items()} for p in json.load(open(hou.text.expandString(POSES_JSON)))}
    for name in ("zero", "gesture", "all_fours", "run_stretched", "run_gathered"):
        base = dict(poses[name])
        pf = dict(base); pf.update(FK); XF = B.evaluate(pf)
        q = fk_to_ik("L", base); q = fk_to_ik("R", q)
        q.update(IK); XI = B.evaluate(q)
        d1, g1 = compare(XF, XI, joints_l + joints_r)
        # back: IK -> FK starting from the matched IK pose
        z = ik_to_fk("L", q); z = ik_to_fk("R", z); z.update(FK); XV = B.evaluate(z)
        d2, g2 = compare(XI, XV, joints_l + joints_r)
        print("%-18s FK->IK: %.4f mm %.4f degrees | IK->FK: %.4f mm %.4f degrees" % (name, d1, g1, d2, g2))
