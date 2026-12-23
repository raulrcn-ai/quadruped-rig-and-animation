# Python SOP: spine stretch on by default, and the duplicate controls hidden (same point, same part: SKILL.md, rule 8).
# No backticks in this file.
import apex, hou
node = hou.pwd(); geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {G.nodeName(n): n for n in G.allNodes()}
rep = []
dp = G.getDefaultParameters()
for k in [k for k in dp.keys() if "Stretch" in k and k.startswith("C_spine")]:
    d = apex.Dict(); d[k] = 1.0; G.setDefaultParms(d, False); rep.append("default %s = 1" % k)
# Clav_fk is overwritten by the scapula aim in IK mode; ClavTarget_ctrl does nothing with clavicleamount 0 (template note)
for c in ["C_spineEnd_ctrl", "C_headMain_ctrl", "L_frontlegClav_fk", "R_frontlegClav_fk", "L_frontlegClavTarget_ctrl", "R_frontlegClavTarget_ctrl"] + [sd + f + k for sd in ("L_", "R_") for f in ("frontfoot", "hindfoot") for k in ("_config_roll", "_config_tilt")]:
    if c in nodes:
        pr = G.getNodeProperties(nodes[c]); ctl = pr["control"] if "control" in pr.keys() else apex.Dict()
        ctl["shapeoverride"] = "none"; pr["control"] = ctl; G.setNodeProperties(nodes[c], pr); rep.append("hidden %s" % c)
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(rep))
