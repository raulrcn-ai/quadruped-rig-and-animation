"""Paw without a Z: the forearm (or shin), the metapodial and the toes bend in one direction (blocking, E5.10).

Rule: `references/method/quadrupeds.md`, "Paw without a Z", and `references/method/blocking.md`, E5 item 10.

    python -I paw_chain.py <points.json> --chain <leg>=<j0>,<j1>,<j2>,<j3> [--chain ...] [--tol-deg 5] [--ref marks.json]

points.json  joints on screen per frame, side view (layouts in `marks_io.py`): the rig projected with a side
             camera, at every key in the blocking and every 1/4 frame from the polish on.
--chain      four joints from the elbow to the toe tip, e.g. L_front=elbow,carpus,frontball,toe_tip.
             Front legs only: in the hind leg the hock bends against the toes by anatomy (the fox reference
             shows it in every push-off), so the hind paw is held to its marks by `marks_match.py`.
             Checked on the fox reference (124 frames): no Z in the front paws with high-certainty marks.
--tol-deg    a turn smaller than this counts as straight (starting value 5 deg).
--ref        the reference marks (same layout). A frame where the high-certainty marks show the same Z is
             reported as AS REFERENCE and passes; any other Z fails.

At each frame, the turn from forearm to metapodial and the turn from metapodial to toes must have the same
sign (or one of them be straight). Opposite turns are a Z. Exit 1 when any FAIL.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marks_io import load_points, seg_angle, wrap  # noqa: E402


def turns(p, chain):
    if not all(j in p for j in chain):
        return None
    a = [seg_angle(p[chain[i]], p[chain[i + 1]]) for i in range(3)]
    return wrap(a[1] - a[0]), wrap(a[2] - a[1]), all(p[j][2] == "high" for j in chain)


def is_z(t1, t2, tol):
    return abs(t1) > tol and abs(t2) > tol and (t1 > 0) != (t2 > 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("points")
    ap.add_argument("--chain", action="append", required=True)
    ap.add_argument("--tol-deg", type=float, default=5.0)
    ap.add_argument("--ref")
    a = ap.parse_args()
    pts = load_points(a.points)
    ref = load_points(a.ref) if a.ref else {}
    chains = {}
    for c in a.chain:
        leg, js = c.split("=", 1)
        chains[leg] = js.split(",")
        if len(chains[leg]) != 4:
            sys.exit(f"--chain {c}: needs four joints")
    bad = checked = 0
    for f in sorted(pts):
        for leg, ch in chains.items():
            t = turns(pts[f].get(leg, {}), ch)
            if t is None:
                continue
            checked += 1
            if not is_z(t[0], t[1], a.tol_deg):
                continue
            r = turns(ref.get(f, {}).get(leg, {}), ch) if ref else None
            if r and r[2] and is_z(r[0], r[1], a.tol_deg):
                print(f"AS REFERENCE frame {f} {leg}: turns {t[0]:+.0f}/{t[1]:+.0f}, marks {r[0]:+.0f}/{r[1]:+.0f}")
                continue
            bad += 1
            print(f"FAIL frame {f} {leg}: Z, turns {t[0]:+.0f} then {t[1]:+.0f} deg")
    print(f"paw chains checked: {checked}; Z: {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
