"""Scale card: turns the skill's fixed numbers into thresholds for THIS character.

The distances and speeds in the skill were measured on specific animals (a dog with the withers at 0.55 m, a goat
at 0.76 m). Copied as they are onto another size they pass what is wrong or flag what is right (on a 0.30 m raccoon
a 5 cm pole went under the floor and a 20 cm leak radius reached the paw of the chain being tested). Here each value
is a ratio of the character's own height, checked against the case it came from. Rule and table:
`references/method/scale-and-structure.md`.

Does not depend on Houdini or Blender. Measure H in the program (rest pose, ground at 0):
    H = withers height (top of the skin above the scapulae) for a quadruped; hip height for a biped;
    for a creature with no legs, the length of the body along its axis.

Use (python -I):
    python scale_card.py --H 0.30 --fps 24 --out <character>/docs/scale_card.json
    python scale_card.py --H 0.30 --check          # also prints the value on the source animal (sanity check)
Running it again with --out keeps what it did not write: the "structure" block and any threshold added by hand.
As a library:
    S = runpy.run_path(".../scale_card.py", run_name="lib")
    card = S["card"](H=0.30, fps=24)
    card["thresholds"]["pole_clearance"]["value"]   # metres
"""
import argparse
import json
import math
import os

# name: (value on the source animal, unit, H of the source animal in m, source case, where the skill uses it)
LENGTHS = {
    "pole_clearance":        (0.05,   "m", 0.55, "DOG-B", "method/ik-fk-controls.md, 'Pole and reach' (min. outside the skin)"),
    "pole_offset_limit":     (0.10,   "m", 0.55, "DOG-B", "method/ik-fk-controls.md, 'Pole and reach' (manual offset when animating by script)"),
    "control_pivot_audit":   (0.015,  "m", 0.76, "GOAT",  "method/ik-fk-controls.md, 'Visible controls' (shape-pivot and pivot-target)"),
    "switch_gear_size":      (0.03,   "m", 0.55, "DOG-A", "method/ik-fk-controls.md, 'Visible controls'"),
    "switch_gear_offset":    (0.20,   "m", 0.55, "DOG-A", "method/ik-fk-controls.md, 'Visible controls'"),
    "skin_clearance_low":    (0.01,   "m", 0.55, "DOG-B", "method/anatomy-and-joints.md, 'Check' (joint closer than this to the skin is suspect)"),
    "elbow_ahead_olecranon": (0.0275, "m", 0.55, "DOG-B", "method/anatomy-and-joints.md, 'Check' (quadruped elbow)"),
    "pelvis_inward":         (0.04,   "m", 0.55, "DOG-B", "method/anatomy-and-joints.md, 'Check' (pelvis from the end of the trunk)"),
    "body_rise_min":         (0.05,   "m", 0.55, "DOG-A", "method/generated-model.md, section 6 (rise from the new rest)"),
    "cog_rise_test":         (0.05,   "m", 0.55, "DOG-A", "method/generated-model.md, section 6 (COG up with no paw slipping)"),
    "arap_region":           (0.15,   "m", 0.55, "DOG-A", "method/generated-model.md, section 6 (skin smoothing region)"),
    "deform_paw_pull":       (0.20,   "m", 0.55, "DOG-B", "method/deformation.md, 'Battery' (paw pulled)"),
    "leak_near":             (0.06,   "m", 0.55, "DOG-B", "method/deformation.md, 'Leak' (outside the rotated chain, farther than)"),
    "leak_move":             (0.003,  "m", 0.55, "DOG-B", "method/deformation.md, 'Leak' (moved more than)"),
    "leak_far":              (0.20,   "m", 0.55, "DOG-B", "method/deformation.md, 'Leak' (nothing farther than this moves)"),
    "far_weight":            (0.25,   "m", 0.55, "DOG-B", "method/quadrupeds.md, 'Weight lost from a brush stroke'"),
    "scapula_slide_max":     (0.05,   "m", 0.55, "DOG-B", "method/quadrupeds.md, 'From video to rig' (scapula along the IK root)"),
    "stance_slip_walk":      (0.0025, "m", 0.55, "DOG-B", "method/quadrupeds.md, 'Paws' (slip in the walk, every 1/4 frame)"),
    "stance_gap":            (0.0025, "m", 0.55, "starting value, same as the slip", "method/anatomy-and-joints.md, 'Support check'; method/blocking.md, E5.6 (stance region above the floor)"),
    "rest_residue_ik":       (0.0012, "m", 0.55, "DOG-A", "SKILL.md 'Rig ready' 1 (gap at the hock of an IK with reverse foot, rest pose)"),
    "toe_below_rest":        (0.0022, "m", 0.55, "DOG-B", "method/quadrupeds.md, 'Toes in stance and swing' (tip below rest)"),
    "jump_toe_clearance":    (0.015,  "m", 0.55, "DOG-B", "method/quadrupeds.md, jump (front toes at take-off)"),
}

