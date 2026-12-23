"""Range-of-motion table of a quadruped, from its joint table (method/limits-and-twist.md, section 3). No program needed.

    python range_table.py joints.txt --out range_of_motion.json [--changes changes.json]

Anatomical value = rest + sign x rig value; the rest angles are measured on the joint table. The default rows are the dog
(passive goniometry, Formenton et al. 2019, Front Vet Sci 6:424, Table 2) and deductions marked ESTIMATED. A species row or a mark
of the reference replaces them in --changes: {"L_frontball": {"flexion": [-98.4, null, "reference mark f65, high certainty, +5"]}}
(null keeps the default). check_pose.py reads the table.
"""
import argparse
import json

import numpy as np

DOG = "Formenton et al. 2019, Front Vet Sci 6:424, Table 2 (dog, passive goniometry); ESTIMATED for another species"
COFFIN = (30, 25, "ESTIMATED: how the range splits around the rest is a deduction")      # flexion and extension from the rest, degrees
EST = "ESTIMATED (deduction from dog anatomy)"


def read_joints(text):
    P, tail = {}, 0
    for ln in text.splitlines():
        if not ln.strip() or ln.startswith("#"): continue
        f = [x.strip() for x in ln.split("|")]
        if f[0] == "tail_line": tail = int(f[1]); continue
        P[f[0]] = np.array([float(v) for v in f[2].split()])
    return P, tail


