"""Stage 7: the polish of a hoofed step cycle. Called by step_keys.py (mode polish).
The motion is first a smooth function of time, then it gets the fewest keys whose cubic follows it:
- marks: light smoothing (second difference) and a periodic cubic spline, so no key of the video stops and starts the paw;
- stance: the holding contact on the floor line at the exact speed, the hoof turn a monotone curve;
- air: the fetlock on the marked path, joined to the stance in place AND speed by an offset that fades out in a few frames
  (over the whole swing it lowered the paw by 8 cm), the hoof flexing past the pastern;
- touch: a hoof that lands stops turning, and the pastern has to take twice the turn of the marks. "touch_lead": [deg, half width, frames before the
  touch] of a leg makes the pastern turn earlier. Centred before the touch (half the half width): centred on it, it does nothing;
- keys: 1, touch, lift, then the frame of the worst error is added until every quarter frame is within tolerance; slopes are the derivative of the
  function (one-sided at touch and lift)."""
import math
import numpy as np
import step_keys as SK
BL, SR = SK.BL, SK.SR


def spline(v, lam):
    """Periodic cubic spline through 18 (N) smoothed samples at frames 1..N."""
    n = len(v); D = -2 * np.eye(n) + np.roll(np.eye(n), 1, 0) + np.roll(np.eye(n), -1, 0); y = np.linalg.solve(np.eye(n) + lam * D.T @ D, np.asarray(v, float))
    M = np.linalg.solve(4 * np.eye(n) + np.roll(np.eye(n), 1, 0) + np.roll(np.eye(n), -1, 0), 6 * (np.roll(y, -1) - 2 * y + np.roll(y, 1)))
    def f(t):
        x = (t - 1) % n; i = int(x); u = x - i; j = (i + 1) % n; return float(y[i] * (1 - u) + y[j] * u + ((1 - u) ** 3 - (1 - u)) * M[i] / 6 + (u ** 3 - u) * M[j] / 6)
    return f


class Smooth(SK.Cycle):
    def __init__(self, arm, C, D, R):
        super().__init__(arm, C, D, R); N = self.N; q = D.get("polish", {}); lam = q.get("smooth", .08); self.S = {}
        for t in C["legs"]:
            r = self.R[t]; s = {k: spline(np.degrees(np.unwrap(np.radians([r[f][k] for f in range(1, N + 1)]))), lam) for k in ("dc", "dq")}
            s["y"], s["z"] = (spline([r[f]["fet"][i] for f in range(1, N + 1)], lam) for i in (0, 1)); self.S[t] = s; L = D["legs"][t]; T, U = L["touch"], L["lift"]
            # soft touch: the hoof stops turning when it lands, so the pastern alone takes the turn of the chord; a lead of the chord spreads it
            if "touch_lead" in L:
                lead, half, early = L["touch_lead"]; base = s["dq"]; s["dq"] = lambda x, b=base, T=L["touch"] - early, n=N, A=lead, w=half: b(x) - (lambda u: A * math.cos(math.pi * u / (2 * w)) ** 2 if abs(u) < w else 0.0)((x - T + n / 2) % n - n / 2)
            hk = L["hoof"]; s["hoof"] = lambda x, a=[h[0] for h in hk], b=[h[1] for h in hk]: BL.curve(a, b, x)
            e = 1e-3; at = lambda x: np.array(self.stance(t, x)[0]["fetp"]); mk = lambda x: np.array([s["y"](x), s["z"](x)]); d0, d1 = at(U) - mk(U), at(T) - mk(T); v0 = (at(U) - at(U - e)) / e - (mk(U + e) - mk(U)) / e; v1 = (at(T + e) - at(T)) / e - (mk(T) - mk(T - e)) / e
            s["join"] = (d0, v0, d1, v1); a, b = self.stance(t, U)[0], self.stance(t, T)[0]; cf = [[0, a["dh"] - a["dp"]]] + [c for c in L["coffin"] if .05 < c[0] < .95] + [[1, b["dh"] - b["dp"]]]; s["coffin"] = lambda x, a=[c[0] for c in cf], b=[c[1] for c in cf]: BL.curve(a, b, x)

            # the toe must leave the floor: the smallest early bump of the path that keeps the tip above a clearance that grows after lift-off
            s["bump"] = 0.0; h = N - (U - T)
            for _ in range(40):
                low = min(self.leg(t, U + u)[1]["loc"][2] - min(D.get("polish", {}).get("clear_m", .012), .006 * u) for u in np.arange(.125, 3, .125))
                if low >= -1e-5: break
                s["bump"] += .002

    def stance(self, t, f):
        s, L = self.S[t], self.D["legs"][t]; m, y = L["stance_mid"]; d = dict(dc=s["dc"](f), dq=s["dq"](f), dh=s["hoof"](f), tip=[y + self.D["speed"] * (f - m), 0.0], stance=True); d["dp"], _ = self.L.pastern(t, d["dq"], d["dh"])
        d["fetp"] = self.L.points(t, d["dc"], d["dp"], d["dh"], d["tip"])["fet"]; return d, self.L.channels(t, d["dc"], d["dp"], d["dh"], d["tip"])

    def leg(self, t, f):
        N, L, s = self.N, self.D["legs"][t], self.S[t]; T, U = L["touch"], L["lift"]; since = (f - T) % N
        if since > N - 1e-7: since = 0.0
        if since <= U - T + 1e-9: d, ch = self.stance(t, T + since)
        else:
            h = N - (U - T); x = (since - (U - T)) / h; d0, v0, d1, v1 = s["join"]; w = min(self.D.get("polish", {}).get("join", 5), h / 2); u, z = x * h / w, (1 - x) * h / w; fade = lambda q, d, v: ((2 * q ** 3 - 3 * q ** 2 + 1) * d + (q ** 3 - 2 * q ** 2 + q) * w * v) if q < 1 else np.zeros(2)
            off = fade(u, d0, v0) + fade(z, d1, -v1) + np.array([0, s.get('bump', 0.0) * 12.2 * x * (1 - x) ** 5 / .82])
            g = T + since; d = dict(dc=s["dc"](g), dq=s["dq"](g), stance=False, fet=(np.array([s["y"](g), s["z"](g)]) + off).tolist()); d["dp"], d["dh"] = self.L.pastern(t, d["dq"], coffin=s["coffin"](x)); ch = self.L.channels(t, d["dc"], d["dp"], d["dh"], fet=d["fet"])
        if "scapula" in L: a, b, c = L["scapula"]; d["scapula"] = a + b * math.cos(2 * math.pi * (f - c) / N)
        return d, ch


