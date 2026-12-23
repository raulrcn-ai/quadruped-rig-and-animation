# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 9 (Tests). What it does: space switch through the real click in Animate: jump of every joint, and
#   whether the control follows the new space.
# Where it goes: execute in a session with a window, with the rig in Animate.
# New character: RIG_NET, CASES (space, control, parent) and BODY/MOVES; EXAMPLES_DIR must point to this folder
#   (the script runs apex_bench.py from it). At the end it restores the parameter values in Animate; it records the
#   nodes that had the display flag (display_before) but does not set the flag back: do that by hand if needed.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Space switch through the real click in Animate (native callback spaceSwitchControlAction).
# Runs on the test's own Animate node (rig_animate), not on the animator's Animate node. Does not save.
# For each space: body and control away from rest -> click (default -> other) -> measure the jump of all joints ->
# move the body (the control must follow the new space) -> click (other -> default) -> measure the jump.
import hou, numpy as np, apex
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
exec(open(hou.text.expandString(EXAMPLES_DIR + "/apex_bench.py")).read())
RIG_NODE = hou.node(RIG_NET)
B = Bench(RIG_NODE.path() + "/rig_controls")
G = B.G
P = lambda m: np.array(m.extractTranslates())
an = RIG_NODE.node("rig_animate")
display_before = [c for c in RIG_NODE.children() if c.isDisplayFlagSet()]
template_before = [c for c in RIG_NODE.children() if hasattr(c, "isTemplateFlagSet") and c.isTemplateFlagSet()]
an.setDisplayFlag(True)
an.setCurrent(True, clear_all_selected=True)
sv = hou.ui.paneTabOfType(hou.paneTabType.SceneViewer)
sv.setPwd(RIG_NODE)
if sv.currentState() != "apexanimate":
    sv.enterCurrentNodeState()
d = {}
sv.runStateCommand("getState", d)
st = d["state"]
RIG = [k for k in st.scene.control_manager.controls][0].rpartition("/")[0]
gp0 = st.scene.getData(RIG + "/graph_parms")
saved = {k: gp0[k] for k in gp0.keys()}


def parms():
    gp = st.scene.getData(RIG + "/graph_parms")
    out = {}
    for k in gp.keys():
        v = gp[k]
        if isinstance(v, hou.Vector3):
            out[k] = tuple(v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = float(v)
    return out


def poe(values):
    new_node = apex.Dict()
    for k, v in values.items():
        new_node[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    ctrls = sorted({RIG + "/" + k.rsplit("_", 1)[0] for k in values if RIG + "/" + k.rsplit("_", 1)[0] in st.scene.control_manager.controls})
    st.updateControls({RIG: new_node}, ctrls)


def click(ctrl):
    path = RIG + "/" + ctrl
    st._selectControls([path], primary_control=path)
    st.handleControlCallback(path)


def compare(XA, XB):
    return (max(np.linalg.norm(P(XA[j]) - P(XB[j])) * 1000 for j in B.joints), max(ang_rel(XA[j], XB[j]) for j in B.joints))


BODY = {"cog_t": (0.02, -0.03, 0.04), "cog_r": (15.0, -20.0, 10.0), "chest_r": (-20.0, 15.0, 10.0), "neck1_r": (20.0, 10.0, 0.0), "neck2_r": (-10.0, 15.0, 5.0)}
MOVES = {"cog_r": (30.0, 10.0, -10.0), "chest_r": (-35.0, 0.0, 20.0), "cog_t": (-0.01, 0.02, 0.03)}
CASES = (("L_hand_space", "L_hand_ik", "chest", {"L_arm_ikfk_x": 0.0, "L_hand_ik_t": (0.01, 0.02, 0.03), "L_hand_ik_r": (20.0, -10.0, 15.0)}),
         ("R_hand_space", "R_hand_ik", "chest", {"R_arm_ikfk_x": 0.0, "R_hand_ik_t": (-0.02, 0.01, 0.02), "R_hand_ik_r": (-15.0, 10.0, 5.0)}),
         ("L_foot_space", "L_foot_ik", "cog", {"L_leg_ikfk_x": 0.0, "L_foot_ik_t": (0.0, 0.02, -0.01), "L_foot_ik_r": (10.0, 5.0, 0.0)}),
         ("R_foot_space", "R_foot_ik", "cog", {"R_leg_ikfk_x": 0.0, "R_foot_ik_t": (0.01, 0.015, 0.02)}),
         ("head_space", "head", "root", {"head_r": (-15.0, 25.0, 5.0)}))
res = []
try:
    for name, ctrl, ref, extra in CASES:
        zero = {k: (0.0, 0.0, 0.0) for k, v in parms().items() if isinstance(v, tuple) and not k.endswith("_s")}
        poe(zero)
        poe(dict(BODY, **extra))
        X0 = B.evaluate(parms()); x0 = parms().get(name + "_x")
        click(name + "_switch")
        X1 = B.evaluate(parms()); x1 = parms().get(name + "_x")
        d1 = compare(X0, X1)
        rel1 = X1[ctrl if ctrl != "head" else "head"] if False else None
        B.evaluate(parms()); c1 = G.getNodeOutputData(ctrl, "xform"); r1 = G.getNodeOutputData(ref, "xform")
        poe(MOVES)
        X2 = B.evaluate(parms()); c2 = G.getNodeOutputData(ctrl, "xform"); r2 = G.getNodeOutputData(ref, "xform")
        if ctrl == "head":
            follow = (0.0, ang_rel(c2, c1))                       # isolated: the world rotation does not change
        else:
            a, b = c1 * r1.inverted(), c2 * r2.inverted()
            follow = (np.linalg.norm(P(a) - P(b)) * 1000, ang_rel(a, b))
        click(name + "_switch")
        X3 = B.evaluate(parms()); x3 = parms().get(name + "_x")
        d2 = compare(X2, X3)
        res.append((name, x0, x1, x3, d1, follow, d2))
        print("%-13s x %s -> %s -> %s | click 1: %.4f mm %.4f degrees | body moved, follows %s: %.4f mm %.4f degrees | click 2: %.4f mm %.4f degrees" % (
            name, x0, x1, x3, d1[0], d1[1], ref if ctrl != "head" else "world (rotation)", follow[0], follow[1], d2[0], d2[1]))
finally:
    st._selectControls([])
    back = apex.Dict()
    for k, v in saved.items():
        back[k] = v
    st.updateControls({RIG: back}, [c for c in st.scene.control_manager.controls])
    print("rig_animate values restored:", all(abs(parms().get(k, 0) - v) < 1e-9 if isinstance(v, float) else True for k, v in saved.items()))
