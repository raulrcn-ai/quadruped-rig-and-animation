# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 5 / 10 (Controls and limits). Does: Configure Controls by script: FK rings measured on the skin, colors per side, limits with parmname = r.
# Where it goes: execute (sets up the rig_controls node); reads the limits from range_of_motion.py.
# Change for a new character: RIG_NET, the node of scattered points (_meas_scatter), ARM_FK, the joint lists; EXAMPLES_DIR
#   (where range_of_motion.py lives, or your own copy of it).
# How to check: lock checked in the Animate state (r_use_min_lock, references/method/limits-and-twist.md, section 7).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Configures the FK controls of the rig (node rig_controls, apex::configurecontrols).
# - FK = ring (circle_wires) around the bone: the ring sits on the XY plane of the library; r = (0,90,0) puts it around
#   the X axis (all joints aim along X). Library diameter: 0.125 m at scale 1.
# - Ring radius = 1.3 x mean skin radius around the joint (slice perpendicular to the bone, scattered points).
# - Colors (taste: ask the user; default here): L blue, R red, center yellow (light tones = FK); root and cog in strong yellow.
# - Shoulder limit: Z +-170, Y from -170 to +145 (twist singularity with the arm straight up; zero in A pose).
import hou, numpy as np
RIG_NET = "/obj/char_rig"  # change to your rig network
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where range_of_motion.py lives
rig = hou.node(RIG_NET)
cc = rig.node("rig_controls")
S = np.array(rig.node("_meas_scatter").geometry().pointFloatAttribValues("P")).reshape(-1, 3)
sk = rig.node("skel_orient").geometry()
names = sk.pointStringAttribValues("name")
P = dict(zip(names, np.array(sk.pointFloatAttribValues("P")).reshape(-1, 3)))
T = dict(zip(names, np.array(sk.pointFloatAttribValues("transform")).reshape(-1, 3, 3)))
L_FK, R_FK, C_FK, C_STRONG = (0.45, 0.75, 1.0), (1.0, 0.55, 0.5), (1.0, 0.92, 0.45), (1.0, 0.8, 0.1)
L_IK, R_IK = (0.15, 0.4, 1.0), (1.0, 0.25, 0.15)     # IK stronger than the FK of the same side
# arm with IK/FK (rig_arm_ikfk): the FK control of the arm is the node <joint>_fk; the parameter kept its name
ARM_FK = {l + j for l in ("L_", "R_") for j in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle", "ball",
                                                   "index1", "middle1", "ring1", "pinky1")}   # arms, legs and finger roots
ARM_FK |= {"pelvis", "spine1", "spine2", "spine3", "chest"}   # spine with FK/spline switch (rig_spine_ikfk)
C_IK_CENTER = (1.0, 0.6, 0.1)                                # spine spline controls
def group_of(j):
    return j + "_fk" if j in ARM_FK else j
RING = (0, 90, 0)

CHILDREN = {}
for pr in sk.prims():
    vs = pr.vertices(); CHILDREN.setdefault(names[vs[0].point().number()], []).append(names[vs[1].point().number()])
MAIN = {"chest": "neck1", "head": "head_end", "L_shoulder": "L_elbow", "R_shoulder": "R_elbow", "L_elbow": "L_wrist",
             "R_elbow": "R_wrist", "L_wrist": "L_middle1", "R_wrist": "R_middle1", "L_ankle": "L_ball", "R_ankle": "R_ball",
             "L_ball": "L_ball_end", "R_ball": "R_ball_end", "L_scapula": "L_shoulder", "R_scapula": "R_shoulder"}

def skin_radius(j):
    axis = T[j][0]
    if j.startswith("R_"): axis = -axis
    # slice at 35% of the way to the main child: at the joint itself the slice catches the trunk (shoulder) or the head (ear)
    fs = [f for f in CHILDREN.get(j, []) if "Twist" not in f and not f.endswith("Half")]
    child = MAIN.get(j, fs[0] if len(fs) == 1 else None)
    center = P[j] + 0.35 * (P[child] - P[j]) if child else P[j]
    d = S - center
    along = d @ axis
    perp = np.linalg.norm(d - along[:, None] * axis, axis=1)
    sel = (np.abs(along) < 0.003) & (perp < 0.09)
    if sel.sum() < 10: return 0.01
    r = perp[sel]
    # only the closest ring (avoids catching another body part in the same slice)
    return float(np.percentile(r[r < np.percentile(r, 40) * 1.8], 60))

def color(j):
    return L_FK if j.startswith("L_") else R_FK if j.startswith("R_") else C_FK

