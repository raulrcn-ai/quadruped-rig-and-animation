"""Tests the IK/FK switch of rig_c06b_ikfk_switch by evaluating the rig graph (apex.Graph.executeProgram),
imitating what the callback does in Animate mode (apex.stateutils_2.spaceSwitchControlAction):
reads the xform of each control's target, solves the control's t/r from the parent's world (from
parent to child) and flips the blend.
  1. Blend 0: the new rig gives the same pose as rig_c06_ikfk on frames of the walk and the run.
  2. IK -> FK and 3. FK -> IK, on walk/run poses and on FK poses with extra bend, side and twist.

Workflow step: 8 (IK/FK per limb). Houdini 21 model, test without the Animate state.
New character: set NET and CHAR_CLIP_PRIM, the node names rig_c06b_ikfk_switch (new) and
rig_c06_ikfk (old), LEGS (3 joints and the paw), and the animation nodes and frames in __main__.
Check: every line of the report should be near 0 mm and 0 degrees.
How to load and run the examples: examples/houdini/h22/README.md.
args: none. Runs in Houdini (the MCP execute tool). Does not save the scene."""
import hou, apex, math
import numpy as np

NET = hou.node("/obj/char_rig")  # change to your rig network
CHAR_CLIP_PRIM = "_char.char_Base"  # change: packed prim of your character in the clip, "_<character>.char_Base"


def load(nodename):
    g = apex.Graph()
    g.loadFromGeometry([p for p in NET.node(nodename).geometry().prims() if p.attribValue("name") == "Base.rig"][0].getEmbeddedGeometry())
    g.compileProgram()
    return g


G = load("rig_c06b_ikfk_switch")
G_OLD = load("rig_c06_ikfk")
NODES = {G.nodeName(n): n for n in G.allNodes()}
JOINTS = [p.attribValue("name") for p in [p for p in NET.node("rig_c06_ikfk").geometry().prims() if p.attribValue("name") == "Base.skel"][0].getEmbeddedGeometry().points()]


def run(g, parms):
    d = apex.Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    g.setParms(d)
    g.executeProgram()


def X(g, name):
    return g.getNodeOutputData(name, "xform")


def skel(g, parms):
    run(g, parms)
    return {j: X(g, j) for j in JOINTS}


def parent_of(name):
    for p in G.getInputPorts(NODES[name]):
        if G.portName(p) == "parent":
            s = list(G.connectedPorts(p))
            return G.nodeName(G.portNode(s[0])) if s else None


def RL(name):
    return G.getNodeParms(NODES[name]).get("restlocal", hou.Matrix4(1))


def solve(target_world, ctrl, parms, with_t):
    """t/r of the control that brings its xform onto the target, with the parent as it is now."""
    run(G, parms)
    par = parent_of(ctrl)
    parW = X(G, par) if par else hou.Matrix4(1)
    b = target_world * parW.inverted() * RL(ctrl).inverted()
    if with_t:
        parms[ctrl + "_t"] = list(b.extractTranslates("srt"))
    parms[ctrl + "_r"] = list(b.extractRotates("srt", "xyz"))


def settings(leg):
    props = dict(G.getNodeProperties(NODES[leg + "_ikfk_switch"]))
    return props["control"]["script_callback:settings"]


LEGS = []
for S in "LR":
    LEGS.append(dict(leg=S + "_hindleg", chain=[S + "_hip", S + "_knee", S + "_hock", S + "_hindball"]))
    LEGS.append(dict(leg=S + "_frontleg", chain=[S + "_shoulder", S + "_elbow", S + "_carpus", S + "_frontball"]))


def switch(parms, to_fk):
    """Does what the click does, on the 4 legs."""
    p = dict(parms)
    run(G, p)
    for L in LEGS:
        st = settings(L["leg"])
        mp = st["mapping_a"] if to_fk else st["mapping_b"]
        targets = {c: X(G, mp[c]) for c in mp.keys()}
        for c in (st["reset_b"] if not to_fk else []):
            p[c + "_r"] = [0.0, 0.0, 0.0]
            p.pop(c + "_t", None)
        order = sorted(targets, key=lambda c: len(chain_of(c)))
        for c in order:
            solve(targets[c], c, p, with_t=has_t(c))
        p[L["leg"] + "_ikfk_x"] = 1.0 if to_fk else 0.0
    return p


