# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 / 7 (Assembly). What it does: an eyelid that rotates and scales from the eyeball centre (for a skin
#   edge that sits inside the eye radius).
# Where it goes: Python SOP in the rig graph, with the joints <side>_lidUpper and _lidLower.
# New character: EYELIDS (closing angle and maximum scale of each eyelid), FRACTION.
# Check: rays from the front, the side and 3/4 against the eyeball (references/houdini/deformation.md, "Face by region").
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_eyelids): scale of each eyelid computed from its rotation, inside the APEX graph.
# When the skin edge sits INSIDE the eyeball radius, rotating about the eyeball centre alone would leave the skin
# hidden inside the eye. The scale, from the eyeball centre, takes the edge out (eyeball radius + 1 mm) early in the
# closing (up to FRACTION of the closing angle), and the rotation slides the skin over the eye.
# The animator moves only the Z of the control.
# Graph: parms.<lid>_r -> Value<Vector3> -> RunVex (snippet) -> s of the eyelid's TransformObject.
# No backticks in this file (HScript expands them).
import apex
import hou

# joint: (closing angle in degrees, maximum scale)
EYELIDS = {"lidUpper": (100.0, 1.45), "lidLower": (35.0, 1.30)}
FRACTION = 0.3

node = hou.pwd()
geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}

def port(nid, name, output=False):
    for p in (graph.getOutputPorts(nid) if output else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))

done = []
for side in ("L", "R"):
    for base, (ang, smax) in EYELIDS.items():
        j = side + "_" + base
        if j not in nodes or (j + "_scale") in nodes:
            continue
        to = nodes[j]
        source = graph.connectedPorts(port(to, "r"))
        if not source:
            raise hou.NodeError("The r of %s is not wired (control not promoted?)." % j)
        val = graph.addNode(j + "_rotation", "Value<Vector3>")
        graph.addWire(source[0], port(val, "parm"))
        vex = graph.addNode(j + "_scale", "RunVex")
        code = ("float t = clamp(rotation.z / %.6f, 0.0, 1.0);\n"
                  "t = t * t * (3.0 - 2.0 * t);\n"
                  "float s = 1.0 + %.6f * t;\n"
                  "lid_scale = set(s, s, s);\n") % (FRACTION * ang, smax - 1.0)
        d = apex.Dict(); d["snippet"] = code; graph.setNodeParms(vex, d)
        graph.addWire(port(val, "value", True), graph.addSubPort(port(vex, "inputs"), "rotation"))
        graph.addWire(graph.addSubPort(port(vex, "outputs", True), "lid_scale"), port(to, "s"))
        done.append(j)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("eyelid scale: " + " ".join(done))