def polish(cy0):
    cy = Smooth(cy0.arm, cy0.C, cy0.D, {k: v for k, v in cy0.R.items()}); N = cy.N; q = cy.D.get("polish", {}); tol = {"location": q.get("tol_m", .0015), "rotation_euler": math.radians(q.get("tol_deg", .6))}; wrap = lambda f: (f - 1) % N + 1; e = .02
    grid = [1 + i / 4 for i in range(4 * N)]; memo = {}
    def P(f):
        k = round(f, 5)
        if k not in memo: memo[k] = cy.pose(wrap(k))
        return memo[k]
    groups = {}
    for k in P(1): b = k[0]; groups.setdefault(b.split("_", 1)[1] if b.startswith("IK-") else "scapula" if b.startswith("scapula") else "tail" if b.startswith("tail") else "body", []).append(k)
    out, near = {}, {}
    for g, ks in sorted(groups.items()):
        t, s = g.split(".") if "." in g else (None, None); ev = []
        if t: L = cy.D["legs"][t]; ev = [wrap(L[x] + (N / 2 if s == "R" else 0)) for x in ("touch", "lift")]
        ks = [k for k in ks if max(P(f)[k] for f in grid) - min(P(f)[k] for f in grid) > 1e-9] or ks; fs = sorted({1.0, 1.0 + N / 2, *ev})
        if not ev: fs = sorted({1.0, 4.0, 8.0, 10.0, 13.0, 17.0})
        slope = lambda k, f: tuple((P(f + a)[k] - P(f + b)[k]) / (a - b) for a, b in (((-1e-4, -e), (e, 1e-4)) if any(abs(f - x) < 1e-6 for x in ev) else ((e, -e), (e, -e))))
        if s == "R": fs = sorted(wrap(f + N / 2) for f in near[t])                    # the far side: the same keys half a cycle later
        while s != "R":
            sl = {k: [slope(k, f) for f in fs] for k in ks}; worst = (0, None)
            for f in grid:
                if any(abs(f - x) < 1e-6 for x in fs): continue
                air = q.get("air_tol", 4) if t and not cy.leg(t, wrap(f - (N / 2 if s == "R" else 0)))[0]["stance"] else 1
                err = max(abs(BL.curve(fs, [P(x)[k] for x in fs], f, [a for a, _ in sl[k]], [b for _, b in sl[k]], N) - P(f)[k]) / tol[k[1]] / air for k in ks)
                free = [x for x in (float(math.floor(f)), float(math.ceil(f))) if x <= N and all(abs(x - y) > .45 for y in fs)]
                if err > worst[0] and (err > 1): worst = (err, min(free, key=lambda x: abs(x - f)) if free else None) if free else worst
            if worst[1] is None: break
            fs = sorted(fs + [worst[1]])
        if t: near.setdefault(t, fs)
        sl = {k: [slope(k, f) for f in fs] for k in ks}
        for k in ks: v = [(f, P(f)[k], sl[k][i]) for i, f in enumerate(fs)]; out[k] = v + [(1.0 + N, v[0][1], v[0][2])]
        print("keys", g, [round(f, 1) for f in fs])
    return out
