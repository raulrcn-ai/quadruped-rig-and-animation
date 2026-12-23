"""Stages 6 and 7 of references/blender/rig-build.md: a hoofed step cycle in place, from the marks (scripts/common/step_ref.py) to an action.
    blender -b <in.blend> --python-exit-code 1 --python step_keys.py -- <config.json> <step.json> <ref.json> <out.blend> blocking|polish <action name>
blocking: every control on every key pose, constant. polish: a new action, cubic; see polish() below. The far side is the near side half a cycle later.
step.json, besides step_ref.py: "keys": [frames of the first half cycle], "waves": {bone: [[axis x|y|yaw, harmonic, amplitude deg, frame of the maximum], ...]},
"sway": [[harmonic, m, frame of the maximum]], "tail": {"bones": [names], "carriage": [world angle per segment], "up": [base, tip deg], "side": [base, tip deg], "lag": radians},
"head_from_marks": bone, "polish": {"air": {"front": [frames], "hind": [frames]}}
The trunk gets height and sway from the marks and no pitch: a trot has none. Another gait needs it added in Cycle.body."""
import json, math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_lib as B, step_lib as SL
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); import step_ref as SR, blocking_lib as BL
CH = ("heel", "tip", "pastern", "ball")


class Cycle:
    def __init__(self, arm, C, D, R):
        self.arm, self.C, self.D = arm, C, D; self.R = {k: {int(f): v for f, v in d.items()} for k, d in R.items()}; self.N = D["cycle"]; self.L = SL.Legs(arm, C); T = D["tail"]; self.tail = T["bones"]; b = arm.data.bones
        rest = [math.degrees(math.atan2((b[n].tail_local - b[n].head_local).z, (b[n].tail_local - b[n].head_local).y)) for n in self.tail]; self.carriage = [c - r for c, r in zip(T["carriage"], rest)]
        fr = list(range(1, self.N + 1)); up = [1000 * (self.body(f)["z"] + math.radians(self.body(f)["pitch"]) * .7) for f in fr]; self.up = BL.drive(fr, up, self.N, (2,))      # height of the tail root
        w = [x for x in D["waves"].get("CTL-body", []) + D["waves"].get("pelvis", []) if x[0] == "yaw"]; side = [sum(a * math.cos(2 * math.pi * h * (f - m) / self.N) for _, h, a, m in w) for f in fr]; self.side = BL.drive(fr, side, self.N, (1,))
        self.zsign = {n: 1 if b[n].matrix_local.col[2].z > 0 else -1 for n in b.keys()}

    def body(self, f):
        """Trunk from the marks, both halves averaged (the far half is the same cycle), smoothed to its second harmonic."""
        w = 4 * math.pi * (np.arange(1, self.N + 1)) / self.N; out = {}
        for k in ("z", "head"):
            v = np.array([self.R["body"][g][k] for g in range(1, self.N + 1)]); a, b = 2 * (v * np.cos(w)).mean(), 2 * (v * np.sin(w)).mean(); x = 4 * math.pi * f / self.N; out[k] = float(a * math.cos(x) + b * math.sin(x))
        out["pitch"] = 0.0                                                   # once per stride in the marks: an error of the near/far reading, a trot has none
        return out

    def leg(self, t, f):
        d = SR.leg_at(self.D, self.R, t, f); d["dp"], d["dh"] = self.L.pastern(t, d["dq"], d.get("dh"), d.get("coffin")); return d, self.L.channels(t, d["dc"], d["dp"], d["dh"], d.get("tip"), d.get("fet"))

    def pose(self, f):
        """{(bone, channel, index): value} of every control at frame f (metres, radians)."""
        N, D, K = self.N, self.D, {}; rad = math.radians; add = lambda b, i, v: K.__setitem__((b, "rotation_euler", i), K.get((b, "rotation_euler", i), 0.0) + rad(v)); y = self.body(f)
        K["CTL-body", "location", 2] = D["body_offset"] + y["z"]; K["CTL-body", "location", 0] = sum(a * math.cos(2 * math.pi * h * (f - m) / N) for h, a, m in D["sway"]); add("CTL-body", 0, y["pitch"])
        for b, ws in D["waves"].items():
            for s in ([b] if b in self.arm.pose.bones else [b + ".L", b + ".R"]):
                g = f if not s.endswith(".R") else f + N / 2
                for ax, h, a, m in ws: v = a * math.cos(2 * math.pi * h * (g - m) / N) if h else a; add(s, {"x": 0, "y": 1, "yaw": 2}[ax], v * (self.zsign[s] if ax == "yaw" else 1))
        if D.get("head_from_marks"): add(D["head_from_marks"], 0, y["head"])
        n = len(self.tail); up = BL.tail_wave(n, f, N, self.up, D["tail"]["up"], D["tail"]["lag"]); sd = BL.tail_wave(n, f, N, self.side, D["tail"]["side"], D["tail"]["lag"])
        for i, b in enumerate(self.tail): add(b, 0, self.carriage[i] + up[i] - (self.carriage[i - 1] + up[i - 1] if i else 0)); add(b, 2, sd[i] - (sd[i - 1] if i else 0))
        for t in self.C["legs"]:
            for s, g in (("L", f), ("R", f + N / 2)):
                d, ch = self.leg(t, g); q = lambda k: "%s_%s.%s" % (k, t, s)
                for i in (1, 2): K[q("IK-paw"), "location", i] = ch["loc"][i]
                for c in CH: K[q("IK-" + c), "rotation_euler", 0] = rad(ch[c])
                if "scapula" in d: add("scapula." + s, 0, d["scapula"])
        return K

    def keys(self): h = self.D["keys"]; return h + [f + self.N // 2 for f in h]


def blocking(cy):
    fs = cy.keys(); out = {}
    for f in fs:
        for k, v in cy.pose(f).items(): out.setdefault(k, []).append((f, v, 0.0))
    for k, v in out.items(): v.append((fs[0] + cy.N, v[0][1], 0.0))
    return out


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; C, D, R = (json.load(open(f, encoding="utf-8")) for f in a[:3]); arm = bpy.data.objects["rig"]; cy = Cycle(arm, C, D, R)
    if a[4] == "polish": import step_polish; keys = step_polish.polish(cy)
    else: keys = blocking(cy)
    old = bpy.data.actions.get(a[5])
    if old: bpy.data.actions.remove(old)
    act = B.write_keys(arm, a[5], keys, constant=a[4] == "blocking"); sc = bpy.context.scene; sc.render.fps = C["fps"]; sc.frame_start, sc.frame_end = 1, cy.N
    B.at(1); B.save(a[3]); print("ACTION", act.name, len(keys), "channels", sum(len(v) for v in keys.values()), "keys", "tail drive", [round(v, 2) for v in cy.up + cy.side])
