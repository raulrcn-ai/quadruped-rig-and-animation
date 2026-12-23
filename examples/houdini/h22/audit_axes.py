# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 3 (Check). Does: audit of the axes: X aims at the child, R mirrored by behavior, pure rotation, +Z toward the anatomical side.
# Where it goes: execute with NODE = the Orient Joints node (skel_orient).
# Change for a new character: RIG_NET, AIM (joints with several children), the chains and PALM_L (palm normal measured on the character).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Audit of the skeleton axes (output of skel_orient).
# 1) X aims at the child (L and center +X, R -X); 2) R = behavior mirror of L (-M on the rows);
# 3) pure, right-handed rotation; 4) +Z moves the child to the expected anatomical side (flexion).
import hou, numpy as np, json

RIG_NET = "/obj/char_rig"  # change to your rig network
NODE = globals().get("NODE", RIG_NET + "/skel_orient")
g = hou.node(NODE).geometry()
names = g.pointStringAttribValues("name")
P = np.array(g.pointFloatAttribValues("P")).reshape(-1, 3)
T = np.array(g.pointFloatAttribValues("transform")).reshape(-1, 3, 3)
idx = {n: i for i, n in enumerate(names)}
parent = {}
for pr in g.prims():
    vs = [v.point().number() for v in pr.vertices()]
    parent[names[vs[1]]] = names[vs[0]]
children = {}
for f, p in parent.items(): children.setdefault(p, []).append(f)

AIM = {"cog": None, "root": None, "pelvis": None, "chest": "neck1", "head": "head_end",
        "L_shoulder": "L_elbow", "R_shoulder": "R_elbow", "L_elbow": "L_wrist", "R_elbow": "R_wrist",
        "L_wrist": "L_middle1", "R_wrist": "R_middle1", "L_ankle": "L_ball", "R_ankle": "R_ball",
        "L_ball": "L_ball_end", "R_ball": "R_ball_end"}
M = np.diag([-1.0, 1.0, 1.0])

