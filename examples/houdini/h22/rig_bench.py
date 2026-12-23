# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5-11 (Face). What it does: test bench: evaluates Base.rig through apex.Graph and returns the world
#   matrix of each joint.
# Where it goes: runpy.run_path(..., run_name='lib'), used by the face tests.
# New character: nothing is fixed when used as a library (it receives the rig node). Run directly, it uses NET and
#   the quadruped control and joint names below.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Test bench for an APEX rig in Houdini 22: evaluates Base.rig through apex.Graph (no Animate state, the scene is not
touched).
Use as a library: runpy.run_path(..., run_name="lib") -> load(node) -> (G, joints, rest), pose(G, joints, parms) -> {joint: hou.Matrix4 world}.
Run directly: tests of rest, COG, IK target, IK/FK blend and symmetry, with the error in mm."""
import hou
import apex

NET = "/obj/char_rig"  # change to your rig network


def load(node=NET + "/rig_c07_hindfeet"):
    geo = hou.node(node).geometry()
    rig = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0].getEmbeddedGeometry()
    skel = [p for p in geo.prims() if p.attribValue("name") == "Base.skel"][0].getEmbeddedGeometry()
    G = apex.Graph()
    G.loadFromGeometry(rig)
    G.compileProgram()
    joints = [p.attribValue("name") for p in skel.points()]
    rest = {p.attribValue("name"): hou.Vector3(p.position()) for p in skel.points()}
    return G, joints, rest


def pose(G, joints, parms):
    d = apex.Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    G.setParms(d)
    G.executeProgram()
    return {j: G.getNodeOutputData(j, "xform") for j in joints}


def pos(W, j):
    return W[j].extractTranslates()


def mm(a, b):
    return (a - b).length() * 1000


if __name__ != "lib":
    G, J, REST = load()
    W0 = pose(G, J, {})
    worst = max((mm(pos(W0, j), REST[j]), j) for j in J)
    print("rest: largest deviation %.3f mm (%s)" % worst)

    feet = ["L_frontball", "R_frontball", "L_hindball", "R_hindball", "L_fronttoe", "L_hindtoe"]
    for label, p in (("COG 4 cm down", {"C_cog_ctrl_t": [0, -0.04, 0]}),
                     ("COG 4 cm up", {"C_cog_ctrl_t": [0, 0.04, 0]}),
                     ("COG 5 cm forward", {"C_cog_ctrl_t": [0, 0, 0.05]})):
        W = pose(G, J, p)
        slip = max((mm(pos(W, f), pos(W0, f)), f) for f in feet)
        print("%-18s paw slides %.3f mm (%s) | pelvis moves %.1f mm" % (label, slip[0], slip[1], mm(pos(W, "pelvis"), pos(W0, "pelvis"))))

    for leg, ctrl, tip in (("front L", "L_frontfootAnkle_ik", "L_carpus"), ("hind L", "L_hindfootAnkle_ik", "L_hock")):
        W = pose(G, J, {ctrl + "_t": [0, 0.05, 0]})
        d = pos(W, tip) - pos(W0, tip)
        print("%s: %s_t y+5 cm -> %s moves (%.1f, %.1f, %.1f) mm" % (leg, ctrl, tip, d[0] * 1000, d[1] * 1000, d[2] * 1000))

    # symmetry: the same value on both sides -> mirrored positions
    p = {"L_frontfootAnkle_ik_t": [0, 0.05, 0.03], "R_frontfootAnkle_ik_t": [0, 0.05, 0.03],
         "L_hindfootAnkle_ik_t": [0, 0.06, -0.02], "R_hindfootAnkle_ik_t": [0, 0.06, -0.02]}
    W = pose(G, J, p)
    err = max((mm(pos(W, j), hou.Vector3(-pos(W, "R_" + j[2:])[0], pos(W, "R_" + j[2:])[1], pos(W, "R_" + j[2:])[2])), j)
              for j in J if j.startswith("L_"))
    print("L/R symmetry with the same value: largest difference %.3f mm (%s)" % err)
