# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Assembly). What it does: a scapula that aims at the root of the front-leg IK (Limb with the scapula
#   as the clavicle), with the root reparented to the chest.
# Where it goes: Python SOP after the last Foot (rig with the native Limb + Foot components).
# New character: the names of the Limb/Foot components (frontleg, hindleg) and of the chest; SLIDE.
# Check: aim with the shoulder moved in y and z (references/houdini/ik-fk-limbs.md, "Scapula that aims at the shoulder").
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Roots of the legs (Python SOP after the last Foot, Houdini 22): a scapula that follows the shoulder sphere without
changing length, and a hip held in the pelvis.

Need: the clavicle/scapula control must not lie flat nor sit on the bone's local axis; the animator raises, lowers
and brings the shoulder forward. Research: in production quadruped rigs the scapula follows the shoulder (scapula
auto-aim) and the animator moves a translation control.
In the Houdini 22 Limb with the scapula as the clavicle, the IK root (<leg>Root_ik) is a child of the scapula, and
moving the root moved the shoulder without the scapula (the bone came loose from the shoulder). ClavTarget_ctrl does
nothing with clavicleamount 0, and the native auto-clav takes the shoulder out of its rest position.

A version that only rotated the scapula about a fixed pivot, with the shoulder going to the sphere, made the
scapula->shoulder bone stretch and shrink by several centimetres (the chest pulled and the shoulder skin stretched in a
run), and a free hip sphere pulled the hip out of the pelvis.
In the dog the scapula has no clavicle: it slides and rotates over the ribs (thoracic sling). So:

Per front leg, in chest space (s = top of the scapula at rest, o0 = shoulder at rest, L = |o0 - s|):
  * <leg>Root_ik reparented to the chest, levelled in the world (the sphere); the IK shoulder goes exactly to it (r);
  * the top of the scapula slides a fraction SLIDE of how far the sphere moved: p = s + SLIDE (r - o0);
  * the scapula aims at the sphere from p and keeps its rest length: top = r - L normalize(r - p);
  * local of Clav_fk = rest local . T(-s) . minimum rotation (Dihedral o0-s -> r-p) . T(top) (IK mode);
  * in FK mode the scapula comes from <scapula>_fk, now with t promoted so the switch carries the slide.