def ang(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    return np.degrees(np.arccos(np.clip(a @ b, -1, 1)))

bad = []
print("== 1. aim (X toward the child), 3. right-handed rotation ==")
for n in names:
    R = T[idx[n]]
    det = np.linalg.det(R); ortho = np.abs(R @ R.T - np.eye(3)).max()
    if abs(det - 1) > 1e-3 or ortho > 1e-3:
        bad.append("%s: det %.4f ortho %.1e" % (n, det, ortho))
    target = AIM.get(n, "?")
    if target == "?":
        fs = children.get(n, [])
        target = fs[0] if len(fs) == 1 else None
    if target is None: continue
    d = P[idx[target]] - P[idx[n]]
    s = -1.0 if n.startswith("R_") else 1.0
    e = ang(s * R[0], d)
    if e > 0.5: bad.append("%s: X is %.2f degrees off %s" % (n, e, target))
print("\n".join(bad) if bad else "ok: all joints aim at the child (<0.5 degree) and are right-handed rotations")

print("\n== 2. behavior mirror (R = -M on the rows of L) ==")
worst = (0, "")
for n in names:
    if not n.startswith("L_") or ("ear" in n): continue
    r = "R_" + n[2:]
    if r not in idx: print("missing", r); continue
    RL, RR = T[idx[n]], T[idx[r]]
    expected = np.array([-M @ RL[k] for k in range(3)])
    e = max(ang(RR[k], expected[k]) for k in range(3))
    if e > worst[0]: worst = (e, n)
print("largest difference: %.3f degrees (%s)" % worst)
for n in ("ear1", "ear2", "ear_end"):
    RL, RR = T[idx["L_" + n]], T[idx["R_" + n]]
    e = max(ang(RR[k], -M @ RL[k]) for k in range(3))
    print("ear %s: %.2f degrees (ears measured per side)" % (n, e))

print("\n== 4. direction of +Z (turning +10 degrees on local Z moves the child to...) ==")
def turn_child(n, target, degrees=10.0):
    R = T[idx[n]]; z = R[2]
    d = P[idx[target]] - P[idx[n]]
    th = np.radians(degrees)
    K = np.array([[0, -z[2], z[1]], [z[2], 0, -z[0]], [-z[1], z[0], 0]])
    Rot = np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K  # Rodrigues, column vector
    return Rot @ d - d
PALM_L = np.array([-0.1155, -0.0487, 0.9921])
tests = [
    ("spine2", "spine3", (0, 0, 1), "spine flexes forward"),
    ("neck1", "neck2", (0, 0, 1), "neck flexes forward"),
    ("head", "head_end", (0, 0, 1), "head nods forward"),
    ("jaw", "jaw_end", (0, -1, 0), "mouth opens (chin goes down)"),
    # Tail on the same side as the spine: + raises it. (The rig this example came from had the tail the other way.)
    ("tail1", "tail2", (0, 1, 0), "tail (low part) goes up, same turn as the spine"),
    ("tail7", "tail8", (0, 0, 1), "tail (rising part) goes forward, same turn as the spine"),
    ("L_ear1", "L_ear2", (0, 0, 1), "L ear bends forward"),
    ("R_ear1", "R_ear2", (0, 0, 1), "R ear bends forward"),
    ("L_eye", "L_eye_end", (0, 1, 0), "L eye looks up"),
    ("R_eye", "R_eye_end", (0, 1, 0), "R eye looks up"),
    ("L_scapula", "L_shoulder", (0, 1, 0), "L scapula brings the shoulder toward the head (protraction)"),
    ("R_scapula", "R_shoulder", (0, 1, 0), "R scapula brings the shoulder toward the head (protraction)"),
    ("L_shoulder", "L_elbow", (0, 0, 1), "L shoulder brings the arm forward"),
    ("R_shoulder", "R_elbow", (0, 0, 1), "R shoulder brings the arm forward"),
    ("L_elbow", "L_wrist", (0, 0, 1), "L elbow flexes (hand forward)"),
    ("R_elbow", "R_wrist", (0, 0, 1), "R elbow flexes (hand forward)"),
    ("L_wrist", "L_middle1", tuple(PALM_L), "L wrist flexes toward the palm"),
    ("R_wrist", "R_middle1", tuple(M @ PALM_L), "R wrist flexes toward the palm"),
    ("L_middle1", "L_middle2", tuple(PALM_L), "L middle finger closes toward the palm"),
    ("R_middle1", "R_middle2", tuple(M @ PALM_L), "R middle finger closes toward the palm"),
    ("L_pinky2", "L_pinky3", tuple(PALM_L), "L pinky closes toward the palm"),
    ("L_thumb1", "L_thumb_end", tuple(PALM_L), "L thumb closes toward the palm"),
    ("L_knee", "L_ankle", (0, 0.66, -0.75), "L knee flexes (foot goes back and up)"),
    ("R_knee", "R_ankle", (0, 0.66, -0.75), "R knee flexes"),
    ("L_hip", "L_knee", (0, -1, 0), "L hip: thigh goes down (extension, direction of the convention)"),
    ("L_ankle", "L_ball", (0, -1, 0), "L ankle: plantar flexion (toe tip goes down)"),
    ("R_ankle", "R_ball", (0, -1, 0), "R ankle: plantar flexion"),
    ("L_toe3_1", "L_toe3_2", (0, -1, 0), "toe III of the L foot bends toward the sole"),
    ("L_toe1_1", "L_toe1_2", (0, -1, 0), "L hallux bends toward the sole"),
    ("R_toe3_1", "R_toe3_2", (0, -1, 0), "toe III of the R foot bends toward the sole"),
]
for n, target, direction, text in tests:
    motion = turn_child(n, target)
    c = motion @ np.array(direction) / (np.linalg.norm(motion) * np.linalg.norm(direction))
    print("%-4s %-11s %+.2f  %s" % ("ok" if c > 0.5 else "ERROR", n, c, text))

print("\n== 4b. chain in one direction: Z on the same side as the previous joint's ==")
# Humanoid: each arm and leg is its own chain. Quadruped: add the legs to the trunk, e.g. ["chest", "L_scapula", ...].
CHAINS = [["pelvis", "spine1", "spine2", "chest", "neck1", "neck2", "head"],
           ["pelvis"] + sorted((n for n in names if n[:4] == "tail" and n[4:].isdigit()), key=lambda n: int(n[4:]))]
CHAINS += [[s + j for j in c] for s in ("L_", "R_") for c in (("shoulder", "elbow"), ("hip", "knee", "ankle", "ball"))]
for c in CHAINS:
    c = [n for n in c if n in idx]
    for a, b in zip(c, c[1:]):
        d = float(T[idx[a]][2] @ T[idx[b]][2])
        if d <= 0: print("ERROR %s -> %s: Z opposite (%.2f)" % (a, b, d))
    print("checked:", " > ".join(c))

print("\n== 5. helper joints: same position and same axes as the joint they follow ==")
for side in ("L", "R"):
    for half, joint in (("shoulderHalf", "shoulder"), ("elbowHalf", "elbow"), ("hipHalf", "hip")):
        a, b = side + "_" + half, side + "_" + joint
        if a not in idx: print("missing", a); continue
        e = max(ang(T[idx[a]][k], T[idx[b]][k]) for k in range(3))
        dp = np.linalg.norm(P[idx[a]] - P[idx[b]]) * 1000
        print("%-4s %-15s axes %.3f degrees off, position %.2f mm from %s (parent: %s)" % ("ok" if e < 0.1 and dp < 0.01 else "ERROR", a, e, dp, b, parent.get(a)))

print("\n== axes of some joints (X, Y, Z rows in world space) ==")
for n in ("cog", "spine2", "head", "jaw", "tail1", "tail7", "L_scapula", "L_shoulder", "L_elbow", "L_wrist",
          "L_middle1", "L_hip", "L_knee", "L_ankle", "L_ball", "L_ear1", "L_eye", "R_elbow", "R_wrist"):
    R = T[idx[n]]
    print("%-11s X%s Y%s Z%s" % (n, R[0].round(3), R[1].round(3), R[2].round(3)))
print("\nL wrist Y vs palm: %.2f degrees" % ang(T[idx["L_wrist"]][1], PALM_L))
