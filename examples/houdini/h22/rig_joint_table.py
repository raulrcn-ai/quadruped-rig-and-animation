# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 2 (Face). What it does: joint table of a dog's animation rig (name, parent, position, origin of each
#   measurement), used by the mouth scripts.
# Where it goes: import (sys.path).
# New character: the values belong to one specific dog: use the file as a model of a table that records where each
#   joint came from, not for its values. Set RIG_NET and SKEL_TABLE_VFL to run it inside Houdini.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Joint table of a dog's animation rig, measured on the rest mesh.
Metres, real scale (withers 55 cm). The dog faces +Z, Y is up, +X is its left side (L).

Origin of each position:
  MEASURED  = centre of the cut perpendicular to the chain, outline or landmark of the mesh;
  ESTIMATED = bone with no mark on the skin (scapula, shoulder, hip, spine, pelvis, ear base):
              taken from an earlier correction rig (its lowered pose x 0.903), where the mesh had already bent.
Both sides are explicit, with no Skeleton Mirror: the legs of the mesh differ by up to 9 mm between L and R
(each leg ran its own IK when the mesh was posed), and the joint has to sit where the mesh bends.

The table has variants (VERSION, near the end): the measured TABLE, a lowered pose (LOWERING_LOW) and the joints moved
onto the mesh in the control rig's pose (JOINTS_ATM).

