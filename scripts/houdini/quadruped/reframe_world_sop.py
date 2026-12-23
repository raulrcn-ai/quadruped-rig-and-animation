# Python SOP after Configure Controls: world axes on the controls of head, neck, chest, pelvis and scapula that translate, toe-tip
# pivot on the claw tip, banks on the edge of the sole, rings sized on the skin.
# Three things break if they are left out (each cost a rig version when this was found):
#  - whoever reads the LOCAL matrix of a reframed control (the IK/FK blend of the scapula) needs the old local rebuilt
#    (without it the FK shoulder went 703 mm off);
#  - the native IK/FK switch matches controls by xform: a reframed control that the switch reads or writes needs a new target
#    (without it the front leg jumped 126 mm, the scapula 145 deg);
#  - the rotations change axes too: each world axis takes the lock of the local axis closest to it.
# Parm "data": JSON with pivots, rings, H. No backticks in this file.
import apex, hou, json
node = hou.pwd(); geo = node.geometry()
DATA = json.loads(node.parm("data").unexpandedString()); TGT = DATA["pivots"]
JOBS = {}
for c in ("C_head_ctrl", "C_headCv_ctrl", "C_neckRootcv_ctrl", "C_chestCv_ctrl", "C_pelvisCv_ctrl", "L_scapula_fk", "R_scapula_fk"):
    JOBS[c] = (None, True)
for k, r in TGT.items():
    JOBS[k + "ToeTip_ctrl"] = ([v / 1000.0 for v in r["ToeTip_ctrl"]["new"]], False)
    JOBS[k + "TiltA_ctrl"] = ([v / 1000.0 for v in r["TiltA_ctrl"]["new"]], False)
    JOBS[k + "TiltB_ctrl"] = ([v / 1000.0 for v in r["TiltB_ctrl"]["new"]], False)
KEEP_ON_CONTROL = ("Control_Shape", "controlshape", "_config")
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev = apex.Graph(); ev.loadFromGeometry(rig_prim.getEmbeddedGeometry()); ev.compileProgram(); ev.setParms(apex.Dict()); ev.executeProgram()
nodes = {G.nodeName(n): n for n in G.allNodes()}
def port(nid, name, out=False):
    for p in (G.getOutputPorts(nid) if out else G.getInputPorts(nid)):
        if G.portName(p) == name: return p
REST = {}
for c in JOBS:
    src = list(G.connectedPorts(port(nodes[c], "parent")))
    REST[c] = (ev.getNodeOutputData(c, "xform"),
               ev.getNodeOutputData(G.nodeName(G.portNode(src[0])), G.portName(src[0])) if src else hou.Matrix4(1),
               ev.getNodeOutputData(c + "_pivot", "xform") if c + "_pivot" in nodes else None)
report = []
for c, (pos, world) in JOBS.items():
    nid = nodes[c]; W, Pw, Hw = REST[c]
    t = W.extractTranslates() if pos is None else hou.Vector3(pos)
    Wn = hou.Matrix4(1) if world else hou.Matrix4(W.extractRotationMatrix3())
    Wn.setAt(3, 0, t[0]); Wn.setAt(3, 1, t[1]); Wn.setAt(3, 2, t[2])
    prm = G.getNodeParms(nid); prm["restlocal"] = Wn * Pw.inverted(); G.setNodeParms(nid, prm)
    if Hw is not None:                       # helper already there (mirror of the R pivots)
        h = nodes[c + "_pivot"]; d = G.getNodeParms(h); d["restlocal"] = Hw * Wn.inverted(); G.setNodeParms(h, d)
        how = "existing helper"
    else:
        outx, outl = port(nid, "xform", True), port(nid, "localxform", True)
        cons_x = [d for d in G.connectedPorts(outx) if not any(k in G.nodeName(G.portNode(d)) for k in KEEP_ON_CONTROL)]
        cons_l = [d for d in G.connectedPorts(outl) if not any(k in G.nodeName(G.portNode(d)) for k in KEEP_ON_CONTROL)]
        h = G.addNode(c + "_pivot", "TransformObject"); nodes[c + "_pivot"] = h
        d = apex.Dict(); d["restlocal"] = W * Wn.inverted(); G.setNodeParms(h, d)
        for dst in cons_x: G.removeWire(G.findWire(outx, dst), False)
        for dst in cons_l: G.removeWire(G.findWire(outl, dst), False)
        G.addWire(outx, port(h, "parent")); G.addWire(outl, port(h, "parentlocal"))
        for dst in cons_x: G.addWire(port(h, "xform", True), dst)
        how = "new helper, %d+%d consumers" % (len(cons_x), len(cons_l))
        if any(G.portName(d) != "parentlocal" for d in cons_l):
            # a consumer reads the old LOCAL matrix (the scapula IK/FK blend): the helper's localxform is only its own
            # constant local, so a second helper rebuilds the old local: xform = (W . W'^-1) . local of C
            hl = G.addNode(c + "_pivotlocal", "TransformObject"); nodes[c + "_pivotlocal"] = hl
            d = apex.Dict(); d["restlocal"] = W * Wn.inverted(); G.setNodeParms(hl, d)
            G.addWire(outl, port(hl, "parent"))
            for dst in cons_l: G.addWire(port(hl, "xform", True), dst)
            how += " (local consumers on %s_pivotlocal)" % c
        else:
            for dst in cons_l: G.addWire(port(h, "localxform", True), dst)
    note = ""
    if world:
        Rold = W.extractRotationMatrix3()
        pr = G.getNodeProperties(nid)
        if "control" in pr.keys() and "shapeoffset" in pr["control"].keys():
            ctl = pr["control"]; Rrel = hou.Matrix4(Rold)          # W . W'^-1 rotation part (same translation)
            ctl["shapeoffset"] = ctl["shapeoffset"] * Rrel; pr["control"] = ctl
        if "min_lock:r" in pr.keys():
            mn, mx = list(pr["min_lock:r"]), list(pr["max_lock:r"]); nmn, nmx = [0.0] * 3, [0.0] * 3; amap = []
            for k in range(3):
                j = max(range(3), key=lambda j: abs(Rold.at(j, k)))
                s = 1 if Rold.at(j, k) > 0 else -1
                nmn[k], nmx[k] = (mn[j], mx[j]) if s > 0 else (-mx[j], -mn[j])
                amap.append("%s<-%s%s(%.1f deg)" % ("XYZ"[k], "+" if s > 0 else "-", "XYZ"[j],
                            __import__("math").degrees(__import__("math").acos(min(1.0, abs(Rold.at(j, k)))))))
            pr["min_lock:r"] = hou.Vector3(nmn); pr["max_lock:r"] = hou.Vector3(nmx)
            note = " lock %s..%s -> %s..%s [%s]" % (mn, mx, nmn, nmx, ", ".join(amap))
        G.setNodeProperties(nid, pr)
    report.append("%s: pivot %s, moved %.2f mm, world %s, %s%s" % (c, tuple(round(v * 1000, 2) for v in t),
                  (t - W.extractTranslates()).length() * 1000, world, how, note))
