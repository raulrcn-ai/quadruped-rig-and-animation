"""Pose checker: body limits, twist distribution, palm and rotation jumps.

Rule (references/method/limits-and-twist.md): every pose goes through here before it is shown or recorded. A pose that
fails is not shown as ready, and a limit never becomes a cost in a fit.

Does not depend on the rig graph: it takes world matrices already evaluated (test bench, sceneinvoke or the SOP skeleton).
Houdini row convention (v' = v · M). Matrix = hou.Matrix4 or a 4x4/3x3 array.

Use (hython or Python with numpy):
    C = runpy.run_path(".../check_pose.py", run_name="lib")
    tab = C["load_table"](".../docs/range_of_motion.json")
    lines = C["check"](W, W_rest, tab)            # W = {joint: world matrix} of the pose; W_rest = rest
    print(C["report"](lines, title="K3"))
    ok = C["passed"](lines)

    # palm from the mesh (deformed hou.Geometry, primitive group of the palm) against the palm from the joint:
    pm = C["palm_mesh"](geo, "palm_L")
    pj = C["palm_joint"](W, tab, "L")
    # jumps between samples (keys, or 1/4 frame after polish):
    print(C["report"](C["continuity"]([W_f1, W_f1_25, ...], W_rest, tab)))
    # recorded Euler channels (name -> [(frame, value)]):
    print(C["report"](C["euler_channels"](channels)))

Table (JSON per character, see references/method/limits-and-twist.md). Optional keys: warning (per motion), axes (per
joint: twist_on_bone = twist along the bone, flexion_toward / deviation_toward = directions), twist_spread (how the twist
is shared among the twist joints; expected and tol replace share_min / share_max), mirror_R (true: R uses the L entries)
and mirrored_R (R-side overrides).
    {"joints": {"L_wrist": {"parent": "L_elbow", "motions": {
         "twist":     {"name": "pronation(-)/supination(+)", "sign": 1, "rest": -80, "min": -90, "max": 90},
         "flexion":   {"name": "flexion(+)/extension(-)",    "sign": 1, "rest": 0,   "min": -70, "max": 80},
         "deviation": {"name": "deviation",                 "sign": 1, "rest": 0,   "min": -30, "max": 20}}},
      ...},
     "twist_spread": [{"total": "L_wrist", "parent": "L_elbow", "parts": ["L_forearmTwist"],
                             "share_min": 0.35, "share_max": 0.65}],
     "palm": {"L": {"joint": "L_wrist", "axis": [0, -1, 0]}, "R": {"joint": "R_wrist", "axis": [0, 1, 0]}}}
    anatomical value = rest + sign · value measured on the rig (degrees). The L and R sides use the same table when R
    is a behaviour mirror (same value = mirrored motion): repeat the entry with the R_ name.
Each result line is a dict with the keys item, value, span (range), ok, note.
"""
import json
import math

import numpy as np


# ---------------------------------------------------------------- matrices
def m3(M):
    """hou.Matrix4/Matrix3 or array -> 3x3 numpy with no scale (rows = axes)."""
    if hasattr(M, "asTupleOfTuples"):
        M = np.array(M.asTupleOfTuples(), float)
    M = np.asarray(M, float)[:3, :3]
    return M / np.linalg.norm(M, axis=1, keepdims=True)


def local_rel(W, W_rest, j, parent):
    """Rotation of the joint relative to rest, in the joint's own frame (what the APEX FK adds to the rest):
    D = (Wj · Wp⁻¹) · (Rj · Rp⁻¹)⁻¹."""
    L = m3(W[j]) @ np.linalg.inv(m3(W[parent])) if parent else m3(W[j])
    L0 = m3(W_rest[j]) @ np.linalg.inv(m3(W_rest[parent])) if parent else m3(W_rest[j])
    return L @ np.linalg.inv(L0)


