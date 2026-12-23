"""Does the pose follow the reference marks? (blocking, E5.9)

Rule: `references/method/blocking.md`, E5 item 9. The high-certainty marks are the target of the pose.

    python -I marks_match.py <marks.json> <rig_points.json> [--tol-deg 10] [--cuts cuts.json]

marks.json       the reference marks of the key frames (layouts in `marks_io.py`).
rig_points.json  the rig's joints at each key, projected with the reference camera, in the same layout; the
                 frame of each key is the reference frame it was built from (the key map).
--tol-deg        largest screen-angle difference per segment, starting value 10 deg. A tighter value from the
                 criteria may replace it; a looser one only with the reviewer's own reading of the reference.
--cuts           {"<frame> <leg> <joint>-<joint>": {"row": "<table row>", "source": "<measurement or study>"}}
                 A segment may differ from its mark only where a range-of-motion row cuts it, and only a row
                 from a measurement or a study of this or a close animal: a source that says ESTIMATED does
                 not cut (the row widens to the mark, `method/limits-and-twist.md`, section 3).

Each segment of a leg (consecutive joints, base to tip) is checked where BOTH its ends are high-certainty
marks. Verdicts: PASS, FAIL (off the mark), CUT (allowed by a measured row), and a count of segments not
checked (no high-certainty pair). Exit 1 when any FAIL.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marks_io import load_points, seg_angle, wrap  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("marks")
    ap.add_argument("rig")
    ap.add_argument("--tol-deg", type=float, default=10.0)
    ap.add_argument("--cuts")
    a = ap.parse_args()
    marks, rig = load_points(a.marks), load_points(a.rig)
    cuts = json.load(open(a.cuts, encoding="utf-8")) if a.cuts else {}
    n_pass = n_fail = n_cut = n_skip = 0
    worst = []
    for f in sorted(rig):
        if f not in marks:
            print(f"NO MARKS  frame {f}: the key has no marked reference frame")
            n_fail += 1
            continue
        for leg, rj in rig[f].items():
            mj = marks[f].get(leg, {})
            names = [j for j in mj if j in rj]
            for j0, j1 in zip(names, names[1:]):
                m0, m1 = mj[j0], mj[j1]
                if m0[2] != "high" or m1[2] != "high":
                    n_skip += 1
                    continue
                d = abs(wrap(seg_angle(rj[j0], rj[j1]) - seg_angle(m0, m1)))
                key = f"{f} {leg} {j0}-{j1}"
                if d <= a.tol_deg:
                    n_pass += 1
                    continue
                c = cuts.get(key)
                if c and "ESTIMATED" not in str(c.get("source", "")).upper() and c.get("source"):
                    n_cut += 1
                    print(f"CUT       {key:40s} {d:6.1f} deg  row {c.get('row')} ({c.get('source')})")
                    continue
                n_fail += 1
                worst.append((d, key))
                print(f"FAIL      {key:40s} {d:6.1f} deg off the mark (tolerance {a.tol_deg:g})")
    print(f"segments: {n_pass} PASS, {n_fail} FAIL, {n_cut} CUT by a measured row, "
          f"{n_skip} not checked (no high-certainty pair)")
    if worst:
        print("worst: " + "; ".join(f"{k} {d:.0f}" for d, k in sorted(worst, reverse=True)[:5]))
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