def has_t(name):
    return any(G.portName(q) == "t" and G.isPortPromoted(q, False) for q in G.getInputPorts(NODES[name]))


def chain_of(name):
    out, n = [], name
    while n:
        out.append(n); n = parent_of(n)
    return out


def ang(A, B):
    R = hou.Matrix3(A) * hou.Matrix3(B).transposed()
    return math.degrees(math.acos(max(-1.0, min(1.0, (R.at(0, 0) + R.at(1, 1) + R.at(2, 2) - 1) / 2))))


def compare(A, B):
    d = max(((A[j].extractTranslates() - B[j].extractTranslates()).length() * 1000, j) for j in A)
    a = max((ang(A[j], B[j]), j) for j in A)
    return "%.3f mm (%s), %.2f° (%s)" % (d[0], d[1], a[0], a[1])


def clip_parms(nodename):
    root = NET.node(nodename).parm("animation").evalAsGeometry()
    clip = [p for p in root.prims() if p.attribValue("name") == "animation"][0].getEmbeddedGeometry().prims()[0].getEmbeddedGeometry()
    CH = {p.attribValue("name"): p for p in [p for p in clip.prims() if p.attribValue("name") == CHAR_CLIP_PRIM][0].getEmbeddedGeometry().prims()}
    def at(f):
        vec, out = {}, {}
        for n, p in CH.items():
            v = p.eval(f)
            if n[-3:-1] in ("_t", "_r", "_s") and n[-1] in "xyz":
                base, i = n[:-1], "xyz".index(n[-1]); vec.setdefault(base, [1.0] * 3 if base.endswith("_s") else [0.0] * 3)[i] = v
            else:
                out[n] = v
        out.update(vec)
        return out
    return at


if __name__ != "lib":
    rep = []
    for nodename, frames in (("rig_scene_animate", (1, 11, 21)), ("rig_scene_animate_run", (1, 6, 9))):
        at = clip_parms(nodename)
        for f in frames:
            pa = at(f)
            rep.append(("blend 0 same as the old rig, %s f%d" % (nodename[17:] or "walk", f), compare(skel(G, pa), skel(G_OLD, pa))))
    for nodename, f in (("rig_scene_animate_run", 6), ("rig_scene_animate", 21)):
        pa = clip_parms(nodename)(f)
        W_ik = skel(G, pa)
        pf = switch(pa, True)
        W_fk = skel(G, pf)
        rep.append(("IK->FK %s f%d" % (nodename[17:] or "walk", f), compare(W_ik, W_fk)))
        for label, knee, paw in (("straight back", 0, (0, 0, 0)), ("knee+15 paw z-25", 15, (0, 0, -25)),
                                 ("paw side y+15", 0, (0, 15, 0)), ("paw twist x+15", 0, (15, 0, 0)),
                                 ("knee-10 paw 10,-10,30", -10, (10, -10, 30))):
            p2 = dict(pf)
            for L in LEGS:
                k = L["chain"][1] + "_fk_r"; r = list(p2.get(k, [0, 0, 0])); r[2] += knee; p2[k] = r
                k = L["chain"][3] + "_fk_r"; r = list(p2.get(k, [0, 0, 0])); p2[k] = [r[0] + paw[0], r[1] + paw[1], r[2] + paw[2]]
            W_f = skel(G, p2)
            W_i = skel(G, switch(p2, False))
            rep.append(("FK->IK %s f%d, %s" % (nodename[17:] or "walk", f, label), compare(W_f, W_i)))
    W0 = skel(G, {}); W1 = skel(G, switch({}, True))
    rep.append(("rest pose, IK->FK", compare(W0, W1)))
    W2 = skel(G, switch(switch({}, True), False))
    rep.append(("rest pose, IK->FK->IK", compare(W0, W2)))
    for k, v in rep:
        print("%-48s %s" % (k, v))
