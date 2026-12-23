"""Read joint points on screen, from the reference marks or from the rig projected with the same camera.

Used by `marks_match.py` and `paw_chain.py`. Two layouts are accepted:

1. list per frame:  {"frames_marks": [{"frame": f, "legs": {"<leg>": {"<joint>": {"x": u, "y": v, "cert": c}}}}]}
2. flat per frame:  {"<frame>": {"<leg>.<joint>": [u, v, certainty, ...]}}

Certainty is "high", "medium" or "low"; a rig point has none and counts as "high".
Points come back as {frame(int): {leg: {joint: (u, v, cert)}}}, joints in file order (base to tip).
"""
import json
import math


def load_points(path):
    d = json.load(open(path, encoding="utf-8"))
    out = {}
    if isinstance(d, dict) and "frames_marks" in d:
        for m in d["frames_marks"]:
            legs = {}
            for leg, e in (m.get("legs") or {}).items():
                legs[leg] = {j: (v["x"], v.get("y", v.get("y_skin")), v.get("cert", "high"))
                             for j, v in e.items() if v}
            out[int(m["frame"])] = legs
        return out
    for f, pts in d.items():
        if not isinstance(pts, dict):
            continue
        legs = {}
        for name, v in pts.items():
            if "." not in name or not isinstance(v, (list, tuple)) or len(v) < 2:
                continue
            leg, joint = name.split(".", 1)
            cert = v[2] if len(v) > 2 and isinstance(v[2], str) else "high"
            legs.setdefault(leg, {})[joint] = (float(v[0]), float(v[1]), cert)
        try:
            out[int(float(f))] = legs
        except ValueError:
            continue
    return out


def seg_angle(a, b):
    """Screen angle of the segment a -> b, degrees, y down."""
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def wrap(d):
    return (d + 180.0) % 360.0 - 180.0
