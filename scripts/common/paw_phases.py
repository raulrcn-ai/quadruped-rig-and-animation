"""The 7 phases of a paw in a step: starting poses and the pass/fail of each one. No Houdini, no Blender.

Rule: `references/method/paw-test.md`. Used by `scripts/houdini/paw_phase_test.py` (rig) and by the animation checks.

Every contact extremity goes through the same 7 phases, on the rig before any animation, then in the blocking and in
the polish, so a defect always shows up in the same place:

    touch -> settle -> stance -> heel_up -> tip_off -> mid_swing -> landing

    python -I paw_phases.py            runs the self-test
"""
import math

PHASES = ("touch", "settle", "stance", "heel_up", "tip_off", "mid_swing", "landing")
CONTACT = {"touch": "any", "settle": "all", "stance": "all", "heel_up": "toes", "tip_off": "tips",
           "mid_swing": None, "landing": None}

# Starting poses of a digitigrade paw (case FOX: the approved walk, H = 0.40 m). z = paw ahead of its rest place and
# lift, in units of H; the rest in degrees; "curl" = share of the swing curl of the toes asked in the config.
# A walk with a longer or shorter stride gets its own numbers in the config ("poses").
DIGITIGRADE = {
    "front": {"touch":     dict(z=0.25, heel=0, toes=3),
              "settle":    dict(z=0.12, heel=-5, toes=5),
              "stance":    dict(z=0.0),
              "heel_up":   dict(z=-0.21, ball=15),
              "tip_off":   dict(z=-0.33, ball=26, tip=10),
              "mid_swing": dict(z=0.0, lift=0.11, paw=45, curl=1.0),
              "landing":   dict(z=0.23, lift=0.04, paw=8, curl=0.4)},
    "hind":  {"touch":     dict(z=0.24, heel=-5, toes=5),
              "settle":    dict(z=0.12, heel=-5, toes=5),
              "stance":    dict(z=0.0),
              "heel_up":   dict(z=-0.20, ball=22),
              "tip_off":   dict(z=-0.27, tip=32, toes=10),
              "mid_swing": dict(z=-0.02, lift=0.07, paw=0, curl=1.0),
              "landing":   dict(z=0.22, lift=0.045, paw=-20, curl=0.5)}}


# What changes when the whole sole is on the floor (case RAC, hind foot, H = 0.30 m): merged over the poses above.
PLANTIGRADE = {"hind": {"settle": dict(z=0.12, heel=-3, toes=0), "tip_off": dict(z=-0.27, tip=20, toes=0)}}


# A hoof (case HORSE, trot, H = 1.65 m): the hoof stays flat and still while the metapodial turns over it both ways
# (heel < 0 with the same toes > 0: leaning back at the touch; ball > 0: standing up over the hoof), then it rolls over the toe.
# "sink": with a coffin joint, the pastern goes down that much (deg) under load and the hoof stays flat: toes -sink, hoof +sink.
HOOFED = {
    "front": {"touch":     dict(z=0.20, heel=-20, toes=20),
              "settle":    dict(z=0.10, heel=-10, toes=10, sink=15),
              "stance":    dict(z=0.0, sink=20),
              "heel_up":   dict(z=-0.10, ball=6, sink=-8),
              "tip_off":   dict(z=-0.20, ball=0, tip=18, toes=5),
              "mid_swing": dict(z=0.02, lift=0.12, paw=50, curl=0.6),
              "landing":   dict(z=0.20, lift=0.045, paw=-10, curl=0.65)},
    "hind":  {"touch":     dict(z=0.20, heel=-20, toes=20),
              "settle":    dict(z=0.10, heel=-10, toes=10, sink=15),
              "stance":    dict(z=0.0, sink=20),
              "heel_up":   dict(z=-0.12, ball=8, sink=-8),
              "tip_off":   dict(z=-0.24, tip=17, toes=10),
              "mid_swing": dict(z=0.0, lift=0.09, paw=-25, curl=1.0),
              "landing":   dict(z=0.20, lift=0.045, paw=-32, curl=0.55)}}


def z_shape(turns, rest, phase, hoofed=False):
    """True when the front paw makes a Z (wrist and toes bend opposite ways). A hoof stands with the fetlock already
    dorsiflexed (about 45 deg), so it is judged by the change from rest, and only in the air: under load the fetlock
    sinks while the carpus stays straight."""
    if hoofed and CONTACT[phase]: return False
    a, b = turns if not hoofed else (turns[0], turns[1] - rest[1])      # wrist against the straight line, fetlock against its rest
    return abs(a) > 5 and abs(b) > 5 and (a > 0) != (b > 0)


# Toe curl through the swing, as a share of the paw's largest curl, by fraction of the swing (0 = lift-off, 1 = touch).
# Read from the approved walk of case FOX. Used only where the toes are not marked with high certainty.
SWING_CURL = {"front": ((0, .35), (.11, .66), (.33, .8), (.55, 1), (.78, .84), (.9, .5), (1, .1)),
              "hind": ((0, .25), (.22, .67), (.44, 1), (.67, .8), (.89, .62), (1, .3))}