CONFIG = []
def add(group, shape, t=(0, 0, 0), r=(0, 0, 0), s=1.0, c=C_FK):
    CONFIG.append((group, shape, t, r, s if isinstance(s, tuple) else (s, s, s), c))

# root on the ground and cog around the body (world axes: the lying ring sits around Y)
add("root", "circle_wires", r=(90, 0, 0), s=0.30 / 0.125, c=C_STRONG)
add("cog", "circle_wires", r=(90, 0, 0), s=0.24 / 0.125, c=C_STRONG)
add(group_of("pelvis"), "circle_wires", r=RING, s=2 * 1.2 * skin_radius("pelvis") / 0.125, c=C_FK)
FK = [n for n in names if n not in ("root", "cog", "pelvis") and not n.endswith("_end") and "Twist" not in n and not n.endswith("Half") and "Corr" not in n]
for j in FK:
    # on R the local axis points the other way (behavior mirror): shape offset with flipped sign
    # (without it the R eye disc sat behind the eye, inside the head)
    sg = 1.0 if j.startswith("L_") else -1.0
    if j.endswith("_eye"):
        add(j, "circle_wires", t=(sg * 0.016, 0, 0), r=RING, s=0.022 / 0.125, c=color(j))   # disc in front of the eye
        continue
    if "lid" in j:
        # small ring in front of the eyelid, facing the gaze; local -Y = up on the upper one and down on the lower one
        add(j, "circle_wires", t=(sg * 0.015, -sg * 0.013, 0), r=RING, s=0.009 / 0.125, c=color(j))
        continue
    if j in ARM_FK:
        r = skin_radius(j); rr = max(r * (1.3 if r < 0.03 else 1.12), 0.004)
        add(group_of(j), "circle_wires", r=RING, s=2 * rr / 0.125, c=color(j))
        continue
    if j.endswith("_scapula"):
        # a single control for the scapula (no other control on the same part); ring around the bone, halfway along
        # pivot -> shoulder, coming out through the skin of the back and the side (the slice would catch the whole trunk)
        mid = 0.5 * float(np.linalg.norm(P[MAIN[j]] - P[j]))
        add(j, "circle_wires", t=(mid if j.startswith("L_") else -mid, 0, 0), r=RING, s=2 * 0.03 / 0.125, c=color(j))
        continue
    r = skin_radius(j)
    rr = r * (1.3 if r < 0.03 else 1.12)       # thick parts (trunk, tail, thigh): smaller margin, less cluttered rings
    rr = max(rr, 0.004)
    add(j, "circle_wires", r=RING, s=2 * rr / 0.125, c=color(j))

# spline spine: plate on the hip and on the chest (cog axes, perpendicular to the spine at rest), small ball for the middle
# drawn behind the back (the pivot sits between spine2 and spine3)
add("spine_hip_ik", "box_wires", s=(0.13 / 0.125, 0.02 / 0.125, 0.12 / 0.125), c=C_IK_CENTER)
add("spine_chest_ik", "box_wires", s=(0.15 / 0.125, 0.02 / 0.125, 0.12 / 0.125), c=C_IK_CENTER)
add("spine_mid_ik", "ball_wires", t=(0, 0, -0.07), s=0.016 / 0.125, c=C_IK_CENTER)

# arm IK: box on the hand (in the wrist orientation) and small ball on the elbow pole
for side, cik in (("L", L_IK), ("R", R_IK)):
    add(side + "_hand_ik", "box_wires", s=0.03 / 0.125, c=cik)
    add(side + "_elbow_pole", "ball_wires", s=0.012 / 0.125, c=cik)
    # leg: thin plate on the sole (the control sits at the ankle, world axes; the drawing goes down to the ground and to
    # the middle of the measured sole: 15.7 mm outward, 50 mm forward, 28 mm down)
    sx = 1.0 if side == "L" else -1.0
    add(side + "_foot_ik", "box_wires", t=(sx * 0.0157, -0.028, 0.050), s=(0.075 / 0.125, 0.006 / 0.125, 0.125 / 0.125), c=cik)
    add(side + "_knee_pole", "ball_wires", s=0.012 / 0.125, c=cik)
    for pv in ("_heel_piv", "_toetip_piv", "_tiltout_piv", "_tiltin_piv"):
        add(side + pv, "ball_wires", s=0.008 / 0.125, c=cik)
    add(side + "_ball_piv", "circle_wires", r=(0, 90, 0), s=0.022 / 0.125, c=cik)
    add(side + "_toes_ik", "circle_wires", r=RING, s=0.03 / 0.125, c=cik)
    # paw (palm pivots, in the wrist frame): small balls on the support points; knuckle ring around
    # the roll axis (Z of the hand); finger control = ring around the fingers, in their middle
    for pv in ("_palmheel_piv", "_palmtip_piv", "_palmout_piv", "_palmin_piv"):
        add(side + pv, "ball_wires", s=0.006 / 0.125, c=cik)
    add(side + "_palmknuckle_piv", "circle_wires", s=0.018 / 0.125, c=cik)
    add(side + "_fingers_ik", "circle_wires", t=(sx * 0.018, 0, 0), r=RING, s=0.036 / 0.125, c=cik)

