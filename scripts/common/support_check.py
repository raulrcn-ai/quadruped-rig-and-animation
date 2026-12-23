"""Support check of a still model, before any joint: is it off the floor, tilted, or is it one leg or one paw?

Measure first, in the program, on the mesh at rest (floor at 0). The script only reads the numbers and says which
cause they point to. It does not edit the mesh. Order and what to do in each case:
`references/method/anatomy-and-joints.md`, "Support check".

Use (python -I):
    python support_check.py measures.json --H 0.30 [--tol 0.0014] [--up y]
As a library:
    S = runpy.run_path(".../support_check.py", run_name="lib")
    print(S["report"](S["check"](measures, H=0.30)))

measures.json, in metres:
    {"paws": {"LF": {"sole": [x, y, z], "toe_pads": [x, y, z]}, "RF": {...}, "LH": {...}, "RH": {...}},
     "pairs": [[[x, y, z], [x, y, z]], ...]}
  paws:  for each paw, the LOWEST point of each region that touches the floor in the real animal, and only those (a
         dog's heel, dewclaws and, in most animals, the claws stay out). The anatomy table gives the list, front and
         hind apart. Names free; the first letter L or R is the side.
  pairs: the same feature on the left and on the right, on the trunk and head, never on the legs (eyes, ear bases,
         shoulder blades, hips). They tell a body that leans from legs of different length.

Findings (`cause`): off_floor, leaning_sideways, side_legs, pitch_or_legs, one_leg, paw_twisted. No finding = standing.
"""
import argparse
import json
import math

TOL_RATIO = 0.0025 / 0.55  # `stance_gap` of the scale card (starting value)
LEAN_DEG = 1.0             # least lean of the trunk, in degrees, that counts (starting value)


def _split(p, up):
    """(side, forward, height) of a point. Side = x; the axis left over is forward (its sign does not matter here)."""
    k = "xyz".index(up)
    if k == 0:
        raise ValueError("up must be y or z: x is the side axis")
    return p[0], p[3 - k], p[k]


def _plane(points):
    """Least-squares height = a*side + b*forward + c. Returns (a, b, residuals) or None when the points are in a line."""
    n = len(points)
    mx, mz, mh = (sum(p[i] for p in points) / n for i in range(3))
    sxx = sum((p[0] - mx) ** 2 for p in points)
    szz = sum((p[1] - mz) ** 2 for p in points)
    sxz = sum((p[0] - mx) * (p[1] - mz) for p in points)
    sxh = sum((p[0] - mx) * (p[2] - mh) for p in points)
    szh = sum((p[1] - mz) * (p[2] - mh) for p in points)
    det = sxx * szz - sxz * sxz
    if det <= 1e-6 * max(sxx, szz, 1e-12) ** 2:
        return None
    a, b = (sxh * szz - szh * sxz) / det, (szh * sxx - sxh * sxz) / det
    return a, b, [p[2] - (mh + a * (p[0] - mx) + b * (p[1] - mz)) for p in points]


def trunk_lean(pairs, up="y"):
    """Mean sideways lean of the trunk in degrees (+ = the +x side is higher), or None with no pair."""
    out = []
    for p, q in pairs:
        s1, _, h1 = _split(p, up)
        s2, _, h2 = _split(q, up)
        if s1 < s2:
            s1, h1, s2, h2 = s2, h2, s1, h1
        if s1 - s2 > 1e-9:
            out.append(math.degrees(math.atan2(h1 - h2, s1 - s2)))
    return sum(out) / len(out) if out else None


