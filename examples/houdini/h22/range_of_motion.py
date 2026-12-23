# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 6 (Controls and limits). Does: range-of-motion table per channel, in control values, with the basis of each row.
# Where it goes: execute; writes the proposal to JSON for the user to approve.
# Change for a new character: ALL values are for a small tree squirrel (case ROD-H): redo them from research on your
#   animal (references/method/limits-and-twist.md, section 3); DATA_DIR.
# How to check: show the table to the user and get it approved.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Proposed range-of-motion table for the rodent rig, in CONTROL values (degrees), per channel.
# Convention measured on the rig (+20 on each channel, a script that collects the control values used by the poses, and a direction test):
#   shoulder X turns the humerus, Y+ opens (up/out), Z+ brings the arm forward; zero = A pose (ask the user which zero pose)
#   elbow Z+ bends; wrist X+ pronates (zero = palm forward = full supination), Y deviation, Z+ bends toward the palm
#   hip Z+ extends (thigh back), Y+ adducts (inward); knee Z+ bends; ankle Z+ plantar flexion
#   spine, neck, head: X twists, Y+ bends to the right, Z+ bends forward/down
#   jaw Z+ opens; fingers Z+ close
# Basis of each row in BASES. "estimate" = no number for the animal; the value is a ceiling until there is data.
# Use: exec in Houdini (reads DATA_DIR/range_of_motion_use.json, the control values used by each pose);
#   writes DATA_DIR/range_of_motion_proposal.json.
import hou, json

DATA_DIR = "$HIP/../rig_data/"  # change: folder with the rig data files (keep the trailing slash)

def lim(x, y, z):
    return {"X": x, "Y": y, "Z": z}

L = {}
BASE = {}
for side in ("L", "R"):                       # behavior mirror: the same values serve R
    L[side + "_scapula"] = lim((-10, 10), (-20, 20), (-35, 35)); BASE[side + "_scapula"] = "scapula"
    # Y up to +85, not +90: +90 is the lock of the middle axis of the XYZ order
    L[side + "_shoulder"] = lim((-60, 60), (-45, 85), (-60, 150)); BASE[side + "_shoulder"] = "shoulder"
    L[side + "_elbow"] = lim((-5, 5), (-5, 5), (-5, 145)); BASE[side + "_elbow"] = "elbow"
    L[side + "_wrist"] = lim((-20, 170), (-30, 30), (-90, 90)); BASE[side + "_wrist"] = "wrist"
    for d in ("index", "middle", "ring", "pinky"):
        L["%s_%s1" % (side, d)] = lim((-10, 10), (-20, 20), (-45, 90)); BASE["%s_%s1" % (side, d)] = "finger_base"
        L["%s_%s2" % (side, d)] = lim((-5, 5), (-5, 5), (-10, 100)); BASE["%s_%s2" % (side, d)] = "finger"
        L["%s_%s3" % (side, d)] = lim((-5, 5), (-5, 5), (-10, 90)); BASE["%s_%s3" % (side, d)] = "finger"
    L[side + "_thumb1"] = lim((-10, 10), (-20, 20), (-20, 60)); BASE[side + "_thumb1"] = "thumb"
    L[side + "_hip"] = lim((-40, 40), (-60, 30), (-80, 105)); BASE[side + "_hip"] = "hip"
    L[side + "_knee"] = lim((-5, 5), (-5, 5), (-95, 40)); BASE[side + "_knee"] = "knee"
    L[side + "_ankle"] = lim((-30, 90), (-30, 30), (-50, 120)); BASE[side + "_ankle"] = "ankle"
    L[side + "_ball"] = lim((-10, 10), (-15, 15), (-60, 45)); BASE[side + "_ball"] = "ball"
    for t in range(1, 6):
        for k in range(1, 3 if t == 1 else 4):          # the big toe has 2 phalanges (there is no toe1_3)
            n = "%s_toe%d_%d" % (side, t, k)
            L[n] = lim((-10, 10), (-20, 20), (-60, 90)) if k == 1 else lim((-5, 5), (-5, 5), (-10, 90))
            BASE[n] = "toe_part"
    for e in ("ear1", "ear2"):
        L[side + "_" + e] = lim((-20, 20), (-30, 30), (-30, 40)); BASE[side + "_" + e] = "ear"
    L[side + "_eye"] = lim((0, 0), (-30, 30), (-25, 25)); BASE[side + "_eye"] = "eye"
# spine: sum of pelvis + 4 joints. +-40 per joint would sum to +-180: the body bent backward into a ring.
# Now: bend forward 160 (curled up, sleeping), backward 70, sideways +-86, twist +-63.
L["pelvis"] = lim((-15, 15), (-20, 20), (-20, 30)); BASE["pelvis"] = "spine"
for n, y, z in (("spine1", 18, (-15, 35)), ("spine2", 18, (-15, 35)), ("spine3", 15, (-10, 30)), ("chest", 15, (-10, 30))):
    L[n] = lim((-12, 12), (-y, y), z); BASE[n] = "spine"