def swing_curl(kind, s):
    p = SWING_CURL[kind]
    for (a, x), (b, y) in zip(p, p[1:]):
        if s <= b: return x + (y - x) * (max(s, a) - a) / (b - a)
    return p[-1][1]


def sagittal(a, b):
    """Angle of a segment in the side plane, degrees: 0 = forward (+z), -90 = down. Points are (x, y, z), y up."""
    return math.degrees(math.atan2(b[1] - a[1], b[2] - a[2]))


def wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def paw_angles(p):
    """p = [upper, wrist or hock, toe base, toe tip]. Turn at the wrist/hock and at the toe base, + = the tip goes up."""
    s = [sagittal(p[i], p[i + 1]) for i in range(3)]
    return wrap(s[1] - s[0]), wrap(s[2] - s[1])


def judge(phase, kind, m, limits):
    """m = measures of one paw in one phase; returns [(group, item, ok, text)]. The four groups: joints, rig, contact, skin.

    m: curl (deg from rest, + = palmar), curl_target, turns (paw_angles), rest_turns, outside (joints out of the skin),
       table_out (rows out of the range table), clipped {channel: (asked, lock)}, reach_mm,
       heights {region: mm from its rest height}, lowest_mm, flipped_pct, crushed_pct, stretched_pct
    """
    out = []

    def add(group, item, ok, text):
        out.append((group, item, bool(ok), text))
    add("joints", "inside the skin", not m["outside"], ", ".join(m["outside"]) or "all in")
    add("joints", "range table", not m["table_out"], "; ".join(m["table_out"]) or "0 out")
    if m.get("curl_target") is not None:
        d = m["curl"] - m["curl_target"]
        add("joints", "toe curl", abs(d) <= limits["curl_deg"], "%.0f of %.0f deg" % (m["curl"], m["curl_target"]))
    if kind == "front" and phase in ("mid_swing", "landing"):
        t = m["turns"]
        z = z_shape(t, m.get("rest_turns", (0, 0)), phase, m.get("hoofed", False))
        add("joints", "no Z", not z, "wrist %+.0f, toes %+.0f" % t)
    add("rig", "locks", not m["clipped"], "; ".join("%s asked %.0f, lock %.0f" % (k, a, b) for k, (a, b) in m["clipped"].items()) or "free")
    add("rig", "reach", m["reach_mm"] <= limits["gap_mm"], "%.1f mm short" % m["reach_mm"])
    g = limits["gap_mm"]
    rule, h = CONTACT[phase], m["heights"]
    if rule is None:
        add("contact", "clear of the floor", m["lowest_mm"] > -0.3 * g, "lowest %+.1f mm" % m["lowest_mm"])
    else:
        add("contact", "not through the floor", m["lowest_mm"] >= -g, "lowest %+.1f mm" % m["lowest_mm"])
        toes = [v for k, v in h.items() if k.startswith("toe")]
        up = {"any": min(h.values()) > g, "all": max(h.values()) > g, "toes": min(toes) > g, "tips": m["lowest_mm"] > g}[rule]
        add("contact", {"any": "a pad on the floor", "all": "every pad on the floor", "toes": "toes on the floor", "tips": "toe tips on the floor"}[rule],
            not up, " ".join("%s %+.1f" % kv for kv in h.items()))
    add("skin", "flipped faces", m["flipped_pct"] <= limits["flipped_pct"], "%.2f%%" % m["flipped_pct"])
    add("skin", "crushed faces", m["crushed_pct"] <= limits["crushed_pct"], "%.2f%%" % m["crushed_pct"])
    return out


def _test():
    ok = dict(curl=60, curl_target=64, turns=(-30.0, -20.0), outside=[], table_out=[], clipped={}, reach_mm=0.1,
              heights={"pad": 20.0, "toe1": 18.0}, lowest_mm=18.0, flipped_pct=0, crushed_pct=0)
    lim = dict(curl_deg=5, gap_mm=1.8, flipped_pct=0.5, crushed_pct=1.0)
    bad = lambda ph, **k: [i for g, i, o, t in judge(ph, "front", dict(ok, **k), lim) if not o]
    assert bad("mid_swing") == []
    assert bad("mid_swing", curl=31, clipped={"toes": (64, 31)}) == ["toe curl", "locks"]
    assert bad("mid_swing", turns=(30.0, -20.0)) == ["no Z"]
    assert bad("stance", curl_target=None) == ["every pad on the floor"]
    assert bad("stance", curl_target=None, heights={"pad": 0.0, "toe1": 0.5}, lowest_mm=-3) == ["not through the floor"]
    assert abs(sagittal((0, 1, 0), (0, 0, 0)) + 90) < 1e-9
    print("self-test ok")


if __name__ == "__main__":
    _test()