def check(measures, H, tol=None, up="y"):
    tol = TOL_RATIO * H if tol is None else tol
    paws = {}
    for name, regions in measures["paws"].items():
        if regions:
            paws[name] = {r: _split(p, up) for r, p in regions.items()}
    low = {n: min(r.values(), key=lambda p: p[2]) for n, r in paws.items()}
    lean = trunk_lean(measures.get("pairs", []), up)
    found = []

    def add(cause, text):
        found.append({"cause": cause, "text": text})

    names = sorted(low)
    heights = [low[n][2] for n in names]
    spread = max(heights) - min(heights)
    if spread <= tol:
        mean = sum(heights) / len(heights)
        if abs(mean) > tol:
            add("off_floor", "all the paws are %.1f mm %s the floor: move the whole model" % (
                abs(mean) * 1000, "above" if mean > 0 else "below"))
        if lean is not None and abs(lean) > LEAN_DEG:
            add("side_legs", "the paws are level but the trunk leans %.1f degrees (%s side higher): the legs of one side "
                "are longer, or bent less. Turning the model would lift the paws" % (abs(lean), "+x" if lean > 0 else "-x"))
    else:
        fit = _plane([low[n] for n in names]) if len(names) >= 3 else None
        flat = fit is not None and max(abs(r) for r in fit[2]) <= tol
        if len(names) >= 4 and not flat:
            # Four paws off one plane: the odd one is the paw without which the other three are the most level.
            best = None
            for n in names:
                rest = [low[m] for m in names if m != n]
                f3 = _plane(rest)
                if f3:
                    tilt = math.hypot(f3[0], f3[1])
                    if best is None or tilt < best[0]:
                        s, w, h = low[n]
                        ms, mw, mh = (sum(p[i] for p in rest) / len(rest) for i in range(3))
                        best = (tilt, n, h - (mh + f3[0] * (s - ms) + f3[1] * (w - mw)))
            if best:
                add("one_leg", "%s is %.1f mm %s the floor of the other paws: fix that leg, not the model" % (
                    best[1], abs(best[2]) * 1000, "above" if best[2] > 0 else "below"))
                if best[0] * H > tol:
                    add("recheck", "the other three paws are not level either: fix that leg and measure again")
        else:
            width = max(p[0] for p in low.values()) - min(p[0] for p in low.values())
            length = max(p[1] for p in low.values()) - min(p[1] for p in low.values())
            if fit:
                a, b = fit[0], fit[1]
            else:  # two feet: only sideways can be read
                (s1, _, h1), (s2, _, h2) = low[names[0]], low[names[-1]]
                a, b = ((h1 - h2) / (s1 - s2) if abs(s1 - s2) > 1e-9 else 0.0), 0.0
            roll = math.degrees(math.atan(a))
            if abs(a) * width > tol:
                side = "+x" if a > 0 else "-x"
                if lean is None:
                    add("recheck", "the paws of the %s side are higher (%.1f degrees): measure left/right pairs on the trunk "
                        "to tell a leaning model from short legs" % (side, abs(roll)))
                elif lean * roll > 0 and abs(lean) >= 0.5 * abs(roll):
                    add("leaning_sideways", "the paws of the %s side are higher (%.1f degrees) and the trunk leans the same "
                        "way (%.1f degrees): turn the whole model back" % (side, abs(roll), abs(lean)))
                else:
                    add("side_legs", "the paws of the %s side are higher (%.1f degrees) but the trunk is upright (%.1f "
                        "degrees): the legs of that side are short or bent more" % (side, abs(roll), lean))
            if abs(b) * length > tol:
                add("pitch_or_legs", "one end is higher than the other (%.1f degrees along the body): compare the leg and "
                    "trunk proportions with the real animal. They match: the model is pitched, turn it. They do not: the "
                    "front or the hind legs have the wrong length" % abs(math.degrees(math.atan(b))))
    for n in names:
        base = low[n][2]
        up_regions = {r: p[2] - base for r, p in paws[n].items() if p[2] - base > tol}
        if up_regions:
            add("paw_twisted", "%s touches with one part only; above it: %s. Correct the paw before the rig" % (
                n, ", ".join("%s %.1f mm" % (r, h * 1000) for r, h in sorted(up_regions.items()))))
    return {"tol": tol, "heights_mm": {n: round(low[n][2] * 1000, 2) for n in names},
            "trunk_lean_deg": None if lean is None else round(lean, 2), "findings": found}


def report(result):
    rows = ["tolerance %.1f mm; lowest point of each paw (mm): %s" % (
        result["tol"] * 1000, ", ".join("%s %.1f" % kv for kv in sorted(result["heights_mm"].items())))]
    rows.append("trunk lean: %s" % ("not measured" if result["trunk_lean_deg"] is None else "%.1f degrees" % result["trunk_lean_deg"]))
    order = any(f["cause"] not in ("paw_twisted",) for f in result["findings"])
    for f in result["findings"]:
        rows.append("- %s: %s" % (f["cause"], f["text"]))
    if not result["findings"]:
        rows.append("standing: every part that should touch is on the floor")
    elif order and any(f["cause"] == "paw_twisted" for f in result["findings"]):
        rows.append("fix the model or the leg first and measure again: a tilted model also twists the reading of the paws")
    return "\n".join(rows)


