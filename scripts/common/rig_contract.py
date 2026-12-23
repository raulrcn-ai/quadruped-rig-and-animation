"""Rig contract: what the animation builds on, and whether a new rig version kept it.

Rule: `references/method/sessions-and-autonomy.md`, section 2 (milestone A). Skin, weights and helper joints may change
under the contract; a change in it (a control, a channel, a zero, a rotation order, a limit, a contract joint) needs a
new handoff record version and the keys moved by script.

Does not depend on the program. Dump the rig at milestone A, and every later version, to JSON (in the program, from the
test bench):
    {"rig": "<scene and version>",
     "controls": {"<control>": {"channels": {"<parm>": <zero value>, ...},
                                "rord": "<rotation order>",
                                "limits": {"<parm>": [min, max], ...},
                                "sign": {"<parm>": "<what + does, from the handoff record>", ...}}},   # sign optional
     "joints": {"<joint>": [x, y, z], ...}}          # rest positions in metres; only the joints the controls drive

    python -I rig_contract.py compare <contract_A.json> <rig_vN.json> [--tol-mm 0.01] [--tol 1e-6]
        exit 0: contract kept; exit 1: broken, with the list of changes.
"""
import argparse
import json
import math
import sys


def _num_diff(a, b, tol):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) > tol
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return any(_num_diff(x, y, tol) for x, y in zip(a, b))
    return a != b


def compare(a, b, tol_mm=0.01, tol=1e-6):
    changes = []
    ca, cb = a.get("controls", {}), b.get("controls", {})
    for name in sorted(set(ca) - set(cb)):
        changes.append("control removed: %s" % name)
    for name in sorted(set(cb) - set(ca)):
        changes.append("control added: %s (not a break if nothing old changed; tell the animation)" % name)
    for name in sorted(set(ca) & set(cb)):
        x, y = ca[name], cb[name]
        chx, chy = x.get("channels", {}), y.get("channels", {})
        for p in sorted(set(chx) ^ set(chy)):
            changes.append("%s: channel %s %s" % (name, p, "removed" if p in chx else "added"))
        for p in sorted(set(chx) & set(chy)):
            if _num_diff(chx[p], chy[p], tol):
                changes.append("%s.%s: zero %s -> %s" % (name, p, chx[p], chy[p]))
        if x.get("rord") != y.get("rord"):
            changes.append("%s: rotation order %s -> %s" % (name, x.get("rord"), y.get("rord")))
        lx, ly = x.get("limits", {}), y.get("limits", {})
        for p in sorted(set(lx) | set(ly)):
            if p not in lx or p not in ly or _num_diff(lx[p], ly[p], tol):
                changes.append("%s.%s: limits %s -> %s" % (name, p, lx.get(p), ly.get(p)))
        sx, sy = x.get("sign", {}), y.get("sign", {})
        for p in sorted(set(sx) & set(sy)):
            if sx[p] != sy[p]:
                changes.append("%s.%s: direction '%s' -> '%s'" % (name, p, sx[p], sy[p]))
    ja, jb = a.get("joints", {}), b.get("joints", {})
    for j in sorted(set(ja) - set(jb)):
        changes.append("joint removed: %s" % j)
    for j in sorted(set(ja) & set(jb)):
        d = math.dist(ja[j], jb[j]) * 1000.0
        if d > tol_mm:
            changes.append("joint %s moved %.4f mm" % (j, d))
    return changes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="compare a rig version with the contract of milestone A")
    ap.add_argument("cmd", choices=["compare"])
    ap.add_argument("contract"); ap.add_argument("version")
    ap.add_argument("--tol-mm", type=float, default=0.01)
    ap.add_argument("--tol", type=float, default=1e-6)
    a = ap.parse_args()
    A = json.load(open(a.contract, encoding="utf-8"))
    B = json.load(open(a.version, encoding="utf-8"))
    ch = compare(A, B, a.tol_mm, a.tol)
    breaking = [c for c in ch if not c.startswith("control added")]
    print("contract %s -> %s" % (A.get("rig", a.contract), B.get("rig", a.version)))
    print("\n".join("  " + c for c in ch) if ch else "  no change")
    print("KEPT" if not breaking else "BROKEN: new handoff record version, message each animation session, move the keys by script")
    sys.exit(0 if not breaking else 1)