Per hind leg: <leg>Root_ik loses its t and r links to the parms (the femur head does not leave the acetabulum). To
raise, lower or bring one side of the hip forward, rotate the pelvis.
No backticks in this file (HScript expands them)."""
import apex
import hou

SLIDE = 0.5   # fraction of the sphere's displacement that the top of the scapula follows (0 = rotates only, 1 = translates with it)

node = hou.pwd()
geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]

ev = apex.Graph()
ev.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev.compileProgram()
ev.setParms(apex.Dict())
ev.executeProgram()


def real(name, out="xform"):
    return ev.getNodeOutputData(name, out)


def port(nid, name, out=False):
    for p in (graph.getOutputPorts(nid) if out else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))


def add(name, cb):
    n = graph.addNode(name, cb)
    nodes[name] = n
    return n


def value(name, typ, v):
    n = add(name, typ)
    d = apex.Dict()
    d["parm"] = v
    graph.setNodeParms(n, d)
    return port(n, "value", out=True)


def unwire(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


def mult(name, a, b):
    n = add(name, "Multiply<Matrix4>")
    graph.addWire(a, port(n, "a"))
    graph.addWire(b, graph.addSubPort(port(n, "b"), "b0"))
    return port(n, "result", out=True)


def wire_in(src, nid, name):
    """Wires src into the input name; if the input is variadic (Add, Multiply), into a subport."""
    dst = port(nid, name)
    try:
        graph.addWire(src, dst)
    except Exception:
        graph.addWire(src, graph.addSubPort(dst, name + "0"))


def vec_op(name, cb, a, b, out="result"):
    n = add(name, cb)
    wire_in(a, n, "a")
    wire_in(b, n, "b")
    return port(n, out, out=True)


chest = nodes["chest"]
for S in "LR":
    root, clav, helper = S + "_frontlegRoot_ik", S + "_frontlegClav_fk", S + "_scapula_ik_blend_helper"
    if root + "_aim_dir" in nodes:
        continue
    chestW = real("chest")
    chestInv = chestW.inverted()
    rootRestChest = real(root) * chestInv                       # rest of the control in chest space
    scap = (real(S + "_scapula") * chestInv).extractTranslates()  # top of the scapula in chest space
    shoulderRest = (real(S + "_shoulder") * chestInv).extractTranslates()
    length = (shoulderRest - scap).length()

    # 1) Root_ik child of the chest, same rest
    rn = nodes[root]
    for port_name, origin in (("parent", "xform"), ("parentlocal", "localxform")):
        dst = port(rn, port_name)
        unwire(dst)
        graph.addWire(port(chest, origin, out=True), dst)
    parms = apex.Dict()
    parms["restlocal"] = rootRestChest
    graph.setNodeParms(rn, parms)

    # 2) sphere in chest space (r) and slid top of the scapula (p = s + SLIDE (r - o0))
    ex = add(root + "_aim_explode", "transform::Explode")
    graph.addWire(port(rn, "localxform", out=True), port(ex, "m"))
    sphere = port(ex, "t", out=True)
    moved = vec_op(root + "_aim_moved", "Subtract<Vector3>", sphere, value(root + "_aim_shoulder_rest", "Value<Vector3>", shoulderRest))
    slide = vec_op(root + "_aim_slide", "Multiply<Vector3,Float>", moved, value(root + "_aim_slide_amount", "Value<Float>", SLIDE))
    top_partial = vec_op(root + "_aim_slid_top", "Add<Vector3>", value(root + "_aim_scapula", "Value<Vector3>", scap), slide)

    # 3) direction p -> r, minimum rotation from the rest direction to it, and the top of the scapula at L from the sphere
    aim = vec_op(root + "_aim_dir", "Subtract<Vector3>", sphere, top_partial)
    nrm = add(root + "_aim_normalize", "Normalize<Vector3>")
    graph.addWire(aim, port(nrm, "vec"))
    direction = port(nrm, "normalized", out=True)
    dih = add(root + "_aim_rot", "transform::Dihedral<Matrix3>")
    graph.addWire(value(root + "_aim_rest_dir", "Value<Vector3>", shoulderRest - scap), port(dih, "a"))
    graph.addWire(direction, port(dih, "b"))
    m4 = add(root + "_aim_rot4", "Convert<Matrix3,Matrix4>")
    graph.addWire(port(dih, "result", out=True), port(m4, "a"))
    inset = vec_op(root + "_aim_bone", "Multiply<Vector3,Float>", direction, value(root + "_aim_length", "Value<Float>", length))
    high = vec_op(root + "_aim_top", "Subtract<Vector3>", sphere, inset)
    to_top = add(root + "_aim_to_top", "transform::Build")
    graph.addWire(high, port(to_top, "t"))

    # rotation at the top of the scapula and translation to the new top: T(-s) . R . T(top) (row convention)
    rotation = mult(root + "_aim_pivot", value(root + "_aim_to_pivot", "Value<Matrix4>", hou.hmath.buildTranslate(-scap)),
                port(m4, "b", out=True))
    rotation = mult(root + "_aim_from_pivot", rotation, port(to_top, "m", out=True))
    final = mult(root + "_aim_local", port(nodes[helper], "localxform", out=True), rotation)
    dst = port(nodes[clav], "local")
    unwire(dst)
    graph.addWire(final, dst)

    # 4) scapula FK with t promoted: the IK -> FK switch carries the slide
    sfk = nodes[S + "_scapula_fk"]
    if not list(graph.portWires(port(sfk, "t"))):
        graph.promoteInput(port(sfk, "t"), PARMS, S + "_scapula_fk_t")

    # 5) hind leg: the hip does not leave the pelvis; Root_ik stops reading t and r
    hind = nodes[S + "_hindlegRoot_ik"]
    for port_name in ("t", "r"):
        unwire(port(hind, port_name))

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