def _test():
    H = 0.30
    base = {"LF": (0.04, 0.10), "RF": (-0.04, 0.10), "LH": (0.04, -0.10), "RH": (-0.04, -0.10)}

    def model(roll=0.0, pitch=0.0, rise=0.0, leg=None, toes=None, trunk_roll=None):
        def turn(p, r, t):
            x, y, z = p
            r, t = math.radians(r), math.radians(t)
            x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
            y, z = y * math.cos(t) + z * math.sin(t), -y * math.sin(t) + z * math.cos(t)
            return [x, y + rise, z]
        paws = {}
        for n, (x, z) in base.items():
            h = leg[1] if leg and n in leg[0] else 0.0
            paws[n] = {"sole": turn((x, h, z), roll, pitch),
                       "toe_pads": turn((x, h + (toes[1] if toes and n in toes[0] else 0.0), z + 0.003), roll, pitch)}
        tr = roll if trunk_roll is None else trunk_roll
        return {"paws": paws, "pairs": [[turn((s, 0.2, z), tr, pitch), turn((-s, 0.2, z), tr, pitch)]
                                         for s, z in ((0.03, 0.12), (0.04, -0.08))]}
    cases = [
        ("standing", model(), []),
        ("whole model 5 mm up", model(rise=0.005), ["off_floor"]),
        ("leaning 4 degrees", model(roll=4), ["leaning_sideways"]),
        ("left legs short", model(leg=(("LF", "LH"), 0.006)), ["side_legs"]),
        ("pitched 3 degrees", model(pitch=3), ["pitch_or_legs"]),
        ("front legs short", model(leg=(("LF", "RF"), 0.008)), ["pitch_or_legs"]),
        ("one leg 6 mm up", model(leg=(("RH",), 0.006)), ["one_leg"]),
        ("hind toes 4.5 mm up", model(toes=(("LH", "RH"), 0.0045)), ["paw_twisted"]),
        ("leaning, lifted and toes up", model(roll=4, rise=0.01, toes=(("LH", "RH"), 0.0045)), ["leaning_sideways", "paw_twisted"]),
        ("trunk leans, paws level", model(trunk_roll=3), ["side_legs"]),
    ]
    bad = 0
    for label, m, expect in cases:
        got = sorted({f["cause"] for f in check(m, H)["findings"]})
        ok = got == sorted(expect)
        bad += not ok
        print("%-30s %s" % (label, "ok" if ok else "FAILED: %s, expected %s" % (got, expect)))
        zup = {"paws": {n: {r: [p[0], -p[2], p[1]] for r, p in rs.items()} for n, rs in m["paws"].items()},
               "pairs": [[[p[0], -p[2], p[1]] for p in pair] for pair in m["pairs"]]}
        if sorted({f["cause"] for f in check(zup, H, up="z")["findings"]}) != got:
            bad += 1
            print("   FAILED: z-up gives another answer")
    biped = {"paws": {"L": {"heel": [0.1, 0.0, 0], "ball": [0.1, 0.0, 0.15]}, "R": {"heel": [-0.1, 0.03, 0], "ball": [-0.1, 0.03, 0.15]}},
             "pairs": [[[0.2, 1.4, 0], [-0.2, 1.4, 0]]]}
    got = [f["cause"] for f in check(biped, 0.9)["findings"]]
    bad += got != ["side_legs"]
    print("%-30s %s" % ("biped, right leg short", "ok" if got == ["side_legs"] else "FAILED: %s" % got))
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("measures", nargs="?", help="JSON with paws and pairs; with no file, runs the self-test")
    ap.add_argument("--H", type=float, help="character height in metres (scale card)")
    ap.add_argument("--tol", type=float, help="metres; default: the scale card's stance_gap (0.0045 x H)")
    ap.add_argument("--up", default="y", choices=["y", "z"], help="y in Houdini, z in Blender")
    a = ap.parse_args()
    if not a.measures:
        raise SystemExit(1 if _test() else 0)
    if not a.H:
        ap.error("--H is required with a measures file")
    with open(a.measures, encoding="utf-8") as f:
        result = check(json.load(f), a.H, a.tol, a.up)
    print(report(result))
    raise SystemExit(1 if result["findings"] else 0)
