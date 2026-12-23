
# Callback of tail_ikfk_switch (runs in the apexanimate state; names state, rig_path, apex, hou, device).
# Template: examples/houdini/tail_switch_sop_h22.py reads this file, fills the four placeholders below
# (TAIL, CTLS, BODY, BLEND) and stores the code on the toggle. Workflow step 8; Houdini 22.
# See examples/houdini/h22/README.md.
# 1) native switch: linear snap and flip of the blend;
# 2) if it became spline: evaluates the rig graph (without geometries) in the FK pose, starts from the _match
#    targets and refines the middle CVs by Levenberg-Marquardt until the tail joints land on the FK pose; applies all CVs;
# 3) with Shift, keys the already refined values.
import numpy as np
import apex.stateutils_2 as su
setkeys = False
if device:
    setkeys = device.isShiftKey()
su.spaceSwitchControlAction(state, setkeys)
TAIL = __TAIL__
CTLS = __CTLS__
BODY = "__BODY__"
BLEND = "__BLEND__"
gp = state.scene.getData(rig_path + "/graph_parms")
if float(gp.get(BLEND, 0.0)) < 0.5:
    g = apex.Graph()
    g.loadFromGeometry(gp["Base.rig"])
    ids = {g.nodeName(n): n for n in g.allNodes()}
    g.compileProgram()
    base = apex.Dict()
    for k in gp.keys():
        v = gp[k]
        if not isinstance(v, hou.Geometry):
            base[k] = v

    def run(over):
        d = apex.Dict(base)
        for k, v in over.items():
            d[k] = v
        g.setParms(d)
        g.executeProgram()

    def joints(over):
        run(over)
        return np.array([list(g.getNodeOutputData(j, "xform").extractTranslates()) for j in TAIL])

    def parent_of(c):
        for q in g.getInputPorts(ids[c]):
            if g.portName(q) == "parent":
                s = list(g.connectedPorts(q))
                return g.nodeName(g.portNode(s[0])) if s else None

    def local_t(c, world):
        rl = g.getNodeParms(ids[c])["restlocal"]
        par = parent_of(c)
        pw = g.getNodeOutputData(par, "xform") if par else hou.Matrix4(1)
        return list((world * pw.inverted() * rl.inverted()).extractTranslates())

    # FK pose (target) and _match targets; root and tip first, then the middle with its parent (follow) already in place
    run({BLEND: 1.0})
    target = np.array([list(g.getNodeOutputData(j, "xform").extractTranslates()) for j in TAIL])
    match = {c: g.getNodeOutputData(c + "_match", "xform") for c in CTLS}
    start = {}
    for c in (CTLS[0], CTLS[-1]):
        start[c] = local_t(c, match[c])
    # base fixed on the target; middle and tip free (without stretch the tip control does not need to coincide with the last joint)
    fixed = {BLEND: 0.0, CTLS[0] + "_t": hou.Vector3(*start[CTLS[0]])}
    MID = CTLS[1:]
    run(dict(fixed, **{CTLS[-1] + "_t": hou.Vector3(*start[CTLS[-1]])}))
    for c in CTLS[1:-1]:
        start[c] = local_t(c, match[c])
    x = np.array([start[c] for c in MID]).ravel()

    def over(xv):
        o = dict(fixed)
        for i, c in enumerate(MID):
            o[c + "_t"] = hou.Vector3(*xv[3 * i:3 * i + 3])
        return o

    def err(xv):
        r = joints(over(xv)) - target
        return r, float((r * r).sum())

    r, e = err(x)
    lam = 1e-4
    for it in range(12):
        if np.abs(r).max() < 1e-4:
            break
        Jm = np.zeros((r.size, x.size))
        for k in range(x.size):
            x2 = x.copy()
            x2[k] += 1e-4
            Jm[:, k] = ((joints(over(x2)) - target).ravel() - r.ravel()) / 1e-4
        JtJ, Jtr = Jm.T @ Jm, Jm.T @ r.ravel()
        while lam < 1e3:
            xn = x - np.linalg.solve(JtJ + lam * np.diag(np.diag(JtJ) + 1e-9), Jtr)
            rn, en = err(xn)
            if en < e:
                x, r, e, lam = xn, rn, en, lam * 0.3
                break
            lam *= 10.0
        else:
            break
    new = apex.Dict()
    for k, v in over(x).items():
        if k != BLEND:
            new[k] = v
    state.updateControls({rig_path: new}, [rig_path + "/" + c for c in CTLS])
    if setkeys:
        binding = state.scene.getData(rig_path + "/animbinding")
        binding.setKeysFromDict(state.scene, hou.frame(), add_missing=True,
                                pattern=" ".join(c + "_t" for c in CTLS), only_existing=False,
                                autokey_tuples=True, force_key=True, autokey=True, write_to_muted_layer=False)
