# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 (Tests). What it does: each channel of the FK controls: where the child goes with +20 degrees,
#   L/R mirror and rest.
# Where it goes: execute.
# New character: RIG_NET (the script reads its rig_controls node) and the joint lists; EXAMPLES_DIR must point to
#   this folder (the script runs apex_bench.py from it).
# Check: this is the test for items 1 and 2 of the "Rig ready" checklist.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Tests each channel of the FK controls on the evaluated APEX rig (Base.rig of the rig_controls node):
# 1) +20 degrees in X, Y and Z: where the child goes (anatomical direction), in the zero pose and in a working pose;
# 2) mirror: the same value on L and R gives positions mirrored in X (all joints);
# 3) rest: everything at zero = bind, except the arms (shoulder zero in an A pose, 45 degrees below the T).
import hou, numpy as np
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
exec(open(hou.text.expandString(EXAMPLES_DIR + "/apex_bench.py")).read())
B = Bench(RIG_NET + "/rig_controls")
P = lambda m: np.array(m.extractTranslates())
M = np.array([-1.0, 1, 1])

def shift(base, ctl, axis, child, val=20.0):
    X0 = B.evaluate(base); p = dict(base); v = list(p.get(ctl + "_r", (0, 0, 0))); v[axis] += val; p[ctl + "_r"] = tuple(v)
    X1 = B.evaluate(p)
    d = P(X1[child]) - P(X0[child]); n = np.linalg.norm(d)
    return (d / n if n > 1e-9 else d), n * 1000, ang_rel(X0[child], X1[child])

def name_dir(v):
    axes = [("side+", np.array([1, 0, 0])), ("side-", np.array([-1, 0, 0])), ("up", np.array([0, 1, 0])),
             ("down", np.array([0, -1, 0])), ("front", np.array([0, 0, 1])), ("back", np.array([0, 0, -1]))]
    pairs = sorted(((float(v @ e), n) for n, e in axes), reverse=True)
    return "/".join(n for c, n in pairs[:2] if c > 0.35) or "-"

TESTS = [  # control, child that shows the motion, base pose (optional), label
    ("spine2", "spine3", {}, "spine"), ("neck1", "neck2", {}, "neck"), ("head", "head_end", {}, "head"),
    ("jaw", "jaw_end", {}, "jaw"), ("tail1", "tail2", {}, "tail root"), ("tail7", "tail8", {}, "tail middle"),
    ("L_ear1", "L_ear2", {}, "ear"), ("L_eye", "L_eye_end", {}, "eye"), ("L_scapula", "L_shoulder", {}, "scapula"),
    ("L_shoulder", "L_elbow", {}, "shoulder (zero, A pose)"), ("L_shoulder", "L_elbow", {"L_shoulder_r": (0, -25, 0)}, "shoulder (arm down)"), ("L_shoulder", "L_elbow", {"L_shoulder_r": (-25, 0, 90)}, "shoulder (on all fours)"),
    ("L_elbow", "L_wrist", {}, "elbow"), ("L_wrist", "L_middle1", {}, "wrist"), ("L_wrist", "L_middle1", {"L_wrist_r": (70, 0, 0)}, "wrist supinated 70"),
    ("L_middle1", "L_middle2", {}, "middle finger"), ("L_thumb1", "L_thumb_end", {}, "thumb"),
    ("L_hip", "L_knee", {}, "hip"), ("L_knee", "L_ankle", {}, "knee"), ("L_ankle", "L_ball", {}, "ankle"),
    ("L_ball", "L_ball_end", {}, "ball of the foot"), ("L_toe3_1", "L_toe3_2", {}, "toe"),
    ("cog", "spine1", {}, "cog"), ("pelvis", "L_hip", {}, "pelvis"),
]
print("%-22s %-28s %-28s %-28s" % ("control (+20 degrees)", "X", "Y", "Z"))
for ctl, child, base, rot in TESTS:
    cols = []
    for e in range(3):
        d, mm, gr = shift(base, ctl, e, child)
        cols.append(("%s %.0fmm" % (name_dir(d), mm)) if mm > 0.5 else ("rotates only %.0f" % gr))
    print("%-22s %-28s %-28s %-28s" % (rot, cols[0], cols[1], cols[2]))

print("\n== mirror: the same value on L and R ==")
worst = (0, "")
for ctl in ("scapula", "shoulder", "elbow", "wrist", "middle1", "thumb1", "hip", "knee", "ankle", "ball", "toe3_1", "ear1", "eye"):
    for val in ((20, 0, 0), (0, 20, 0), (0, 0, 20), (15, -25, 35)):
        X = B.evaluate({"L_%s_r" % ctl: val, "R_%s_r" % ctl: val})
        e = max(np.linalg.norm(P(X["L_" + j[2:]]) * M - P(X[j])) for j in B.joints if j.startswith("R_"))
        if e > worst[0]: worst = (e, "%s %s" % (ctl, val))
print("largest mirror difference: %.3f mm (%s)" % (worst[0] * 1000, worst[1]))
X = B.evaluate({})
outside = [j for j in B.joints if not any(s in j for s in ("_shoulder", "_elbow", "_wrist", "Twist", "_thumb", "_index", "_middle", "_ring", "_pinky"))]
print("rest outside the arms: %.2e" % max(np.abs(np.array(X[j].asTuple()) - np.array(B.rest_world[j].asTuple())).max() for j in outside))
