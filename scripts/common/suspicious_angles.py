"""Flags suspicious bends in joint chains (V, Z, W). Default rule: distrust every very closed angle and give it a
second review before showing the pose.

Does not depend on Houdini: it takes world positions already evaluated (test bench, sceneinvoke or skeleton geometry).

Use:
    A = runpy.run_path(".../suspicious_angles.py", run_name="lib")
    chains = {"arm_L": ["L_shoulder", "L_elbow", "L_wrist", "L_knuckle", "L_fingertip"],
               "spine":  ["pelvis", "spine1", "spine2", "chest", "neck1", "head"],
               "tail":    ["tail0", "tail1", ..., "tail15"]}
    found = A["suspects"](positions, chains, planned={("arm_L", "L_elbow")})
    print(A["report"](found))
positions = {joint: (x, y, z)}; chains = {chain name: [joints]}. `planned` = bends
planned in the proposal (elbow bent in a crouch, etc.): they stay in the list, marked as "planned", because
they also go through the second review. Each finding is a dict with the keys
chain, joint, kind, degrees, planned.

What counts as suspicious (starting points, not law; the criterion is to distrust):
  - V: a bend at one joint above V_LIM degrees (0 = bone continuing straight from the previous one);
  - Z/W: two joints in a row bending to opposite sides, each above Z_LIM degrees (zigzag);
  - extremity: the last joint of the chain (wrist, ankle, tail tip) above TIP_LIM degrees.

Body already bent at rest (quadruped leg: shoulder ~80, elbow ~70, knee ~75, hock ~105 degrees): pass `rest`
(rest positions, same joints). Then each bend is read against its own rest value and only what is NEW shows:
  - V: the bend grew more than V_DELTA degrees over rest;
  - extremity: grew more than TIP_DELTA over rest;
  - Z/W: a zigzag that the rest pose does not have, or one the rest has that grew more than Z_DELTA at both joints.
    found = A["suspects"](positions, chains, rest=rest_positions)
Without `rest` the absolute limits above are used (fine for a straight-limbed rest: T pose, A pose, tentacle).

Bent to the WRONG SIDE (needs `rest`): an elbow or a knee that passes straight and folds backwards has the same
angle as a good one, so the angle alone never shows it. The rest bend axis is carried along with the upper bone; when
the posed bend points to the opposite side, the finding is "inverted".
  - checked on every joint bent at least INV_REST_MIN degrees at rest, except the last one of the chain (toes and ball
    legitimately bend both ways); pass `hinges={"L_elbow", "L_knee"}` to check only those, the last one too;
  - a joint straight at rest has no side to compare with: use the ROM table (`check_pose.py`);
  - if the whole character turned in the world, pass `trunk=("pelvis", "chest", "L_hip")`: three joints of the trunk,
    not in a line, present in both dicts. The turn of the trunk is taken out first;
  - it works on positions, so a limb twisted more than ~60 degrees around its own upper bone is not judged.
"""
import math

V_LIM = 70.0
Z_LIM = 25.0
TIP_LIM = 25.0
V_DELTA = 35.0
Z_DELTA = 15.0
TIP_DELTA = 20.0
INV_REST_MIN = 15.0   # least bend at rest for the side of the bend to be known
INV_MIN = 10.0        # least posed bend, so that a nearly straight joint does not count
INV_COS = -0.5        # posed axis against the carried rest axis: -1 = exactly the opposite side


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def folds(positions, chain):
    """[(joint, degrees, bend_axis)] for each inner joint of the chain."""
    pts = [positions[j] for j in chain]
    out = []
    for i in range(1, len(pts) - 1):
        a, b = _norm(_sub(pts[i], pts[i - 1])), _norm(_sub(pts[i + 1], pts[i]))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b)))))
        out.append((chain[i], ang, _norm(_cross(a, b))))
    return out


def _frame(p, trunk):
    """Orthonormal frame (3 rows) from three trunk joints."""
    a, b, c = (p[j] for j in trunk)
    x = _norm(_sub(b, a))
    z = _norm(_cross(x, _sub(c, a)))
    if _dot(z, z) < 0.5:
        raise ValueError("trunk: the three joints are in a line: %s" % (trunk,))
    return (x, _cross(z, x), z)