def quat(R):
    """Quaternion (w, x, y, z) of a rotation in row convention (v' = v · R)."""
    M = R.T  # column
    t = np.trace(M)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(M)))
        if i == 0:
            s = math.sqrt(1.0 + M[0, 0] - M[1, 1] - M[2, 2]) * 2
            q = [(M[2, 1] - M[1, 2]) / s, 0.25 * s, (M[0, 1] + M[1, 0]) / s, (M[0, 2] + M[2, 0]) / s]
        elif i == 1:
            s = math.sqrt(1.0 + M[1, 1] - M[0, 0] - M[2, 2]) * 2
            q = [(M[0, 2] - M[2, 0]) / s, (M[0, 1] + M[1, 0]) / s, 0.25 * s, (M[1, 2] + M[2, 1]) / s]
        else:
            s = math.sqrt(1.0 + M[2, 2] - M[0, 0] - M[1, 1]) * 2
            q = [(M[1, 0] - M[0, 1]) / s, (M[0, 2] + M[2, 0]) / s, (M[1, 2] + M[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def _rotation_axis(a, degrees):
    """Rotation of `degrees` degrees around the unit axis a, row convention (for a = X, the same as hou.buildRotate)."""
    a = np.asarray(a, float) / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = math.radians(degrees)
    return (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K).T


def swing_twist(D, flexion_toward=(0.0, 1.0, 0.0), deviation_toward=(0.0, 0.0, -1.0), twist_axis=(1.0, 0.0, 0.0)):
    """Splits D (rotation relative to rest, in the joint's frame) into twist and bend. Returns degrees: twist,
    flexion, deviation, bend (total bend).
    - The twist comes from the quaternion (2·atan2), never from an Euler, around `twist_axis` (in the joint's local
      space). Default: X (the bone axis). On the wrist, the FOREARM axis (elbow -> wrist), because that is the axis the
      forearm turns around; with the hand's axis (which can sit several degrees off the forearm), turning only the
      forearm created a false bend in the hand.
    - The bend is measured in the frame already turned by the twist (D = S · T, row convention): the wrist bends
      relative to the forearm already supinated or pronated, and the palm turns with it. Measured in the rest axes,
      flexion and deviation swapped places under a large twist (flexion under ~90° of twist came out as deviation).
    - flexion = how far the bone went towards the local direction `flexion_toward` (default +Y: it is the +Z rotation of the
      convention); deviation = towards the direction `deviation_toward` (default −Z: +Y rotation). On the hand, flexion_toward =
      palm normal in the wrist's local space."""
    w, x, y, z = quat(D)
    if w < 0:
        w, x, y, z = -w, -x, -y, -z
    a = np.asarray(twist_axis, float) / np.linalg.norm(twist_axis)
    twist = math.degrees(2 * math.atan2(float(np.array([x, y, z]) @ a), w))
    if twist > 180:
        twist -= 360
    T = _rotation_axis(a, twist)
    d = (D @ T.T)[0]  # where the bone axis went, without the twist (X row of S = D · T⁻¹)
    f = np.asarray(flexion_toward, float)
    g = np.asarray(deviation_toward, float)
    flexion = math.degrees(math.atan2(float(d @ f), d[0]))          # in the bend plane: goes up to ±180
    deviation = math.degrees(math.asin(max(-1.0, min(1.0, float(d @ g)))))  # out of the plane: does not flip to ±180 with the bend
    bend = math.degrees(math.acos(max(-1.0, min(1.0, d[0]))))
    return {"twist": twist, "flexion": flexion, "deviation": deviation, "bend": bend}


# ---------------------------------------------------------------- table and check
def load_table(path_):
    """Reads the table. With "mirror_R": true, each L_ entry gets an R_ copy (parent swapped too); "mirrored_R" swaps
    fields of the R side (e.g. palm axes, which change sign in a behaviour mirror)."""
    tab = json.load(open(path_, encoding="utf-8"))
    if tab.get("mirror_R"):
        art = tab["joints"]
        for j in [k for k in art if k.startswith("L_")]:
            r = json.loads(json.dumps(art[j]))
            if r.get("parent", "").startswith("L_"):
                r["parent"] = "R_" + r["parent"][2:]
            bone = r.get("axes", {}).get("twist_on_bone")
            if bone:
                r["axes"]["twist_on_bone"] = ["R_" + n[2:] if n.startswith("L_") else n for n in bone]
            r.update(tab.get("mirrored_R", {}).get(j, {}))
            art.setdefault("R_" + j[2:], r)
    return tab


def twist_axis_local(W_rest, j, axes):
    """Twist axis in the joint's local space. With "twist_on_bone": [from, to] in the table, the direction from -> to at
    rest (on the wrist: [elbow, wrist], the forearm axis). Without it, the joint's X."""
    bone = axes.get("twist_on_bone")
    if not bone:
        return (1.0, 0.0, 0.0)
    pa = np.array(W_rest[bone[0]].extractTranslates()) if hasattr(W_rest[bone[0]], "extractTranslates") else np.asarray(W_rest[bone[0]])[3, :3]
    pb = np.array(W_rest[bone[1]].extractTranslates()) if hasattr(W_rest[bone[1]], "extractTranslates") else np.asarray(W_rest[bone[1]])[3, :3]
    v = (pb - pa) @ np.linalg.inv(m3(W_rest[j]))
    if v[0] < 0:
        v = -v   # same direction as the joint's X: on the R side (behaviour mirror) X points to the parent
    return v / np.linalg.norm(v)


def _line(item, value, span, ok, note=""):
    return {"item": item, "value": value, "span": span, "ok": ok, "note": note}


def check(W, W_rest, tab, so=None):
    """Anatomical limits per joint + twist distribution. so = list of joints (optional)."""
    lines = []
    for j, cfg in tab["joints"].items():
        if so and j not in so:
            continue
        if j not in W or (cfg.get("parent") and cfg["parent"] not in W):
            lines.append(_line(j, None, None, False, "joint missing in the pose"))
            continue
        ex = cfg.get("axes", {})
        st = swing_twist(local_rel(W, W_rest, j, cfg.get("parent")), ex.get("flexion_toward", (0, 1, 0)),
                         ex.get("deviation_toward", (0, 0, -1)), twist_axis_local(W_rest, j, ex))
        for motion, m in cfg["motions"].items():
            if motion.startswith("_"):
                continue   # comment key in the table
            v =m.get("rest", 0.0) + m.get("sign", 1) * st[motion]
            ok = m["min"] - 0.5 <= v <= m["max"] + 0.5
            note = ""
            if ok and "warning" in m and abs(v) > m["warning"]:
                note = "WARNING: above %g°, only with a reason stated in the proposal" % m["warning"]
            lines.append(_line("%s %s" % (j, m.get("name", motion)), round(v, 1), (m["min"], m["max"]), ok, note))
    for td in tab.get("twist_spread", []):
        ex_t = tab["joints"].get(td["total"], {}).get("axes", {})
        tot = swing_twist(local_rel(W, W_rest, td["total"], td["parent"]),
                          twist_axis=twist_axis_local(W_rest, td["total"], ex_t))["twist"]
        if abs(tot) < 15:
            continue  # little twist: the share says nothing
        for k, part in enumerate(td["parts"]):
            if part not in W:
                lines.append(_line(part, None, None, False, "twist joint missing in the pose: a table from another rig?"))
                continue
            tp = swing_twist(local_rel(W, W_rest, part, td["parent"]))["twist"]
            share = tp / tot
            if "expected" in td:   # one share per joint (ramp: 0; 0.3; 0.6; 0.9)
                span = (td["expected"][k] - td.get("tol", 0.1), td["expected"][k] + td.get("tol", 0.1))
            else:
                span = (td["share_min"], td["share_max"])
            ok = span[0] <= share <= span[1]
            lines.append(_line("%s carries of the twist of %s (%.0f°)" % (part, td["total"], tot), round(share, 2),
                                 tuple(round(v, 2) for v in span), ok,
                                 "" if ok else "the twist is not shared as it should be: it is the rig"))
    return lines


# ---------------------------------------------------------------- palm
def palm_joint(W, tab, side):
    """Palm normal from the joint's local axis (defined in the table and checked against the mesh)."""
    p = tab["palm"][side]
    v = np.asarray(p["axis"], float) @ m3(W[p["joint"]])
    return v / np.linalg.norm(v)


def palm_mesh(geo, group):
    """Mean normal (by area) of the faces of the palm group, on the deformed mesh (hou.Geometry)."""
    normal_sum = np.zeros(3)
    for pr in geo.findPrimGroup(group).prims():
        pts = [np.array(v.point().position()) for v in pr.vertices()]
        for k in range(1, len(pts) - 1):
            normal_sum += np.cross(pts[k] - pts[0], pts[k + 1] - pts[0]) * 0.5
    return normal_sum / np.linalg.norm(normal_sum)


def angle(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return math.degrees(math.acos(max(-1.0, min(1.0, a @ b / np.linalg.norm(a) / np.linalg.norm(b)))))


def check_palm(palm, target, name="palm", limit=35.0):
    """Angle between the palm and the requested direction (face, chest, ground). The requested direction comes from the
    intent of the key."""
    a = angle(palm, target)
    return [_line(name + " against the target", round(a, 1), (0, limit), a <= limit)]


def check_palm_definition(pm, pj, side, limit=25.0):
    """The palm from the joint has to agree with the palm from the mesh; if it does not, the table's definition is wrong."""
    a = angle(pm, pj)
    return [_line("palm %s: joint x mesh" % side, round(a, 1), (0, limit), a <= limit,
                   "" if a <= limit else "palm axis in the table is wrong: stop")]


# ---------------------------------------------------------------- limb mesh
def limb_section(P_rest, P_pose, a_rest, b_rest, a_pose, b_pose, radius, n=8, limit=0.8, name="forearm"):
    """Pinching ("candy wrapper") and bulging along a bone, from the deformed mesh.
    P_rest/P_pose: positions (N×3) of the same points; a/b: start and end of the bone at rest and in the pose; radius:
    maximum distance to the bone at rest for a point to count. For each band along the bone, compares the mean
    distance to the bone (pose / rest). Below `limit` = pinched; above 1/limit = bulged."""
    P_rest, P_pose = np.asarray(P_rest, float), np.asarray(P_pose, float)

    def dist_t(P, a, b):
        ab = np.asarray(b, float) - np.asarray(a, float)
        t = (P - a) @ ab / (ab @ ab)
        near = np.asarray(a, float) + np.outer(t, ab)
        return np.linalg.norm(P - near, axis=1), t

    d0, t0 = dist_t(P_rest, a_rest, b_rest)
    d1, _ = dist_t(P_pose, a_pose, b_pose)
    sel = (t0 >= 0) & (t0 <= 1) & (d0 <= radius) & (d0 > 1e-6)
    lines = []
    for k in range(n):
        m = sel & (t0 >= k / n) & (t0 < (k + 1) / n)
        if m.sum() < 5:
            continue
        r = float(d1[m].mean() / d0[m].mean())
        ok = limit <= r <= 1.0 / limit
        lines.append(_line("%s band %d/%d" % (name, k + 1, n), round(r, 2), (limit, round(1 / limit, 2)), ok,
                             "" if ok else ("pinches: it is the rig (twist/weight)" if r < limit else "bulges: it is the rig")))
    return lines


def twist_skin(P_rest, P_pose, W_rest, W, root, tip, total, radius, n=6, tol=25.0, name="forearm"):
    """How much the skin turns around the bone, band by band, against the ideal ramp (0 at the root, `total` at the tip).
    This is what catches the "candy wrapper": the thin mesh of the limb barely changes radius, but the concentrated
    turn shows. root/tip: joints of the bone (elbow, wrist); total: twist of the tip in degrees, in the
    same direction as the root's X axis (the `swing_twist` of local_rel(tip, root)["twist"]). A band off the ramp by
    more than `tol` = it is the rig."""
    P_rest, P_pose = np.asarray(P_rest, float), np.asarray(P_pose, float)

    def in_bone(P, Wx):
        a = np.array(Wx[root].extractTranslates()) if hasattr(Wx[root], "extractTranslates") else np.asarray(Wx[root])[3, :3]
        b = np.array(Wx[tip].extractTranslates()) if hasattr(Wx[tip], "extractTranslates") else np.asarray(Wx[tip])[3, :3]
        ab = b - a
        t = (P - a) @ ab / (ab @ ab)
        v = (P - a - np.outer(t, ab)) @ np.linalg.inv(m3(Wx[root]))  # in the root's frame: X = bone
        return t, v

    t0, v0 = in_bone(P_rest, W_rest)
    _, v1 = in_bone(P_pose, W)
    d0 = np.linalg.norm(v0[:, 1:], axis=1)
    sel = (t0 >= 0) & (t0 <= 1) & (d0 <= radius) & (d0 > 1e-6)
    ang = np.degrees(np.arctan2(v1[:, 2], v1[:, 1]) - np.arctan2(v0[:, 2], v0[:, 1]))
    ang = (ang + 180) % 360 - 180
    lines = []
    for k in range(n):
        m = sel & (t0 >= k / n) & (t0 < (k + 1) / n)
        if m.sum() < 3:
            continue
        ideal = total * (k + 0.5) / n
        g = float(np.median(ang[m]))
        ok = abs(g - ideal) <= tol
        lines.append(_line("%s: skin turn in band %d/%d" % (name, k + 1, n), round(g, 0), (round(ideal - tol), round(ideal + tol)),
                             ok, "" if ok else "concentrated twist: it is the rig (twist/weight)"))
    return lines


# ---------------------------------------------------------------- jumps
def continuity(Ws, W_rest, tab, step_max=None):
    """Samples in sequence (keys, or 1/4 frame after polish). Flags, per joint of the table:
    - twist that crosses ±180° between samples (the Euler/quaternion jump);
    - rotation between neighbouring samples above step_max degrees (default: 90 between keys; use ~15 for 1/4 frame)."""
    step_max = 90.0 if step_max is None else step_max
    lines = []
    for j, cfg in tab["joints"].items():
        ant = None
        for i, W in enumerate(Ws):
            D = local_rel(W, W_rest, j, cfg.get("parent"))
            st = swing_twist(D)
            if ant is not None:
                rotation = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(D @ ant[0].T) - 1) / 2))))
                jump = abs(st["twist"] - ant[1]["twist"]) > 180 - step_max / 2 and rotation < 180 - 1
                if rotation > step_max or jump:
                    lines.append(_line("%s between sample %d and %d" % (j, i - 1, i), round(rotation, 1), (0, step_max),
                                         False, "twist crossed ±180°" if jump else "large rotation"))
            ant = (D, st)
    if not lines:
        lines.append(_line("continuity", 0, (0, step_max), True))
    return lines


