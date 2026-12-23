"""Essential controls left still, and the shape of each contact extremity in the swing (blocking, E5.4 and E5.8).

Rules: `references/method/blocking.md`, E3 ("What can never go to later") and E5 items 4 and 8.

    python -I still_controls.py still <keys.json> <essential.json> --effect <effect.json> [--eps-deg 0.5] [--eps-len 0.0005] [--flat-straight]
    python -I still_controls.py shape <angles.json> <events.json> --min-deg <deg> [--min-deg-hind <deg>]

`still`: which essential channels do not move, and whether that is allowed.
  keys.json       the keys read back from the evaluated rig at each key (a clamped value counts as clamped):
                  {"<channel>": [[frame, value], ...]}.
                  Channel names end in _tx/_ty/_tz (length) or _rx/_ry/_rz (degrees).
  essential.json  from the handoff record, written before keying, with EVERY keyable channel of the rig:
                  {"<channel>": {"class": "contact" | "secondary" | "other", "use": "<one word>"}}
                  A channel in the keys and missing here is UNLISTED, which fails: a channel left out is never
                  skipped. The reviewer checks the class against the handoff record (`method/review.md`).
                  use, for contact channels: one of roll, flex, tip, heel, toes, place, tilt, twist, side.
                  use, for secondary channels: one of POLISH_USES (ears, lag, skin, compress, rise), the closed
                  list of what may go to the polish; any other use fails.
  effect.json     measured on the test bench, in the mode this clip uses (IK or FK per part):
                  {"<channel>": <largest joint motion, in mm or degrees, from a unit change of the channel>}.
                  A channel missing here is UNMEASURED, which fails. A channel whose effect is below 0.01 moves
                  nothing in this mode: its keys are not motion (INACTIVE). A contact channel that is INACTIVE
                  fails: in this mode another channel does that job, and that one is the one to list.
                  contact    a channel of a contact extremity (foot, paw, supporting hand) that the handoff record
                             links to a phase of this action;
                  secondary  only what the closed list allows for the polish (`method/blocking.md`, E3): small
                             secondary motions measured in the reference, chain lag over a keyed chain, ears' follow;
                  other      anything else (root, pole, switch, center).
  A channel is still when all its keys are within eps of each other: a key at the rest value counts as no key.
  Verdict per still channel:
    FAIL      contact: there is no written reason that lets it stay still; secondary with a use outside
              POLISH_USES;
    NOT USED  contact, only with --flat-straight (a straight path on flat ground) and use exactly one of
              NOT_USED_FLAT: tilt (onto an edge), side (placement). Twist is never NOT USED: the paw turns
              in the swing of every step (case FOX, second test);
    DEFERRED  secondary with a use in POLISH_USES: goes to the polish list;
    REASON    other: needs a written reason in the proposal.
  Exit 1 when any FAIL.

`shape`: does each contact extremity change shape in the swing?
  angles.json  angle of the extremity joints per frame, read on the skeleton (degrees, one value per joint):
               {"<frame>": {"<joint>": deg, ...}}
  events.json  {"<extremity>": {"toe": "<toe base joint (MCP/MTP)>", "hind": false,
                                "lift-off": f, "mid-swing": f, "touch": f}}
               The event frames come from the handoff tags and the keys (the reviewer checks them).
  Where the reference marks the paw with high certainty, `marks_match.py` (E5.9) holds the shape to the marks;
  this check is the floor for the frames and paws without such marks.
  Pass when, for each extremity, the toe base differs by at least --min-deg (hind: --min-deg-hind) between
  mid-swing and both lift-off and touch. The carpus or hock alone does not pass it: it folds with the leg. The default threshold comes from the swing flexion of the toes in
  `method/quadrupeds.md` ("Toes in stance and swing": 30 deg front, 25 deg hind, case DOG-B): half of it,
  15 and 12.5 deg, a starting value. A value read in the reference may raise it; a lower value needs the
  reviewer's own reading of the reference, and the script prints LOWERED for the reviewer to confirm.
  Exit 1 when any extremity fails.
"""
import argparse
import json
import sys

NOT_USED_FLAT = ("tilt", "side")
POLISH_USES = ("ears", "lag", "skin", "compress", "rise")
MIN_EFFECT = 0.01
DEFAULT_FRONT, DEFAULT_HIND = 15.0, 12.5