def _carry(v, rest_frame, pose_frame):
    """Vector v, fixed to the trunk, from the rest pose to the posed one."""
    k = [_dot(v, r) for r in rest_frame]
    return tuple(sum(k[i] * pose_frame[i][n] for i in range(3)) for n in range(3))


def _swing(v, a, b):
    """v rotated by the smallest rotation that takes unit a to unit b. None when a and b are opposite."""
    c = _dot(a, b)
    if c < -0.999:
        return None
    w = _cross(a, b)
    wv = _cross(w, v)
    wwv = _cross(w, wv)
    return tuple(v[i] + wv[i] + wwv[i] / (1.0 + c) for i in range(3))


def flipped(positions, chain, rest, hinges=None, trunk=None):
    """[(joint, posed degrees, rest degrees)] of the joints bent to the side opposite to the rest bend."""
    d, r = folds(positions, chain), folds(rest, chain)
    fr = (_frame(rest, trunk), _frame(positions, trunk)) if trunk else None
    out = []
    for k in range(len(d)):
        joint, ang, axis = d[k]
        _, base, axis_rest = r[k]
        if hinges is not None:
            if joint not in hinges:
                continue
        elif k == len(d) - 1:
            continue
        if base < INV_REST_MIN or ang < INV_MIN:
            continue
        bone_rest = _norm(_sub(rest[chain[k + 1]], rest[chain[k]]))
        bone = _norm(_sub(positions[chain[k + 1]], positions[chain[k]]))
        if fr:
            bone_rest, axis_rest = _carry(bone_rest, *fr), _carry(axis_rest, *fr)
        expected = _swing(axis_rest, bone_rest, bone)
        if expected is not None and _dot(expected, axis) < INV_COS:
            out.append((joint, ang, base))
    return out


def suspects(positions, chains, planned=(), v_lim=V_LIM, z_lim=Z_LIM, tip_lim=TIP_LIM, rest=None,
              v_delta=V_DELTA, z_delta=Z_DELTA, tip_delta=TIP_DELTA, hinges=None, trunk=None):
    """List of dicts {chain, joint, kind, degrees, planned}; with `rest`, also `rest_degrees` and the
    type "inverted" (bent to the wrong side). `hinges` and `trunk`: see the header."""
    planned = set(planned)
    found = []
    for name, chain in chains.items():
        d = folds(positions, chain)
        r = folds(rest, chain) if rest is not None else None
        for k, (joint, ang, axis) in enumerate(d):
            tip = k == len(d) - 1
            base = r[k][1] if r else 0.0
            if r:
                is_v = ang - base > v_delta
                is_tip = tip and ang - base > tip_delta
            else:
                is_v = ang > v_lim
                is_tip = tip and ang > tip_lim
            if is_v or is_tip:
                item = {"chain": name, "joint": joint, "kind": "extremity" if is_tip and not is_v else "V",
                        "degrees": round(ang, 1), "planned": (name, joint) in planned}
                if r:
                    item["rest_degrees"] = round(base, 1)
                found.append(item)
            if k + 1 < len(d):
                j2, ang2, axis2 = d[k + 1]
                if not (ang > z_lim and ang2 > z_lim and _dot(axis, axis2) < 0):
                    continue
                if r:
                    rb1, rb2 = r[k][1], r[k + 1][1]
                    zig_at_rest = rb1 > z_lim and rb2 > z_lim and _dot(r[k][2], r[k + 1][2]) < 0
                    if zig_at_rest and not (ang - rb1 > z_delta and ang2 - rb2 > z_delta):
                        continue
                item = {"chain": name, "joint": "%s+%s" % (joint, j2), "kind": "Z/W",
                        "degrees": (round(ang, 1), round(ang2, 1)),
                        "planned": (name, joint) in planned and (name, j2) in planned}
                if r:
                    item["rest_degrees"] = (round(r[k][1], 1), round(r[k + 1][1], 1))
                found.append(item)
        if rest is not None:
            for joint, ang, base in flipped(positions, chain, rest, hinges, trunk):
                found.append({"chain": name, "joint": joint, "kind": "inverted", "degrees": round(ang, 1),
                                "rest_degrees": round(base, 1), "planned": (name, joint) in planned})
    return found