# Rotation speed at the joint, in degrees per frame, at 30 fps (DOG-B toe, on the walk already converted to 30 fps:
# ~21 looked like a pop, 12-15 natural).
ANGLE_SPEEDS = {
    "rot_speed_pop":     (21.0, 0.55, 30, "DOG-B", "method/polish.md, 'Check' (rotation speed at the joints)"),
    "rot_speed_natural": (15.0, 0.55, 30, "DOG-B", "method/polish.md, 'Check'; method/quadrupeds.md, toes"),
}


def scaled_length(value, h_source, H):
    """Same ratio to the height: value / h_source * H."""
    return value / h_source * H


def scaled_angle_speed(value, h_source, fps_source, H, fps):
    """Dynamic similarity (Alexander & Jayes 1983): at the same Froude number, times scale with sqrt(H/g), so the
    same angle is covered sqrt(h_source/H) times faster on a smaller animal. Per frame: x fps_source/fps."""
    return value * math.sqrt(h_source / H) * fps_source / fps


def card(H, fps=24, check=False):
    if H <= 0:
        raise ValueError("H must be the character's height in metres (> 0)")
    out = {"H_m": H, "fps": fps, "rule": "references/method/scale-and-structure.md", "thresholds": {}}
    for name, (v, unit, h_src, case, where) in LENGTHS.items():
        item = {"value": round(scaled_length(v, h_src, H), 5), "unit": unit, "ratio_of_H": round(v / h_src, 4),
                "where": where}
        if check:
            item["on_source"] = {"value": v, "H_m": h_src, "case": case}
        out["thresholds"][name] = item
    for name, (v, h_src, fps_src, case, where) in ANGLE_SPEEDS.items():
        item = {"value": round(scaled_angle_speed(v, h_src, fps_src, H, fps), 2), "unit": "deg/frame",
                "where": where}
        if check:
            item["on_source"] = {"value": v, "H_m": h_src, "fps": fps_src, "case": case}
        out["thresholds"][name] = item
    return out


def table(c):
    rows = ["H = %.3f m, %s fps" % (c["H_m"], c["fps"])]
    for name, it in c["thresholds"].items():
        v = it["value"]
        shown = ("%.1f mm" % (v * 1000)) if it["unit"] == "m" else ("%.1f %s" % (v, it["unit"]))
        src = it.get("on_source")
        extra = "" if not src else "   (source: %s %s at H %.2f m)" % (src["case"], src["value"], src["H_m"])
        rows.append("  %-22s %12s%s" % (name, shown, extra))
    return "\n".join(rows)


def keep_existing(new, path):
    """Puts into `new` what the card on disk holds and this script did not write. Returns (card, kept names, old H)."""
    if not os.path.exists(path):
        return new, [], None
    with open(path, encoding="utf-8") as f:
        old = json.load(f)
    kept = []
    for k, v in old.items():
        if k not in new:
            new[k] = v
            kept.append(k)
    for k, v in old.get("thresholds", {}).items():
        if k not in new["thresholds"]:
            new["thresholds"][k] = v
            kept.append("thresholds." + k)
    return new, kept, old.get("H_m")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--H", type=float, required=True, help="character height in metres (withers / hip / body length)")
    ap.add_argument("--fps", type=float, default=24)
    ap.add_argument("--out", help="write the card as JSON (for example <character>/docs/scale_card.json)")
    ap.add_argument("--check", action="store_true", help="also show each value on the animal it came from")
    a = ap.parse_args()
    c = card(a.H, a.fps, a.check)
    print(table(c))
    if a.out:
        c, kept, old_h = keep_existing(c, a.out)
        if kept:
            print("kept from the card on disk:", ", ".join(kept))
            by_hand = [k for k in kept if k.startswith("thresholds.")]
            if by_hand and old_h != a.H:
                print("WARNING: H changed from %s to %s: convert by hand %s" % (old_h, a.H, ", ".join(by_hand)))
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=2, ensure_ascii=False)
        print("written:", a.out)
