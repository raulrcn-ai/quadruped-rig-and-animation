"""HOUDINI 21 ONLY. In Houdini 22 the stash of apex::sceneanimate does not keep the character (only "animation"), the rig
comes live through the input, and this script finds nothing to swap (verified on Houdini 22).

Swaps the character kept in the stash of an apex::sceneanimate for the one that arrives at the input (the same as
"Reload Scene" / the N key in Animate mode), without touching the keys. The stash keeps a whole copy of each
character (prim "<name>.char" with rig, skeleton and mesh); changes to controls or to the rig graph do not show in
Animate without this. Checks that the channels (frames 1..24) stay the same.
Use in the MCP execute tool: globals={"args": ["/obj/rig/scene_animate1", ...]} (full paths of the sceneanimate nodes).
Leave Animate mode first (the state rewrites the stash when it exits)."""
import hou

A = globals().get("args") or []


def channels(geo):
    clip = [p for p in geo.prims() if p.attribValue("name") == "animation"][0].getEmbeddedGeometry()
    out = {}
    for c in clip.prims():
        for layer in c.getEmbeddedGeometry().prims():
            if layer.type() != hou.primType.PackedGeometry:
                continue
            for ch in layer.getEmbeddedGeometry().prims():
                if hasattr(ch, "eval"):
                    out[(layer.attribValue("name"), ch.attribValue("name"))] = [round(ch.eval(f), 6) for f in range(1, 25)]
    return out


def refresh(path):
    node = hou.node(path)
    src = {p.attribValue("name"): p for p in node.inputs()[0].geometry().prims()}
    stash = node.parm("animation").evalAsGeometry().freeze()
    before = channels(stash)
    done = []
    for p in stash.prims():
        nm = p.attribValue("name")
        if nm.endswith(".char") and nm in src:
            p.setEmbeddedGeometry(src[nm].getEmbeddedGeometry())
            done.append(nm)
    node.parm("animation").set(stash)
    return done, len(before), before == channels(node.parm("animation").evalAsGeometry())


for n in A:
    print(n, "characters %s, channels %d, animation unchanged: %s" % refresh(n))
