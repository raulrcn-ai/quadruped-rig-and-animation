# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5-11 (Face). What it does: library: the rig's mesh in a pose, without Animate (test bench + Bone Deform).
# Where it goes: runpy.run_path(..., run_name='lib'), used by the mouth tests.
# New character: NET (rig network, with a trailing slash) and the mesh node names; EXAMPLES_DIR must point to this
#   folder (the script loads rig_bench.py from it).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Library: the rig's mesh in a pose, without Animate. The pose (dict of rig parms) is evaluated by the test bench
(apex.Graph); the posed skeleton comes from a copy of skel_tags with the P and transform of each joint; the captured mesh
(cap_*_shape, or cap_*_fix without it) goes through the Bone Deform verb.
Use: B = runpy.run_path(".../pose_mesh.py", run_name="lib"); geo = B["mesh"](parms, "low"); W = B["joints"](parms)."""
import runpy

import hou

EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
NET = "/obj/char_rig/"  # change to your rig network (keep the trailing slash)
BENCH = runpy.run_path(EXAMPLES_DIR + "/rig_bench.py", run_name="lib")
# final rig graph: after the patterns (stretchy spine) and the face controls
G, J, REST = BENCH["load"](NET + "rig_controls")
_VERB = hou.sopNodeTypeCategory().nodeVerb("bonedeform")


def joints(parms):
    return BENCH["pose"](G, J, parms)


def skeleton(W):
    skel = hou.Geometry()
    skel.merge(hou.node(NET + "skel_tags").geometry())
    for p in skel.points():
        m = W.get(p.attribValue("name"))
        if m is not None:
            p.setPosition(m.extractTranslates())
            p.setAttribValue("transform", hou.Matrix3(m).asTuple())
    return skel


def mesh(parms, which="low", W=None):
    W = W if W is not None else joints(parms)
    output = hou.Geometry()
    # The captured mesh is the last capture fix that exists, in this order of the chain (latest first):
    #   cap_*_paw_clean: a stray chest weight (sternum1) removed from the hind paws, the last one on the low mesh;
    #   cap_*_lip_final:  a single weight for the upper lip, after the root fix (on the low mesh, before paw_clean);
    #   cap_*_root:       the root's weight passed to the pelvis, after everything else;
    #   cap_*_paint:    hand painting (Capture Layer Paint), last of the manual steps when it exists;
    #   cap_*_shape:      the adjusted rest shape, right after the capture;
    #   cap_*_fix:        the capture itself.
    captured = (hou.node(NET + "cap_%s_paw_clean" % which) or hou.node(NET + "cap_%s_lip_final" % which)
                 or hou.node(NET + "cap_%s_root" % which)
                 or hou.node(NET + "cap_%s_paint" % which)
                 or hou.node(NET + "cap_%s_shape" % which) or hou.node(NET + "cap_%s_fix" % which))
    _VERB.execute(output, [captured.geometry(), hou.node(NET + "skel_tags").geometry(), skeleton(W)])
    return output
