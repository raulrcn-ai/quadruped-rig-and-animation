"""IK/FK switch tested with the real click, through the apexanimate state (rig_scene_animate must be in Animate).
Per leg: applies an IK pose away from rest, clicks <leg>_config_ikfk_switch (IK->FK), turns the FK
(knee/elbow and paw), clicks again (FK->IK). Evaluates the skeleton with the state's graph_parms through
the test bench and measures the pose jump in mm and degrees. At the end puts everything back to rest. args: none.

Workflow step: 8 (IK/FK per limb). Houdini 22 model, rig with native Limb + Foot (and
examples/houdini/paw_switch_sop_h22.py).
New character: RIG_NET, EXAMPLES_DIR, the rig SOP name (rig_controls), POSE and LEGS (joint chain, mid joint, paw).
Check: every printed line near 0 mm and 0 degrees, for the leg and for the paw.
How to load and run the examples: examples/houdini/h22/README.md."""
import math
import runpy
import hou

RIG_NET = "/obj/char_rig"  # change to your rig network
EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change: folder that holds rig_bench.py

B = runpy.run_path(EXAMPLES_DIR + "/rig_bench.py", run_name="lib")
G, J, _ = B["load"](RIG_NET + "/rig_controls")
sv = hou.ui.paneTabOfType(hou.paneTabType.SceneViewer)
d = {}
sv.runStateCommand("getState", d)
st = d["state"]
RIG = [k for k in st.scene.control_manager.controls][0].rpartition("/")[0]


def parms():
    gp = st.scene.getData(RIG + "/graph_parms")
    out = {}
    for k in gp.keys():
        v = gp[k]
        if isinstance(v, hou.Vector3):
            out[k] = list(v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = float(v)
    return out


def skel():
    return B["pose"](G, J, parms())


def set_parms(values):
    import apex
    ctrls = sorted({RIG + "/" + k.rsplit("_", 1)[0] for k in values})
    new = apex.Dict()
    for k, v in values.items():
        new[k] = hou.Vector3(v)
    st.updateControls({RIG: new}, ctrls)


def click(ctrl):
    path = RIG + "/" + ctrl
    st._selectControls([path], primary_control=path)
    # 22.0: _executeControlCallback(path, code); handleControlCallback finds the code and runs it
    st.handleControlCallback(path)


def ang(a, b):
    R = hou.Matrix3(a) * hou.Matrix3(b).transposed()
    return math.degrees(math.acos(max(-1.0, min(1.0, (R.at(0, 0) + R.at(1, 1) + R.at(2, 2) - 1) / 2))))


def compare(Wa, Wb, joints):
    dmm = max((B["mm"](B["pos"](Wa, j), B["pos"](Wb, j)), j) for j in joints)
    rig = [j for j in joints if abs(Wa[j].extractScales()[0] - 1) < 1e-4]
    deg = max((ang(Wa[j], Wb[j]), j) for j in rig)
    return "%.3f mm (%s), %.3f° (%s)" % (dmm[0], dmm[1], deg[0], deg[1])


POSE = {"C_cog_ctrl_t": [0, -0.03, 0.02],
        "L_frontfootAnkle_ik_t": [0.01, 0.06, 0.05], "L_frontfootAnkle_ik_r": [25, 5, 0],
        "R_hindfootAnkle_ik_t": [0, 0.05, -0.04], "R_hindfootAnkle_ik_r": [-20, 0, 5],
        "L_hindfootBall_ctrl_r": [-15, 0, 0], "R_frontfootBall_ctrl_r": [10, 0, 0]}
LEGS = {"L_frontleg": (["L_scapula", "L_shoulder", "L_elbow", "L_carpus", "L_frontball", "L_fronttoe"], "L_elbow", "L_frontball"),
        "R_hindleg": (["R_hip", "R_knee", "R_hock", "R_hindball", "R_hindtoe"], "R_knee", "R_hindball"),
        "L_hindleg": (["L_hip", "L_knee", "L_hock", "L_hindball", "L_hindtoe"], "L_knee", "L_hindball"),
        "R_frontleg": (["R_scapula", "R_shoulder", "R_elbow", "R_carpus", "R_frontball", "R_fronttoe"], "R_elbow", "R_frontball")}

set_parms(POSE)
for leg, (chain, mid, paw) in LEGS.items():
    W_ik = skel()
    click(leg + "_config_ikfk_switch")
    W_fk = skel()
    blend = parms().get(leg + "_ikfk_x")
    print("%-11s IK->FK (blend %s)  leg %s | paw %s" % (leg, blend, compare(W_ik, W_fk, chain[:-2]), compare(W_ik, W_fk, chain[-2:])))
    p = parms()
    extra = {}
    for k, add in ((mid + "_fk_r", (0, 0, 15)), (paw + "_fk_r", (10, -10, 20))):
        v = p.get(k, [0, 0, 0])
        extra[k] = [v[i] + add[i] for i in range(3)]
    set_parms(extra)
    W_f = skel()
    click(leg + "_config_ikfk_switch")
    W_i = skel()
    print("%-11s FK->IK turned  leg %s | paw %s" % (leg, compare(W_f, W_i, chain[:-2]), compare(W_f, W_i, chain[-2:])))

# back to rest
zero = {k: [0.0, 0.0, 0.0] for k, v in parms().items() if isinstance(v, list) and not k.endswith("_s")}
set_parms(zero)