# IK/FK switch: a reframed control that the native switch sets (mapping_a / mapping_b of <leg>_config_ikfk_switch,
# e.g. L_scapula_fk <- L_frontlegClav_fk) is matched to a new target <C>_swmatch = (W'.W^-1) . target, so that the helper
# (and the joint) lands where the old control landed. Found by a switch test (front legs jumped 126 mm).
PARMS = [n for n in G.allNodes() if G.callbackName(n) == "__parms__"][0]
HREST = {c: REST[c][0] for c in JOBS if JOBS[c][1] is True}   # world-axis controls (rotation of W' = identity)
for swn in [n for n in G.allNodes() if G.nodeName(n).endswith("_config_ikfk_switch")]:
    props = G.getNodeProperties(swn); ctrl = props["control"]; st = ctrl["script_callback:settings"]; changed = False
    for key in ("mapping_a", "mapping_b"):
        mp = st[key]
        for c in list(mp.keys()):
            src = mp[c]
            if src in HREST:     # the TARGET is a reframed control (L_frontlegClav_fk <- L_scapula_fk): read the old frame
                W = HREST[src]; Wn = hou.Matrix4(1); t = W.extractTranslates(); Wn.setAt(3, 0, t[0]); Wn.setAt(3, 1, t[1]); Wn.setAt(3, 2, t[2])
                nm = src + "_swsrc"
                if nm not in nodes:
                    nid = G.addNode(nm, "TransformObject"); nodes[nm] = nid
                    G.addWire(port(nodes[src], "xform", True), port(nid, "parent"))
                    d = apex.Dict(); d["restlocal"] = W * Wn.inverted(); G.setNodeParms(nid, d)
                    G.promoteInput(port(nid, "s"), PARMS, nm + "_s")
                    cc = apex.Dict(); cc["shapeoverride"] = "none"; pp = apex.Dict(); pp["control"] = cc; G.setNodeProperties(nid, pp)
                mp[c] = nm; changed = True
                report.append("switch %s %s: %s <- %s (was %s)" % (G.nodeName(swn), key, c, nm, src))
            if c not in HREST: continue
            W = HREST[c]; Wn = hou.Matrix4(1); t = W.extractTranslates(); Wn.setAt(3, 0, t[0]); Wn.setAt(3, 1, t[1]); Wn.setAt(3, 2, t[2])
            tgt = mp[c]; nm = c + "_swmatch"
            if nm not in nodes:
                nid = G.addNode(nm, "TransformObject"); nodes[nm] = nid
                G.addWire(port(nodes[tgt], "xform", True), port(nid, "parent"))
                d = apex.Dict(); d["restlocal"] = Wn * W.inverted(); G.setNodeParms(nid, d)
                G.promoteInput(port(nid, "s"), PARMS, nm + "_s")
                cc = apex.Dict(); cc["shapeoverride"] = "none"; pp = apex.Dict(); pp["control"] = cc; G.setNodeProperties(nid, pp)
            mp[c] = nm; changed = True
            report.append("switch %s %s: %s <- %s (was %s)" % (G.nodeName(swn), key, c, nm, tgt))
        st[key] = mp
    if changed:
        ctrl["script_callback:settings"] = st; props["control"] = ctrl; G.setNodeProperties(swn, props)
# A6 size by scale: rings at 1.15 x the 75th percentile of the skin section, capped at 0.25 H
RING = DATA["rings"]; CAP = 0.25 * DATA["H"]
for c, r in RING.items():
    if "new_mm" not in r or c not in nodes: continue
    pr = G.getNodeProperties(nodes[c]); ctl = pr["control"]
    f = min(r["new_mm"] / 1000.0, CAP) / (r["old_mm"] / 1000.0)
    ctl["shapeoffset"] = hou.hmath.buildScale(f, f, f) * ctl["shapeoffset"]; pr["control"] = ctl; G.setNodeProperties(nodes[c], pr)
    report.append("ring %s: %.1f -> %.1f mm" % (c, r["old_mm"], min(r["new_mm"], CAP * 1000)))
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(report))
