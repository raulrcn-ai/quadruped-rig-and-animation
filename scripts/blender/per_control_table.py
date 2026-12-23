"""Range-of-motion table stored per control (the rig's format) -> the `joints` format of the common checker.

Input format (the rig's, e.g. <character>/docs/range_of_motion.json):
    {"limits": {"L_elbow": {"X": [min, max], "Y": [min, max], "Z": [min, max]}, ...}}
    "limits": control values in degrees, on the Houdini axes (X twists, Y side, Z bends), with no parent and
    no motion name.
Output: {"joints": {bone: {"parent", "motions": {flexion, twist, deviation}}}}, for scripts/common/check_pose.py with the matrices from scripts/blender/checker_matrices.py.

Axis map by role (references/blender/limits-and-twist.md, "Table from another rig or program"):
    flexion = B.X <- H.Z, twist = B.Y <- H.X, deviation = B.Z <- H.Y, with the same sign.
Parent = the bone's parent in the rig. An entry with no bone in the rig comes back in the list `outside` (left out) and is
printed (it never disappears silently).

Use, inside Blender:
    T = runpy.run_path(".../scripts/blender/per_control_table.py", run_name="lib")
    tab, outside = T["convert"](json.load(open(path))["limits"], rig,
                              rename={"shoulder": "upperarm", "elbow": "forearm", "wrist": "hand",
                                        "hip": "thigh", "knee": "shin", "ankle": "foot"},
                              twist_on_bone={})   # {bone: [from, to]} on finger roots that fan out
rename: table name -> bone name.
"""

AXIS = {"flexion": "Z", "twist": "X", "deviation": "Y"}   # motion <- Houdini axis in the table


def bone_name(key, rename, prefix="DEF-"):
    """L_elbow -> DEF-forearm.L; neck1 -> DEF-neck1."""
    if key[:2] in ("L_", "R_"):
        base = key[2:]
        return "%s%s.%s" % (prefix, rename.get(base, base), key[0])
    return prefix + rename.get(key, key)


def convert(limits, rig, rename=None, twist_on_bone=None, prefix="DEF-"):
    rename = rename or {}
    twist_on_bone = twist_on_bone or {}
    art, outside = {}, []
    for key, lim in limits.items():
        name = bone_name(key, rename, prefix)
        b = rig.data.bones.get(name)
        if b is None:
            outside.append(key)
            continue
        cfg = {"parent": b.parent.name if b.parent else None,
               "motions": {motion: {"min": lim[e][0], "max": lim[e][1]} for motion, e in AXIS.items()}}
        if name in twist_on_bone:
            cfg["axes"] = {"twist_on_bone": twist_on_bone[name]}
        art[name] = cfg
    if outside:
        print("WARNING: %d table entries with no bone in the rig (not checked): %s" % (len(outside), ", ".join(outside)))
    return {"joints": art}, outside