cc.parm("controls").set(0)
cc.parm("controls").set(len(CONFIG))
for i, (g, shape, t, r, s, c) in enumerate(CONFIG, start=1):
    cc.parm("control_group%d" % i).set(g)
    cc.parm("use_shapeoverride%d" % i).set(1); cc.parm("shapename%d" % i).set(shape)
    cc.parm("use_shapeoffset%d" % i).set(1); cc.parm("mode%d" % i).set("override")
    cc.parmTuple("t%d" % i).set(t); cc.parmTuple("r%d" % i).set(r); cc.parmTuple("s%d" % i).set(s)
    cc.parm("use_color%d" % i).set(1); cc.parmTuple("color%d" % i).set(c)
# rotation limits from the range-of-motion table APPROVED by the user (apply only after approval):
# range_of_motion.py (control values per channel X/Y/Z; saved as <character>/docs/range_of_motion.json). Type "lock":
# always locks the handle in Animate (min/max without lock only locks with "Enforce Parm Limits" on). Does not apply inside the IK.
# Before the table, the shoulder had only the technical limit (Y up to +145: the twist flips 180 degrees with the arm straight up, zero in A);
# the approved table stays inside it (Y up to +85, Z up to +150).
idx = {cc.parm("control_group%d" % i).eval(): i for i in range(1, cc.parm("controls").eval() + 1)}
AMP = {"__name__": "lib"}
exec(open(hou.text.expandString(EXAMPLES_DIR + "/range_of_motion.py"), encoding="utf-8").read(), AMP)
no_group = []
for ctrl, lim in AMP["L"].items():
    g = group_of(ctrl)
    if g not in idx:
        no_group.append(ctrl); continue
    i = idx[g]
    cc.parm("use_parmlimits%d" % i).set(1); cc.parm("parmlimits%d" % i).set(1)
    s = "%d_1" % i
    # name = port of the TransformObject ("r"), not the promoted parameter: the property becomes "min_lock:r", which is what
    # Animate reads (with "L_elbow_r" the lock was stored but off in Animate; verified (Houdini 22.0.466))
    cc.parm("parmname_" + s).set("r")
    cc.parm("use_minlockv3_" + s).set(1); cc.parmTuple("minlockv3_" + s).set(tuple(lim[e][0] for e in "XYZ"))
    cc.parm("use_maxlockv3_" + s).set(1); cc.parmTuple("maxlockv3_" + s).set(tuple(lim[e][1] for e in "XYZ"))
print("limits applied:", len(AMP["L"]) - len(no_group), "| without a group in Configure Controls:", no_group)
# eyelids: only Z (close); X and Y locked at 0. Measured with rays: the upper one alone covers 100% of the
# eyeball at 70 degrees and overshoots at 110; limit 80. The lower one up to 35.
for side in ("L", "R"):
    for base, zmax in (("lidUpper", 80), ("lidLower", 35)):
        i = idx[side + "_" + base]
        cc.parm("use_parmlimits%d" % i).set(1); cc.parm("parmlimits%d" % i).set(1)
        s = "%d_1" % i
        cc.parm("parmname_" + s).set("r")
        cc.parm("use_minlockv3_" + s).set(1); cc.parmTuple("minlockv3_" + s).set((0, 0, -15))
        cc.parm("use_maxlockv3_" + s).set(1); cc.parmTuple("maxlockv3_" + s).set((0, 0, zmax))
print("controls configured:", len(CONFIG))
print("radii (mm):", {j: round(skin_radius(j) * 1000, 1) for j in ("spine2", "chest", "neck1", "head", "L_shoulder", "L_elbow", "L_wrist", "L_hip", "L_knee", "L_ankle", "tail1", "tail6", "tail11", "L_middle2", "L_ear1")})
print(cc.errors(), cc.warnings()[:3])