def euler_channels(channels, limit=170.0):
    """channels = {name: [(frame, value), ...]} of rotation. A difference between neighbouring keys above `limit` is
    almost always an equivalent triple (the interpolation goes round the wrong way). Fix it by choosing, when recording,
    the equivalent Euler closest to the previous key (see references/method/limits-and-twist.md)."""
    lines = []
    for name, ks in channels.items():
        ks = sorted(ks)
        for (f0, v0), (f1, v1) in zip(ks, ks[1:]):
            if abs(v1 - v0) > limit:
                lines.append(_line("%s f%g -> f%g" % (name, f0, f1), round(v1 - v0, 1), (-limit, limit), False,
                                     "equivalent Euler: unroll"))
    if not lines:
        lines.append(_line("Euler channels", 0, (-limit, limit), True))
    return lines


def unwrap_euler(previous, current):
    """Chooses, among the equivalent triples of `current` (degrees, XYZ order), the one closest to `previous`:
    (x, y, z) ~ (x+180, 180-y, z+180), plus multiples of 360 on each axis."""
    def near(v, ref):
        return v + 360.0 * round((ref - v) / 360.0)

    a = [near(current[k], previous[k]) for k in range(3)]
    x, y, z = current
    b = [near(x + 180, previous[0]), near(180 - y, previous[1]), near(z + 180, previous[2])]
    da = sum(abs(a[k] - previous[k]) for k in range(3))
    db = sum(abs(b[k] - previous[k]) for k in range(3))
    return a if da <= db else b


# ---------------------------------------------------------------- output
def passed(lines):
    return all(l["ok"] for l in lines)


def report(lines, title=""):
    out = [title] if title else []
    ruins = [l for l in lines if not l["ok"]]
    out.append("FAILED: %d item(s) out" % len(ruins) if ruins else "ok (%d items)" % len(lines))
    for l in ruins + [l for l in lines if l["ok"]]:
        f = "" if l["span"] is None else " range %s" % (l["span"],)
        out.append("  %s %s: %s%s %s" % ("XX" if not l["ok"] else "ok", l["item"], l["value"], f, l["note"]))
    return "\n".join(out)
