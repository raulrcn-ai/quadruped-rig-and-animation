# Python SOP: component tags (s[]@tags, plural) read by the native Root, Spine, Neck, Limb and Foot components.
node = hou.pwd(); geo = node.geometry()
T = {"root": ["root_driven"]}
for n in ("pelvis", "spine1", "spine2", "spine3", "chest"): T[n] = ["spine"]
for n in ("neck1", "neck2", "head"): T[n] = ["neck"]
for S in "LR":
    T[S + "_scapula"] = ["clavicle"]
    T[S + "_shoulder"] = [S + "_frontleg", "clavicle"]
    T[S + "_elbow"] = [S + "_frontleg"]
    T[S + "_carpus"] = [S + "_frontleg", S + "_frontfoot", "ankle"]
    T[S + "_frontball"] = [S + "_frontfoot", "ball"]
    T[S + "_fronttoe"] = [S + "_frontfoot", "toe"]
    T[S + "_hip"] = [S + "_hindleg"]
    T[S + "_knee"] = [S + "_hindleg"]
    T[S + "_hock"] = [S + "_hindleg", S + "_hindfoot", "ankle"]
    T[S + "_hindball"] = [S + "_hindfoot", "ball"]
    T[S + "_hindtoe"] = [S + "_hindfoot", "toe"]
a = geo.addArrayAttrib(hou.attribType.Point, "tags", hou.attribData.String)
for p in geo.points():
    p.setAttribValue(a, T.get(p.attribValue("name"), []))
