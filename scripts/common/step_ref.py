"""Targets of a hoofed step cycle from the marks of the video: angles and places per frame, in the world of the rig. No program needed.
    python step_ref.py <character.json> <step.json> <marks.json> <image.json> <out ref.json>
Only DIFFERENCES to the still picture are used (angle of a segment, place of a point), so a mark that sits beside the joint does no harm.
step.json: {"cycle": 18, "speed": m per frame, "ground_px": px the video's floor is below the still picture's, "body_offset": m,
  "legs": {"front": {"marks": [upper, carpus/hock, fetlock, toe], "touch": f, "lift": f (first frame in the air, may be fractional),
     "stance_mid": [frame, y of the tip], "hoof": [[frame, dh], ...] (stance), "coffin": [[fraction of the swing, deg], ...], "phases": {phase: frame},
     "scapula": [mean, amplitude, frame of the largest retraction]}}, "table": ..., "limits": ...}"""
import json, math, sys
import numpy as np
wr = lambda d: (d + 180) % 360 - 180; ang = lambda a, b: math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))


def build(C, S, M, I):
    N, k = S["cycle"], 1 / I["px_per_m"]; out = {}
    for t, L in S["legs"].items():
        s0 = C["legs"][t]["points"]; P = dict(zip(("a", "b", "c", "k"), (s0[1], s0[2], s0[3], s0[5]))); R = {j: np.array(I["rest_px"]["L_" + n]) for j, n in zip("abck", L["marks"])}; F = {}
        for f in range(1, N + 1):
            m = {j: np.array(M[str(f)]["L_%s.%s" % (t, n)][:2]) for j, n in zip("abck", L["marks"])}; at = lambda j: (np.array(P[j][1:]) + (m[j] - R[j] - [0, S["ground_px"]]) * [k, -k]).tolist()
            F[f] = dict(dc=wr(ang(m["b"], m["c"]) - ang(R["b"], R["c"])), dq=wr(ang(m["c"], m["k"]) - ang(R["c"], R["k"])), dr=wr(ang(m["a"], m["b"]) - ang(R["a"], R["b"])), fet=at("c"), tip=at("k"), hock=at("b"))
        out[t] = F
    w, c = ({f: M[str(f)]["spine." + n][1] for f in range(1, N + 1)} for n in ("withers", "croup")); mean = lambda d: sum(d.values()) / N
    dy = abs(M["1"]["spine.croup"][0] - M["1"]["spine.withers"][0]); hd = {f: ang(M[str(f)]["head.poll"], M[str(f)]["head.nose"]) for f in w}
    out["body"] = {f: dict(z=-(w[f] - mean(w) + c[f] - mean(c)) / 2 * k, pitch=math.degrees(math.atan2(-((c[f] - mean(c)) - (w[f] - mean(w))), dy)), head=wr(hd[f] - mean(hd))) for f in w}      # + pitch = croup up
    return out


def lerp(ks, x): return float(np.interp(x, [a for a, _ in ks], [b for _, b in ks]))


def leg_at(S, ref, t, f):
    """What the leg does on frame f (may be fractional: linear between marks): dict for Legs.pastern / Legs.points."""
    L, N = S["legs"][t], S["cycle"]; f = (f - 1) % N + 1; i = int(math.floor(f)); u = f - i; A, B = ref[t][i], ref[t][i % N + 1]
    mix = lambda k: A[k] + u * wr(B[k] - A[k]) if not isinstance(A[k], list) else (np.array(A[k]) * (1 - u) + np.array(B[k]) * u).tolist()
    d = dict(dc=mix("dc"), dq=mix("dq"), curl=wr(mix("dq") - mix("dc"))); since = (f - L["touch"]) % N; long = L["lift"] - L["touch"]
    if since <= long + 1e-9:
        m, y = L["stance_mid"]; d.update(stance=True, dh=lerp(L["hoof"], L["touch"] + since), tip=[y + S["speed"] * (L["touch"] + since - m), 0.0])
    else: x = (since - long) / (N - long); d.update(stance=False, swing=x, coffin=lerp(L["coffin"], x), fet=mix("fet"))
    if "scapula" in L: a, b, c = L["scapula"]; d["scapula"] = a + b * math.cos(2 * math.pi * (f - c) / N)
    return d


if __name__ == "__main__":
    C, S, M, I = (json.load(open(a, encoding="utf-8")) for a in sys.argv[1:5]); r = build(C, S, M, I); json.dump(r, open(sys.argv[5], "w"), indent=0)
    b = r["body"]; print("body z mm", [round(1000 * b[f]["z"]) for f in b]); print("pitch", [round(b[f]["pitch"], 1) for f in b]); print("head", [round(b[f]["head"], 1) for f in b])