def build(text, changes=None, name="character"):
    P, ntail = read_joints(text); notes = []

    def ang(a, b, c):
        u, v = P[a] - P[b], P[c] - P[b]; return float(np.degrees(np.arccos(u @ v / np.linalg.norm(u) / np.linalg.norm(v))))

    def dorsal(a, b, c):                          # b->c against the extension of a->b in the side view, + = toward the front
        u, v = (P[b] - P[a])[[2, 1]], (P[c] - P[b])[[2, 1]]
        return -float(np.degrees(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v)))

    r = {"L_shoulder": ang("L_scapula", "L_shoulder", "L_elbow"), "L_elbow": ang("L_shoulder", "L_elbow", "L_carpus"),
         "L_carpus": 180 + dorsal("L_elbow", "L_carpus", "L_frontball"), "L_frontball": dorsal("L_carpus", "L_frontball", "L_fronttoe"),
         "L_knee": ang("L_hip", "L_knee", "L_hock"), "L_hock": ang("L_knee", "L_hock", "L_hindball"),
         "L_hindball": dorsal("L_hock", "L_hindball", "L_hindtoe")}
    for k in ("front", "hind"):
        if "L_%scoffin" % k in P: r["L_%scoffin" % k] = dorsal("L_%sball" % k, "L_%scoffin" % k, "L_%stoe" % k)
    fem = P["L_knee"] - P["L_hip"]; pelvis = np.array([0, np.sin(np.radians(30)), np.cos(np.radians(30))])
    r["L_hip"] = float(np.degrees(np.arccos(fem @ pelvis / np.linalg.norm(fem))))
    A = {}

    def mv(label, sign, rest, lo, hi, src):
        return {"name": label, "sign": sign, "rest": round(rest, 1), "min": lo, "max": hi, "source": src}

    def leg(j, parent, label, sign, lo, hi, src, tw=5, dv=5):
        rest = r.get(j, 0.0)
        if rest > hi: hi = round(rest + 5); notes.append("%s: rest %.0f above the source; max = rest + 5" % (j, rest))
        if rest < lo: lo = round(rest - 5); notes.append("%s: rest %.0f below the source; min = rest - 5" % (j, rest))
        A[j] = {"parent": parent, "motions": {"flexion": mv(label, sign, rest, lo, hi, src),
                "twist": mv("twist (+X)", 1, 0, -tw, tw, EST), "deviation": mv("deviation (+Y)", 1, 0, -dv, dv, EST)}}

    def toes(j):                                  # swing: 25 deg plantar of the metapodial line, + 5 (method/quadrupeds.md)
        return round(r[j] - (abs(r[j]) + 30), 1), round(r[j] + 30)

    leg("L_scapula", "chest", "retraction(+)/protraction(-)", 1, -25, 25, EST, 10, 10)
    leg("L_shoulder", "L_scapula", "shoulder angle (flexion -)", -1, 51, 160, DOG, 20, 20)
    leg("L_elbow", "L_shoulder", "elbow angle (extension +)", 1, 50, 174, DOG)
    leg("L_carpus", "L_elbow", "carpal angle, 180 straight (palmar flexion -)", -1, 32, 204, DOG, 5, 10)
    leg("L_frontball", "L_carpus", "MCP dorsiflexion from the metacarpus line (+ dorsal)", -1, *toes("L_frontball"), EST, 5, 10)
    leg("L_hip", "pelvis", "hip angle to the pelvis line (30 deg tilt assumed; extension +)", 1, 58, 180, DOG, 25, 30)
    leg("L_knee", "L_hip", "stifle angle (flexion -)", -1, 58, 172, DOG)
    leg("L_hock", "L_knee", "tarsal angle (extension +)", 1, 40, 188, DOG)
    leg("L_hindball", "L_hock", "MTP dorsiflexion from the metatarsus line (+ dorsal)", -1, *toes("L_hindball"), EST, 5, 10)

    for k in ("front", "hind"):                   # the coffin joint of a hoof
        c = "L_%scoffin" % k
        if c in P: leg(c, "L_%sball" % k, "coffin joint dorsiflexion from the pastern line (+ dorsal)", -1, round(r[c] - COFFIN[0], 1), round(r[c] + COFFIN[1], 1), COFFIN[2])

    def centre(j, parent, fl, side, tw, label="ventral flexion (+) / extension (-)"):
        A[j] = {"parent": parent, "motions": {"flexion": mv(label, 1, 0, fl[0], fl[1], EST),
                "deviation": mv("lateral (+Y)", 1, 0, -side, side, EST), "twist": mv("twist (+X)", 1, 0, -tw, tw, EST)}}
    for j, q in (("spine1", "pelvis"), ("spine2", "spine1"), ("spine3", "spine2"), ("chest", "spine3")): centre(j, q, (-20, 20), 20, 15)
    centre("neck1", "chest", (-40, 40), 40, 20); centre("neck2", "neck1", (-40, 40), 40, 20); centre("head", "neck2", (-45, 45), 35, 30)
    if "jaw" in P: centre("jaw", "head", (-2, 40), 3, 3, "jaw opening (+)")
    q = "pelvis"
    for i in range(ntail): centre("tail%d" % i, q, (-50, 50), 50, 15, "tail raise (+) / lower (-)"); q = "tail%d" % i
    q = "head"
    for e in ("L_ear1", "L_ear2", "L_ear3"):
        if e in P: centre(e, q, (-45, 45), 30, 30, "ear bend toward the front (+)"); q = e
    for j, m in (changes or {}).items():
        for k, (lo, hi, src) in m.items():
            row = A[j]["motions"][k]; row.update({a: v for a, v in (("min", lo), ("max", hi)) if v is not None}, source=src)
    # locks of the FK controls, in the axes of the joint: X twist, Y side, Z bend
    lim = {}
    for j, c in A.items():
        m = c["motions"]; f = m["flexion"]; z = sorted((f[e] - f["rest"]) / f["sign"] for e in ("min", "max"))
        lim[j] = {"X": [m["twist"]["min"], m["twist"]["max"]], "Y": [m["deviation"]["min"], m["deviation"]["max"]], "Z": [round(z[0], 1), round(z[1], 1)]}
    # the IK/FK switch writes Euler X and Y that are not the anatomical twist and side when the paw is folded (measured on a
    # 0.40 m walk: carpus X 38, hock X 5.2, toes Y 10.2); a tight lock would clamp the switched pose. check_pose.py judges the pose.
    for j, X, Y in (("L_carpus", 40, 15), ("L_hock", 15, 15), ("L_frontball", 15, 15), ("L_hindball", 15, 15)): lim[j].update(X=[-X, X], Y=[-Y, Y])
    twice = lambda j: {a: [2 * v for v in lim[j][a]] for a in "XYZ"}
    world = lambda d: {"X": d["Z"], "Y": d["Y"], "Z": d["X"]}
    trunk = {"C_spineMid_ctrl": twice("spine2"), "C_neckRoot_ctrl": lim["neck1"], "C_neckMid_ctrl": lim["neck2"], "C_head_ctrl": lim["head"],
             "C_pelvis_ctrl": world(twice("spine1")), "C_chest_ctrl": world(twice("chest"))}
    rows = [m for c in A.values() for m in c["motions"].values()]
    return {"approved": False, "character": name, "mirror_R": True, "joints": A, "warnings": notes,
            "control_limits": lim, "control_limits_trunk": trunk,
            "source_summary": "%d of %d rows ESTIMATED" % (sum("ESTIMATED" in m["source"] for m in rows), len(rows))}


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("joints"); a.add_argument("--out", required=True); a.add_argument("--changes"); a.add_argument("--name", default="character")
    a = a.parse_args()
    t = build(open(a.joints, encoding="utf-8").read(), json.load(open(a.changes, encoding="utf-8")) if a.changes else None, a.name)
    json.dump(t, open(a.out, "w", encoding="utf-8"), indent=1); print(a.out, t["source_summary"], t["warnings"])