# neck + head: sum turns +-110, sideways +-75, down 110, up 100
L["neck1"] = lim((-35, 35), (-25, 25), (-30, 35)); BASE["neck1"] = "neck"
L["neck2"] = lim((-35, 35), (-25, 25), (-30, 35)); BASE["neck2"] = "neck"
L["head"] = lim((-40, 40), (-25, 25), (-40, 40)); BASE["head"] = "neck"
L["jaw"] = lim((-3, 3), (-3, 3), (-3, 35)); BASE["jaw"] = "jaw"
# tail: +-90 per joint on 12 joints made a spiral. Looser base (lifts the tail), the rest +-25
L["tail1"] = lim((-15, 15), (-60, 60), (-90, 90)); BASE["tail1"] = "tail"
for k in range(2, 13):
    L["tail%d" % k] = lim((-10, 10), (-25, 25), (-25, 25)); BASE["tail%d" % k] = "tail"

BASES = {
    "scapula": "estimate. In small mammals the scapula is the segment that contributes most to the forelimb step (Fischer et al. 2002); use in the poses: Z -20..25",
    "shoulder": "cat: ~135 degrees of range in the step plane (Lascelles et al. 2012); walking rat: 128 degrees forward and back, 40 of abduction, 54 of humerus rotation (Bonnan et al. 2016). The squirrel climbs and reaches above the head: Z up to 150 is an estimate",
    "elbow": "walking rat: inner angle 30-123 degrees (Bonnan et al. 2016); cat ~144 degrees of range (Lascelles et al. 2012). Rig rest pose: bent 7 degrees. Hinge: X and Y only +-5",
    "wrist": "at the rig zero the palm faces forward (full supination, measured); full pronation ~165-170 degrees from there (human ceiling: supination 85-90 + pronation 80, AAOS); the planted paw uses 152. Bend: human ceiling 80 toward the palm / 70 backward; cat ~185 degrees at the carpus (Lascelles 2012); the planted paw uses -60. Deviation: human 20/30",
    "finger_base": "human ceiling: finger base 0-90; extension down to -45 for the planted paw (fingers up when planted)",
    "finger": "human ceiling: middle joints 0-100, tip 0-90",
    "thumb": "the squirrel's reduced thumb (a stub with a nail): little movement; estimate",
    "hip": "cat: ~122 degrees of range (Lascelles 2012). The rig's running poses already use 160 degrees (Z -65..95); in the jump the squirrel extends hip and knee a lot; estimate",
    "knee": "cat: ~146 degrees of range (Lascelles 2012). Rig rest pose: bent 115 degrees (inner angle 65). Z -95 = almost straight (inner ~160); Z +40 = inner ~25",
    "ankle": "cat: ~148 degrees (Lascelles 2012). The squirrel turns the hind foot to climb down head first: plantar flexion + supination (Jenkins and McClearn 1984; Etnier 2025, numbers only in the paid text): Z up to 120 and X up to 90 are estimates. Rest pose: inner angle 67",
    "ball": "estimate: the toes bend up when the heel rises",
    "toe_part": "like the fingers: human ceiling; the base extends down to -60 for the heel to rise",
    "spine": "no per-segment number for the animal (Monsees et al. 2022 used +-90 for lack of data). In small mammals spine flexion gives about half of the step and grows near the sacrum (Schilling and Hackert 2006): lumbar looser than the chest. Sum: bend forward 160 (curled up), backward 70, sideways +-86, twist +-63; estimate checked on the image",
    "neck": "estimate; sum of neck and head: turn +-110, sideways +-75, down 110, up 100 (Monsees 2022 used +-90 per joint, as a ceiling)",
    "jaw": "rodents: bite studied up to ~30 degrees of opening (beaver, sciuromorph; Cox et al.); use in the poses: 18; estimate",
    "tail": "no data; Monsees 2022 used +-90 per joint (with 12 joints that makes a spiral). The squirrel lifts and curls the tail over the back: base +-90 up and down, the rest +-25 (sum ~365); the tail pose uses up to 25; little twist of its own",
    "ear": "estimate (the red squirrel's ear moves little)",
    "eye": "estimate; no roll (X locked)",
}

if __name__ != "lib":
    OUT_DIR = hou.text.expandString(DATA_DIR)
    U = json.load(open(OUT_DIR + "range_of_motion_use.json"))
    outside = []
    for pose, vals in U["use"].items():
        for c, v in vals.items():
            if c not in L:
                continue
            for k, axis in enumerate("XYZ"):
                a, b = L[c][axis]
                if v[k] < a - 0.05 or v[k] > b + 0.05:
                    outside.append((pose, c, axis, v[k], (a, b)))
    print("controls in the table:", len(L), "| without a limit:", sorted(set(U["controls"]) - set(L)))
    print("rig pose values outside the proposal:", len(outside))
    for f in outside:
        print("  %-26s %-12s %s = %7.1f  (proposal %s)" % f)
    json.dump({"_read_me": "Proposed range-of-motion table of the rig, in control values (degrees). NOT APPROVED.",
               "limits": L, "base_by_control": BASE, "bases": BASES}, open(OUT_DIR + "range_of_motion_proposal.json", "w"), indent=1, ensure_ascii=False)