def _amp(keys):
    vals = [v for _, v in keys]
    return max(vals) - min(vals) if vals else 0.0


def still(keys_path, ess_path, effect_path, eps_deg, eps_len, flat_straight):
    keys = json.load(open(keys_path, encoding="utf-8"))
    ess = json.load(open(ess_path, encoding="utf-8"))
    eff = json.load(open(effect_path, encoding="utf-8"))
    rows, fail = [], 0
    for ch in sorted(set(keys) - set(ess)):
        rows.append(("UNLISTED", ch, "-", "-", _amp(keys[ch])))
        fail += 1
    for ch, info in sorted(ess.items()):
        cls = info.get("class", "other")
        use = info.get("use", "")
        eps = eps_len if ch.rsplit("_", 1)[-1].startswith("t") else eps_deg
        amp = _amp(keys.get(ch, []))
        if ch not in eff:
            rows.append(("UNMEASURED", ch, cls, use, amp))
            fail += 1
            continue
        if abs(float(eff[ch])) < MIN_EFFECT:
            if cls == "contact":
                rows.append(("FAIL", ch, cls, "INACTIVE in this mode", amp))
                fail += 1
            elif amp > eps:
                rows.append(("INACTIVE", ch, cls, "keys that move nothing", amp))
            continue
        if ch not in keys:
            verdict = "MISSING"
        elif amp > eps:
            continue
        else:
            verdict = None
        if cls == "contact":
            if verdict != "MISSING" and flat_straight and use in NOT_USED_FLAT:
                verdict = "NOT USED"
            else:
                verdict = "FAIL"
                fail += 1
        elif cls == "secondary":
            if use in POLISH_USES:
                verdict = "DEFERRED"
            else:
                verdict = "FAIL"
                use = f"{use} (not in the polish list)"
                fail += 1
        else:
            verdict = verdict or "REASON"
        rows.append((verdict, ch, cls, use, amp))
    for verdict, ch, cls, use, amp in sorted(rows):
        print(f"{verdict:10s} {ch:36s} {cls:9s} {use:24s} amplitude {amp:.4g}")
    print(f"still, inactive, unlisted or unmeasured channels: {len(rows)}; FAIL: {fail}")
    return 1 if fail else 0


def shape(angles_path, events_path, min_front, min_hind):
    ang = json.load(open(angles_path, encoding="utf-8"))
    ev = json.load(open(events_path, encoding="utf-8"))
    bad = 0
    if min_front < DEFAULT_FRONT or min_hind < DEFAULT_HIND:
        print(f"LOWERED threshold ({min_front}/{min_hind} below {DEFAULT_FRONT}/{DEFAULT_HIND}): "
              "valid only with the reviewer's own reading of the reference")
    for ext, e in sorted(ev.items()):
        need = min_hind if e.get("hind") else min_front
        j = e["toe"]
        a = {k: ang[str(e[k])][j] for k in ("lift-off", "mid-swing", "touch")}
        best = min(abs(a["mid-swing"] - a["lift-off"]), abs(a["mid-swing"] - a["touch"]))
        ok = best >= need
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'} {ext:12s} toe base {j}: change at mid-swing {best:.1f} deg (needs {need:.1f})")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("still")
    s.add_argument("keys")
    s.add_argument("essential")
    s.add_argument("--eps-deg", type=float, default=0.5)
    s.add_argument("--eps-len", type=float, default=0.0005, help="in scene units (0.0005 = 0.5 mm in meters)")
    s.add_argument("--effect", required=True, help="effect of each channel on the joints, measured on the bench")
    s.add_argument("--flat-straight", action="store_true")
    h = sub.add_parser("shape")
    h.add_argument("angles")
    h.add_argument("events")
    h.add_argument("--min-deg", type=float, default=DEFAULT_FRONT)
    h.add_argument("--min-deg-hind", type=float, default=DEFAULT_HIND)
    a = ap.parse_args()
    if a.cmd == "still":
        sys.exit(still(a.keys, a.essential, a.effect, a.eps_deg, a.eps_len, a.flat_straight))
    sys.exit(shape(a.angles, a.events, a.min_deg, a.min_deg_hind))


if __name__ == "__main__":
    main()
