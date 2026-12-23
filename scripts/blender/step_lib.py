"""A hoofed leg posed from the angles of the reference, in closed form, on a rig of rig_lib.leg_rows (5 bones). Side plane only (Y, Z).
Used by paw_test.py, step_keys.py, clip_check.py and dump_motion.py. Angles in degrees, turn about +X: + = the toe goes down, the heel up.

    L = Legs(arm, config);  ch = L.channels("front", dc=, dp=, dh=, tip=(y, z) | fet=(y, z));  L.apply("front", "L", ch)
dc, dp, dh = turn of the cannon, pastern and hoof from the rest pose, in the world.  dh < 0 turns on the heel, dh > 0 on the toe tip:
one continuous request, so no pivot has to unwind while another one turns, and the paw control itself never rotates.
tip = where the holding contact is (toe tip, or its place when the hoof is on the heel); fet = where the fetlock is (paw in the air)."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); import paw_phases as PP
rot = lambda d, v: np.array([math.cos(math.radians(d)) * v[0] - math.sin(math.radians(d)) * v[1], math.sin(math.radians(d)) * v[0] + math.cos(math.radians(d)) * v[1]])
wrap = lambda d: (d + 180) % 360 - 180
ang = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


class Legs:
    def __init__(self, arm, C):
        self.arm, self.C = arm, C; self.P = {}; self.heel = {}
        for t, L in C["legs"].items(): self.P[t] = [np.array(p[1:], float) for p in L["points"]]; self.heel[t] = np.array(L["heel"][1:], float)

    def chord(self, t, dp, dh):
        """Turn of the line fetlock -> tip for a pastern and a hoof turn."""
        F, K, T = self.P[t][3:6]; v = rot(dp, K - F) + rot(dh, T - K); return wrap(math.degrees(math.atan2(v[1], v[0])) - ang(F, T))

    def pastern(self, t, dq, dh=None, coffin=None):
        """(dp, dh) that give the chord turn dq, with the hoof fixed at dh or flexed `coffin` degrees past the pastern."""
        lo, hi = dq - 90, dq + 90; f = (lambda dp: self.chord(t, dp, dh if dh is not None else dp + coffin) - dq)
        for _ in range(60):
            m = (lo + hi) / 2
            if wrap(f(m)) > 0: hi = m
            else: lo = m
        return m, (dh if dh is not None else m + coffin)

    def points(self, t, dc, dp, dh, tip=None, fet=None):
        """Hock/carpus, fetlock, coffin, tip and the location of the paw control (y, z), all in the side plane."""
        K, F, N, T = self.P[t][2:6]; piv = self.heel[t] if dh < 0 else T; a = rot(dh, N - piv); b = rot(dp, F - N); loc = np.zeros(2)
        loc = np.asarray(tip, float) - T if tip is not None else np.asarray(fet, float) - (piv + a + b)
        cof = piv + loc + a; f = cof + b; return dict(hock=f + rot(dc, K - F), fet=f, coffin=cof, tip=cof + rot(dh, T - N), loc=loc)

    def channels(self, t, dc, dp, dh, tip=None, fet=None):
        l = self.points(t, dc, dp, dh, tip, fet)["loc"]
        return {"loc": (0.0, float(l[0]), float(l[1])), "heel": min(dh, 0.0), "tip": max(dh, 0.0), "pastern": dp - dh, "ball": dc - dp}

    def apply(self, t, s, ch):
        """Writes the channels; returns {channel: (asked, lock)} of what a limit cuts."""
        N = lambda k: "%s_%s.%s" % (k, t, s); p = self.arm.pose.bones; p[N("IK-paw")].location = ch["loc"]; cut = {}
        for c in ("heel", "tip", "pastern", "ball"):
            p[N("IK-" + c)].rotation_euler.x = math.radians(ch[c]); l = self.C.get("limits", {}).get("IK-%s_%s" % (c, t))
            if l and l[0] and not l[0][0] - .01 <= ch[c] <= l[0][1] + .01: cut[c] = (ch[c], l[0][0] if ch[c] < l[0][0] else l[0][1])
        return cut

    # ---------------------------------------------------------------- measures of the posed rig
    def joints(self, t, s):
        m = self.arm.pose.bones; b = ["%s.%s" % (n, s) for n in self.C["legs"][t]["bones"]]; return [m[n].head.copy() for n in b] + [m[b[-1]].tail.copy()]

    def missed(self, t, s):
        """mm the hock or carpus falls short of where the paw controls put it (out of reach)."""
        m = self.arm.pose.bones; b = self.arm.data.bones; q, r = "MCH-meta_%s.%s" % (t, s), "IK-ball_%s.%s" % (t, s)
        return 1000 * (m[q].head - m[r].matrix @ b[r].matrix_local.inverted() @ b[q].head_local).length

    def reach(self, t, s):
        J = self.joints(t, s); return (J[2] - J[0]).length / ((J[1] - J[0]).length + (J[2] - J[1]).length)

    def angles(self, t, s):
        """Anatomical angles of the pose: inner angle of joints 1 and 2 (elbow/stifle, carpus/hock: 180 = straight; carpus > 180 = over-extended),
        fetlock dorsiflexion from straight, coffin turn from its rest (+ = palmar), and the shoulder on the front leg."""
        J = self.joints(t, s); q = [np.array((v.y, v.z)) for v in J]; seg = [ang(q[i], q[i + 1]) for i in range(5)]; r = [ang(self.P[t][i], self.P[t][i + 1]) for i in range(5)]
        inner = lambda a, b, c: math.degrees((a - b).angle(c - b)); up = "elbow" if t == "front" else "stifle"; lo = "carpus" if t == "front" else "hock"
        d = {up: inner(J[0], J[1], J[2]), lo: 180 - wrap(seg[2] - seg[1]) if t == "front" else 180 + wrap(seg[2] - seg[1]),
             "fetlock": -wrap(seg[3] - seg[2]), "coffin": wrap(seg[4] - seg[3]) - wrap(r[4] - r[3])}
        if t == "front": sc = self.arm.pose.bones["scapula." + s]; d["shoulder"] = inner(sc.head, J[0], J[1])
        return d

    def out_of_table(self, t, s, table):
        """table = {joint: [min, max, "measured" | "ESTIMATED", source]}"""
        bad = []
        for k, v in self.angles(t, s).items():
            if k in table and not table[k][0] - .05 <= v <= table[k][1] + .05: bad.append("%s %.0f outside %g..%g (%s)" % (k, v, table[k][0], table[k][1], table[k][2]))
        return bad


class PawSkin:
    """Skin of the four paws: heights of the sole by region, lowest point, flipped and crushed faces. Judge input of paw_phases."""
    def __init__(self, mesh, arm, C):
        self.S = B.Skin(mesh, arm); me = mesh.data; me.calc_loop_triangles(); self.T = np.array([t.vertices[:] for t in me.loop_triangles]); P = self.S.P; self.C = C; self.paw = {}
        self.N0, self.A0 = self.normals(P); own = self.S.W.argmax(1); self.R0 = [np.array(m)[:3, :3] for m in self.S.rest]; self.own = own[self.T[:, 0]]
        for t, L in C["legs"].items():
            for s, g in (("L", 1), ("R", -1)):
                cols = [self.S.bones.index("%s.%s" % (n, s)) for n in L["bones"]]; w = self.S.W[:, cols[2:]].sum(1) > .3; hoof = self.S.W[:, cols[4]] > .99; sole = hoof & (P[:, 2] < .015); y0, y1 = P[sole, 1].min(), P[sole, 1].max()
                f = w[self.T].all(1); self.paw[t, s] = dict(v=np.nonzero(w)[0], f=np.nonzero(f)[0], toe=np.nonzero(sole & (P[:, 1] < y0 + .3 * (y1 - y0)))[0], heel=np.nonzero(sole & (P[:, 1] > y1 - .3 * (y1 - y0)))[0], sole=np.nonzero(sole)[0])

    def normals(self, P):
        q = P[self.T]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2

    def measure(self, t, s, Q):
        d = self.paw[t, s]; P = self.S.P; N, A = self.normals(Q); f = d["f"]; R = np.array([np.array(self.S.arm.pose.bones[b].matrix)[:3, :3] for b in self.S.bones])
        turned = np.einsum("nij,njk,nk->ni", R[self.own[f]], np.array(self.R0)[self.own[f]], self.N0[f]); mm = lambda k: float(1000 * (Q[d[k], 2] - P[d[k], 2]).mean())
        return dict(heights={"toe": mm("toe"), "heel": mm("heel")}, lowest_mm=float(1000 * Q[d["v"], 2].min()), flipped_pct=100 * float((np.einsum("ni,ni->n", N[f], turned) < 0).mean()), crushed_pct=100 * float((A[f] < .2 * self.A0[f]).mean()))


def inside(mesh, points):
    """{name: True | False} by counting the walls crossed upward and sideways (the majority of 3 rays)."""
    me = mesh.data; t = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons]); out = {}
    for n, p in points.items():
        vote = 0
        for d in (Vector((1, .013, .021)), Vector((-1, .017, .011)), Vector((.02, -1, .013))):
            hit = t.ray_cast(Vector(p), d); vote += bool(hit[0] and hit[1].dot(d) > 0)
        out[n] = vote >= 2
    return out