def report(found, frame=None):
    if not found:
        return "no suspicious bend" + ("" if frame is None else " (f%s)" % frame)
    lines = []
    for a in found:
        lines.append("%s%-12s %-28s %-11s %s%s" % ("" if frame is None else "f%-5s " % frame, a["chain"], a["joint"],
                                                 a["kind"], a["degrees"], ("  rest %s" % (a["rest_degrees"],)) if "rest_degrees" in a else "")
                      + ("  (planned: review anyway)" if a["planned"] else ""))
    return "\n".join(lines)


if __name__ == "__main__":
    # test: straight arm, elbow in V, fingers in Z
    P = {"o": (0, 0, 0), "c": (1, 0, 0), "p": (1.2, 0.9, 0), "n": (1.5, 1.0, 0), "t": (1.6, 1.3, 0)}
    print(report(suspects(P, {"arm": ["o", "c", "p", "n", "t"]})))
    R = {"a": (0, 0, 0), "b": (1, 0, 0), "c": (2, 0.1, 0), "d": (3, 0.1, 0)}
    print(report(suspects(R, {"straight": ["a", "b", "c", "d"]})))
    # quadruped leg bent at rest (zigzag shoulder/elbow): absolute limits flag it; against rest, only what is new
    def _leg(e):  # e = extra elbow bend in degrees
        import math as m
        a = m.radians(-60 + e)
        return {"s": (0, 0, 0), "sh": (0.1, -0.1, 0), "el": (0.05, -0.2, 0),
                "ca": (0.05 + 0.1 * m.cos(a), -0.2 + 0.1 * m.sin(a), 0)}
    rest, legs = _leg(0), {"leg": ["s", "sh", "el", "ca"]}
    print("absolute, rest pose :", report(suspects(rest, legs)))
    print("against rest, rest  :", report(suspects(rest, legs, rest=rest)))
    print("against rest, +15   :", report(suspects(_leg(15), legs, rest=rest)))
    print("against rest, +45   :", report(suspects(_leg(45), legs, rest=rest)))

    # elbow bent 70 degrees at rest, then straight and folded to the wrong side
    def _arm(g, yaw=0.0, swing=0.0):
        a, s, y = (math.radians(v) for v in (g, swing, yaw))
        pts = {"pelvis": (0, 2, -1), "chest": (0, 2, 0), "hip": (0.3, 1.8, -1), "sh": (0, 2, 0)}
        up = (0, -math.cos(s), math.sin(s))
        fo = (0, -math.cos(s + a), math.sin(s + a))
        pts["el"] = tuple(pts["sh"][i] + up[i] for i in range(3))
        pts["ca"] = tuple(pts["el"][i] + fo[i] for i in range(3))
        pts["ball"] = tuple(pts["ca"][i] + fo[i] for i in range(3))
        return {k: (p[0] * math.cos(y) + p[2] * math.sin(y), p[1], -p[0] * math.sin(y) + p[2] * math.cos(y))
                for k, p in pts.items()}
    rest, arm = _arm(70), {"arm": ["sh", "el", "ca", "ball"]}
    T = ("pelvis", "chest", "hip")
    for label, pose, expect in (("rest", _arm(70), 0), ("straight", _arm(0), 0), ("good bend, swung -60", _arm(90, 0, -60), 0),
                                ("good bend, turned 180", _arm(70, 180), 0), ("wrong side 40", _arm(-40), 1),
                                ("wrong side 70", _arm(-70), 1), ("wrong side 40, turned 180, swung 50", _arm(-40, 180, 50), 1)):
        f = [a for a in suspects(pose, arm, rest=rest, trunk=T) if a["kind"] == "inverted"]
        print("inverted, %-36s %s" % (label, "ok" if len(f) == expect else "FAILED: %s" % f))