Use in Houdini (MCP execute): creates or updates RIG_NET/skel_joints (Detail wrangle, parm "joints").
Outside Houdini: python rig_joint_table.py json <out.json>  (for a plotting script)."""
import json
import sys

RIG_NET = "/obj/char_rig"  # change to your rig network
SKEL_TABLE_VFL = "<path-to>/skel_table.vfl"  # change: Detail wrangle that builds the joints from the "joints" parm (name|parent|x y z per line); not included in the skill

# name, parent, (x, y, z), origin
TABLE = [
    ("root", "", (0.0, 0.0, -0.060), "MEASURED: ground, between the front paws (z 0.20) and the hind paws (z -0.32)"),
    # ---- spine: the mesh does not mark the vertebrae. Line 7-8 cm below the back (back 0.51-0.52, belly 0.27-0.31)
    # a pelvis placed at the end of the trunk sits on the skin (perineum, z -0.30 to -0.32 in the middle): move it in
    ("pelvis", "root", (0.0, 0.445, -0.262), "ESTIMATED: sacrum, 4 cm in from the end of the trunk, 4.5 cm below the croup"),
    ("spine1", "pelvis", (0.0, 0.442, -0.170), "ESTIMATED: lumbar, 7.5 cm below the back"),
    ("spine2", "spine1", (0.0, 0.441, -0.077), "ESTIMATED: lumbar"),
    ("spine3", "spine2", (0.0, 0.443, 0.016), "ESTIMATED: thoracic, 6.4 cm below the back"),
    ("chest", "spine3", (0.0, 0.447, 0.108), "ESTIMATED: 7.3 cm below the withers"),
    # ---- neck and head: centre of the cut in the middle plane, perpendicular to the chain
    ("neck1", "chest", (0.0, 0.482, 0.214), "MEASURED: centre of the cut (5.1 cm from the nape, 12.4 from the front of the throat)"),
    ("neck2", "neck1", (0.0, 0.549, 0.259), "MEASURED: centre of the cut"),
    ("head", "neck2", (0.0, 0.612, 0.288), "MEASURED: centre of the cut at the base of the skull (5.2 / 5.7 cm)"),
    ("head_end", "head", (0.0, 0.572, 0.455), "MEASURED: tip of the nose"),
    # Jaw pivot at the mouth corner in this variant (chosen to fit an open-mouth model).
    # The anatomical joint is further back (z ~0.30); the body's jawWeight reaches z 0.31.
    ("jaw", "head", (0.0, 0.515, 0.355), "MEASURED: mouth corner in this variant; in the 'tmj' variant, the temporomandibular joint (see JOINTS_ATM)"),
    ("jaw_end", "jaw", (0.0, 0.505, 0.435), "MEASURED: tip of the chin"),
    # ---- eyes: centre of the eyeball and rest gaze
    ("L_eye", "head", (0.0332, 0.6058, 0.3495), "MEASURED: centre of the eyeball eye_L"),
    ("L_eye_end", "L_eye", (0.0332 + 0.258 * 0.03, 0.6058 - 0.052 * 0.03, 0.3495 + 0.965 * 0.03), "MEASURED: rest gaze, 3 cm"),
    ("R_eye", "head", (-0.0328, 0.6051, 0.3554), "MEASURED: centre of the eyeball eye_R"),
    ("R_eye_end", "R_eye", (-0.0328 - 0.258 * 0.03, 0.6051 - 0.052 * 0.03, 0.3554 + 0.965 * 0.03), "MEASURED: rest gaze, 3 cm"),
    # ---- ears: the flap leaves the top of the head, folds outward and drops. Centre of the flap in horizontal cuts.
    ("L_ear1", "head", (0.068, 0.632, 0.300), "ESTIMATED: base, where the flap merges into the head"),
    ("L_ear2", "L_ear1", (0.093, 0.600, 0.298), "MEASURED: upper fold of the flap"),
    ("L_ear3", "L_ear2", (0.085, 0.570, 0.318), "MEASURED: middle of the hanging flap"),
    ("L_ear_end", "L_ear3", (0.081, 0.532, 0.333), "MEASURED: tip"),
    ("R_ear1", "head", (-0.068, 0.632, 0.300), "ESTIMATED: base, where the flap merges into the head"),
    ("R_ear2", "R_ear1", (-0.093, 0.600, 0.292), "MEASURED: upper fold of the flap"),
    ("R_ear3", "R_ear2", (-0.085, 0.570, 0.316), "MEASURED: middle of the hanging flap"),
    ("R_ear_end", "R_ear3", (-0.078, 0.532, 0.333), "MEASURED: tip"),
    # ---- front legs
    # Canine structure: scapula about as long as the humerus, ~45° from the ground, shoulder angle 90-120°, elbow under
    # the withers. Here: scapula at 50°, shoulder 2.7 cm behind the front of the chest, elbow on the forearm axis.
    # The olecranon (back tip of the elbow) does not mark the joint: an elbow placed on it ends up in the back skin.
    ("L_scapula", "chest", (0.038, 0.478, 0.123), "ESTIMATED: top edge of the scapula, 50° from the ground, 128 mm from the shoulder"),
    ("L_shoulder", "L_scapula", (0.063, 0.380, 0.205), "ESTIMATED: 2.7 cm behind the front of the chest (z 0.232)"),
    ("L_elbow", "L_shoulder", (0.079, 0.266, 0.112), "MEASURED: forearm axis, 3 cm in front of the olecranon (z 0.080)"),
    ("L_carpus", "L_elbow", (0.059, 0.074, 0.146), "MEASURED: centre of the cut"),
    ("L_frontball", "L_carpus", (0.070, 0.018, 0.191), "MEASURED: centre of the cut"),
    ("L_fronttoe", "L_frontball", (0.070, 0.012, 0.230), "MEASURED: tip of the toes"),
    ("R_scapula", "chest", (-0.038, 0.478, 0.123), "ESTIMATED: top edge of the scapula, 50° from the ground, 128 mm from the shoulder"),
    ("R_shoulder", "R_scapula", (-0.063, 0.380, 0.205), "ESTIMATED: 2.7 cm behind the front of the chest"),
    ("R_elbow", "R_shoulder", (-0.072, 0.268, 0.130), "MEASURED: forearm axis, 2.5 cm in front of the olecranon (z 0.105)"),
    ("R_carpus", "R_elbow", (-0.064, 0.076, 0.145), "MEASURED: centre of the cut"),
    ("R_frontball", "R_carpus", (-0.067, 0.019, 0.190), "MEASURED: centre of the cut"),
    ("R_fronttoe", "R_frontball", (-0.068, 0.010, 0.227), "MEASURED: tip of the toes"),
    # ---- hind legs
    # A hip placed on the back skin of the thigh is wrong. The pelvis is a rigid bone: both hips symmetric,
    # 3.5 cm in from the average back skin (L -0.307, R -0.291 at y 0.395); x ±0.060 leaves 17 mm in the thinner R thigh.
    ("L_hip", "pelvis", (0.060, 0.395, -0.264), "ESTIMATED: 3.5 cm in from the back skin of the thigh"),
    ("L_knee", "L_hip", (0.087, 0.264, -0.231), "MEASURED: centre of the cut at the fold"),
    ("L_hock", "L_knee", (0.090, 0.088, -0.351), "MEASURED: centre of the cut"),
    ("L_hindball", "L_hock", (0.105, 0.020, -0.319), "MEASURED: centre of the cut"),
    ("L_hindtoe", "L_hindball", (0.105, 0.015, -0.293), "MEASURED: tip of the toes"),
    ("R_hip", "pelvis", (-0.060, 0.395, -0.264), "ESTIMATED: 3.5 cm in from the back skin of the thigh"),
    ("R_knee", "R_hip", (-0.086, 0.260, -0.233), "MEASURED: centre of the cut at the fold"),
    ("R_hock", "R_knee", (-0.089, 0.093, -0.348), "MEASURED: centre of the cut"),
    ("R_hindball", "R_hock", (-0.105, 0.019, -0.322), "MEASURED: centre of the cut"),
    ("R_hindtoe", "R_hindball", (-0.107, 0.014, -0.293), "MEASURED: tip of the toes"),
]

# Tail: measured centre line (centre of the cut at each joint of the correction rig, ±2 mm), one joint every ~2.2 cm.
# tail0 sits at the tail root and splits the turn of the root (see references/houdini/workflow.md).
TAIL = [
    (0.003, 0.470, -0.327), (0.002, 0.476, -0.356), (0.000, 0.483, -0.377), (0.000, 0.492, -0.396),
    (0.001, 0.503, -0.416), (0.000, 0.514, -0.435), (0.000, 0.526, -0.454), (0.000, 0.539, -0.470),
    (0.000, 0.556, -0.484), (0.000, 0.575, -0.495), (0.000, 0.596, -0.502), (0.000, 0.618, -0.505),
    (0.000, 0.639, -0.505), (0.000, 0.661, -0.501), (0.000, 0.682, -0.494), (0.000, 0.701, -0.484),
    (0.000, 0.719, -0.470), (0.000, 0.735, -0.455),
]
_parent = "pelvis"
for i, p in enumerate(TAIL):
    name = "tail_end" if i == len(TAIL) - 1 else "tail%d" % i
    origin = "MEASURED: tip of the tail" if name == "tail_end" else "MEASURED: centre line (centre of the cut)"
    TABLE.append((name, _parent, tuple(round(c, 4) for c in p), origin))
    _parent = name


# Variant "lowered": the TABLE joints posed by the rig itself with the COG 4 cm lower and the paws still. It is the rest
# skeleton of a lowered version of the mesh (rejected in the end). Body, head and tail 40 mm lower; elbow and knee bent
# by the IK; paws unchanged. The origin (MEASURED/ESTIMATED) of each joint is still the one in TABLE above.
LOWERING_LOW = {
    "root": (0.0000, 0.0000, -0.0600), "pelvis": (0.0000, 0.4050, -0.2620), "spine1": (0.0000, 0.4020, -0.1700),
    "spine2": (0.0000, 0.4010, -0.0770), "spine3": (0.0000, 0.4030, 0.0160), "chest": (0.0000, 0.4070, 0.1080),
    "neck1": (0.0000, 0.4420, 0.2140), "neck2": (0.0000, 0.5090, 0.2590), "head": (0.0000, 0.5720, 0.2880),
    "head_end": (0.0000, 0.5320, 0.4550), "jaw": (0.0000, 0.4750, 0.3550), "jaw_end": (0.0000, 0.4650, 0.4350),
    "L_eye": (0.0332, 0.5658, 0.3495), "L_eye_end": (0.0409, 0.5642, 0.3784),
    "R_eye": (-0.0328, 0.5651, 0.3554), "R_eye_end": (-0.0405, 0.5635, 0.3843),
    "L_ear1": (0.0680, 0.5920, 0.3000), "L_ear2": (0.0930, 0.5600, 0.2980), "L_ear3": (0.0850, 0.5300, 0.3180),
    "L_ear_end": (0.0810, 0.4920, 0.3330), "R_ear1": (-0.0680, 0.5920, 0.3000), "R_ear2": (-0.0930, 0.5600, 0.2920),
    "R_ear3": (-0.0850, 0.5300, 0.3160), "R_ear_end": (-0.0780, 0.4920, 0.3330),
    "L_scapula": (0.0380, 0.4380, 0.1230), "L_shoulder": (0.0630, 0.3400, 0.2050), "L_elbow": (0.0862, 0.2577, 0.0842),
    "L_carpus": (0.0590, 0.0736, 0.1454), "L_frontball": (0.0700, 0.0180, 0.1910), "L_fronttoe": (0.0700, 0.0120, 0.2300),
    "R_scapula": (-0.0380, 0.4380, 0.1230), "R_shoulder": (-0.0630, 0.3400, 0.2050), "R_elbow": (-0.0778, 0.2616, 0.0960),
    "R_carpus": (-0.0640, 0.0756, 0.1444), "R_frontball": (-0.0670, 0.0190, 0.1900), "R_fronttoe": (-0.0680, 0.0100, 0.2270),
    "L_hip": (0.0600, 0.3550, -0.2640), "L_knee": (0.0949, 0.2378, -0.2006), "L_hock": (0.0900, 0.0877, -0.3517),
    "L_hindball": (0.1050, 0.0200, -0.3190), "L_hindtoe": (0.1050, 0.0150, -0.2930),
    "R_hip": (-0.0600, 0.3550, -0.2640), "R_knee": (-0.0937, 0.2329, -0.2022), "R_hock": (-0.0889, 0.0927, -0.3487),
    "R_hindball": (-0.1050, 0.0190, -0.3220), "R_hindtoe": (-0.1070, 0.0140, -0.2930),
    "tail0": (0.0030, 0.4300, -0.3270), "tail1": (0.0020, 0.4360, -0.3560), "tail2": (0.0000, 0.4430, -0.3770),
    "tail3": (0.0000, 0.4520, -0.3960), "tail4": (0.0010, 0.4630, -0.4160), "tail5": (0.0000, 0.4740, -0.4350),
    "tail6": (0.0000, 0.4860, -0.4540), "tail7": (0.0000, 0.4990, -0.4700), "tail8": (0.0000, 0.5160, -0.4840),
    "tail9": (0.0000, 0.5350, -0.4950), "tail10": (0.0000, 0.5560, -0.5020), "tail11": (0.0000, 0.5780, -0.5050),
    "tail12": (0.0000, 0.5989, -0.5050), "tail13": (0.0000, 0.6209, -0.5010), "tail14": (0.0000, 0.6419, -0.4940),
    "tail15": (0.0000, 0.6609, -0.4840), "tail16": (0.0000, 0.6789, -0.4700), "tail_end": (0.0000, 0.6950, -0.4550),
}
# Variant "tmj": jaw pivot (jaw) at the temporomandibular joint (TMJ). The jaw is one rigid bone with no bend in the
# middle, so its pivot is the joint, behind the mouth corner. References: the TMJ sits between the end of the
# zygomatic arch and the ear opening; in carnivores the condyle is low, and the line of the teeth, extended, nearly
# crosses the TMJ. Here: at the height of the line of the upper tooth tips (y 0.535), 2.2 cm behind the mouth corner,
# below the front of the ear base. The jaw is a single bone (jaw -> jaw_end, chin). A pivot at 0.535/0.347 (in front
# of the corner) was discarded: behind it the line of the lips dropped when closing and the sides never sealed.
# The TABLE joints were moved onto the mesh in the pose of the APEX control rig: each joint follows the rigid fit of
# the skin around it (the posed low mesh has the same points as the rest mesh); elbow and knee by two-bone IK with
# the TABLE lengths; nose, mouth corner and chin measured again; eyes at the centre of the eyeball; root on the ground
# (unchanged). The origin (MEASURED/ESTIMATED) is still the one in TABLE.
JOINTS_ATM = {
    "root": (0.0000, 0.0000, -0.0600), "pelvis": (-0.0001, 0.4475, -0.2834), "spine1": (0.0001, 0.4446, -0.1924),
    "spine2": (0.0000, 0.4428, -0.0989), "spine3": (-0.0000, 0.4447, -0.0057), "chest": (-0.0003, 0.4485, 0.0864),
    "neck1": (0.0000, 0.4827, 0.1929), "neck2": (0.0001, 0.5505, 0.2373), "head": (0.0000, 0.6138, 0.2662),
    "head_end": (0.0000, 0.5719, 0.4391), "jaw": (0.0000, 0.5350, 0.2650), "jaw_end": (0.0000, 0.5043, 0.4172),
    "L_eye": (0.0331, 0.6073, 0.3274), "L_eye_end": (0.0408, 0.6057, 0.3564), "R_eye": (-0.0326, 0.6063, 0.3335),
    "R_eye_end": (-0.0405, 0.6048, 0.3625), "L_ear1": (0.0680, 0.6338, 0.2783), "L_ear2": (0.0930, 0.6018, 0.2763),
    "L_ear3": (0.0850, 0.5718, 0.2963), "L_ear_end": (0.0810, 0.5338, 0.3113), "R_ear1": (-0.0680, 0.6338, 0.2783),
    "R_ear2": (-0.0930, 0.6018, 0.2703), "R_ear3": (-0.0850, 0.5718, 0.2943), "R_ear_end": (-0.0779, 0.5337, 0.3112),
    "L_scapula": (0.0368, 0.4795, 0.1010), "L_shoulder": (0.0620, 0.3750, 0.1815),
    "L_elbow": (0.0797, 0.2604, 0.0896), "L_carpus": (0.0590, 0.0738, 0.1460),
    "L_frontball": (0.0700, 0.0179, 0.1910), "L_fronttoe": (0.0701, 0.0120, 0.2302),
    "R_scapula": (-0.0368, 0.4798, 0.1010), "R_shoulder": (-0.0614, 0.3743, 0.1813),
    "R_elbow": (-0.0765, 0.2640, 0.1048), "R_carpus": (-0.0640, 0.0759, 0.1450),
    "R_frontball": (-0.0670, 0.0190, 0.1900), "R_fronttoe": (-0.0680, 0.0100, 0.2271),
    "L_hip": (0.0604, 0.3985, -0.2851), "L_knee": (0.0880, 0.2707, -0.2416), "L_hock": (0.0900, 0.0880, -0.3512),
    "L_hindball": (0.1050, 0.0199, -0.3190), "L_hindtoe": (0.1050, 0.0149, -0.2929),
    "R_hip": (-0.0600, 0.3987, -0.2847), "R_knee": (-0.0843, 0.2663, -0.2431), "R_hock": (-0.0890, 0.0929, -0.3482),
    "R_hindball": (-0.1050, 0.0190, -0.3220), "R_hindtoe": (-0.1070, 0.0140, -0.2929),
    "tail0": (0.0037, 0.4718, -0.3484), "tail1": (0.0028, 0.4776, -0.3773), "tail2": (0.0006, 0.4847, -0.3984),
    "tail3": (0.0002, 0.4937, -0.4175), "tail4": (0.0010, 0.5048, -0.4376), "tail5": (-0.0001, 0.5158, -0.4567),
    "tail6": (-0.0001, 0.5278, -0.4757), "tail7": (-0.0000, 0.5408, -0.4917), "tail8": (-0.0000, 0.5578, -0.5057),
    "tail9": (0.0000, 0.5768, -0.5167), "tail10": (-0.0000, 0.5978, -0.5237), "tail11": (-0.0000, 0.6198, -0.5267),
    "tail12": (-0.0000, 0.6408, -0.5267), "tail13": (0.0000, 0.6628, -0.5227), "tail14": (-0.0000, 0.6838, -0.5157),
    "tail15": (-0.0000, 0.7028, -0.5057), "tail16": (0.0000, 0.7208, -0.4917),
    "tail_end": (-0.0000, 0.7369, -0.4767),
}

VERSION = "tmj"  # which variant position() returns: "measured" = TABLE as measured; "lowered" = LOWERING_LOW (rejected); "tmj" = JOINTS_ATM


def position(name, xyz):
    if VERSION == "lowered":
        return LOWERING_LOW[name]
    if VERSION == "tmj":
        return JOINTS_ATM[name]
    return xyz


def as_text():
    return "\n".join("%s|%s|%.4f %.4f %.4f" % (n, p, *position(n, xyz)) for n, p, xyz, _ in TABLE)


def as_plot():
    return {n: [*position(n, xyz), o.split(":")[0], p] for n, p, xyz, o in TABLE}


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "json":
    json.dump(as_plot(), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(sys.argv[2], len(TABLE), "joints")
elif __name__ == "__main__":
    import hou

    net = hou.node(RIG_NET)
    vex = open(SKEL_TABLE_VFL, encoding="utf-8").read()
    w = net.node("skel_joints")
    if w is None:
        w = net.createNode("attribwrangle", "skel_joints")
        w.setPosition(hou.Vector2(0, -1.5))
        w.parm("class").set("detail")
        w.parm("snippet").set(vex)
        w.addSpareParmTuple(hou.StringParmTemplate("joints", "Joints (name|parent|x y z)", 1,
                                                   string_type=hou.stringParmType.Regular,
                                                   tags={"editor": "1", "editorlines": "20-60"}))
    w.parm("joints").set(as_text())
    g = w.geometry()
    print("skel_joints:", len(g.points()), "joints,", len(g.prims()), "bones | table:", len(TABLE))
    names = g.pointStringAttribValues("name")
    assert len(set(names)) == len(names), "repeated name"
