"""Controls the animator sees: creates rig_c08_controls (apex::configurecontrols) after
rig_c06_ikfk and wires it into input 1 of rig_scene_add (input 0 is the scene and stays empty).
An earlier controls node (rig_c07_foot_controls), if there is one, stays in place, disconnected.

Workflow step: 5 (FK controls) and 10 (controls and limits). Houdini 21 model; the 22 configurecontrols
node has the same interface, only the control names change.
New character: set NET, the group names (they follow the autorig components) and the sizes in CONFIG.
Check: the controls show in Animate with the right shape, colour and size for the character's scale.
How to load and run the examples: examples/houdini/h22/README.md.

Rules (Houdini 21 docs: preparingskeletons, multiik/reversefoot/fktransform Shape, configurecontrols):
- IK = translation shapes, solid or boxes, on the paw and on the hip/shoulder; FK = rings around the bone.
- L blue, R red, centre yellow. FK a lighter tone than IK on the same side.
- Sizes in metres from the shape library (scale 1): ball 0.10; box_wires/ball_wires/circle_wires 0.125;
  cross_wires 0.25; torus 0.146 in the XZ plane; star 0.10. circle_wires lies in the XY plane: r = 0 90 0
  turns it into a ring around the X axis (all joints aim down X; on the R side down -X, the ring is the same).
- Ankle_ik is levelled to the world and sits at the hock/carpus: the shape moves down to the paw with t (local = world).
args: [optional hip_dir]. Runs in Houdini (the MCP execute tool)."""
import hou

NET = hou.node("/obj/char_rig")  # change to your rig network
L_IK, R_IK, C_IK = (0.1, 0.45, 1.0), (1.0, 0.18, 0.12), (1.0, 0.85, 0.1)
L_FK, R_FK, C_FK = (0.45, 0.75, 1.0), (1.0, 0.55, 0.5), (1.0, 0.92, 0.45)
RING = (0, 90, 0)


def sides(pattern, ik=True):
    """Expands {S} into L and R with the colour of each side."""
    return [(pattern.format(S="L"), L_IK if ik else L_FK), (pattern.format(S="R"), R_IK if ik else R_FK)]


CONFIG = []   # (group, shape, t, r, s, colour)
def add(group, shape, t=(0, 0, 0), r=(0, 0, 0), s=1.0, color=C_IK):
    CONFIG.append((group, shape, t, r, s if isinstance(s, tuple) else (s, s, s), color))

# Root: flat ring under the body (s=7.2 gives ~90 cm; scale it to your character)
add("Main", "circle_wires", r=(90, 0, 0), s=7.2, color=C_IK)

# IK paws: solid ring (torus) flat on the ground, around the paw. Ring of 9 x 12 cm.
for g, c in sides("{S}_frontfootAnkle_ik"): add(g, "torus", t=(0, -0.075, 0.035), s=(0.62, 1.5, 0.82), color=c)
for g, c in sides("{S}_hindfootAnkle_ik"): add(g, "torus", t=(0.005, -0.155, 0.023), s=(0.62, 1.5, 0.82), color=c)
# Foot pivots (rotation only): star on the ball, larger cross on the heel, toe and tilts
for part in ("front", "hind"):
    for g, c in sides("{S}_" + part + "footBall_ctrl"): add(g, "star", s=0.3, color=c)
    for g, c in sides("{S}_" + part + "footBallRot_ctrl"): add(g, "ball_wires", s=0.3, color=c)
    for piv in ("Heel", "Toe", "TiltA", "TiltB"):
        for g, c in sides("{S}_" + part + "foot" + piv + "_ctrl"): add(g, "cross_wires", s=0.1, color=c)
# Root and pole of the leg IK
for leg in ("front", "hind"):
    for g, c in sides("{S}_" + leg + "legRoot_ik"): add(g, "box_wires", s=0.35, color=c)
    for g, c in sides("{S}_" + leg + "legPolevec_ik"): add(g, "ball_wires", s=0.25, color=c)
    for g, c in sides("{S}_" + leg + "leg_ikfk_pos"): add(g, "circle_wires", r=(90, 0, 0), s=0.45, color=c)

# Leg FK (shows in FK mode): ring around the bone
for j, sc in (("hip", 0.6), ("knee", 0.45), ("hock", 0.35), ("shoulder", 0.6), ("elbow", 0.45), ("carpus", 0.35)):
    for g, c in sides("{S}_" + j + "_fk", ik=False): add(g, "circle_wires", r=RING, s=sc, color=c)
# Body FK
for g, c in sides("{S}_scapula", ik=False): add(g, "circle_wires", r=RING, s=0.7, color=c)
for i, sc in enumerate((0.5, 0.46, 0.42, 0.38, 0.34, 0.3, 0.26), start=1): add("tail%d" % i, "circle_wires", r=RING, s=sc, color=C_FK)
for g, c in sides("{S}_ear1", ik=False): add(g, "circle_wires", r=RING, s=0.35, color=c)
for g, c in sides("{S}_ear2", ik=False): add(g, "circle_wires", r=RING, s=0.28, color=c)
add("jaw", "circle_wires", r=RING, s=0.5, color=C_FK)


def build():
    # input: the IK/FK switch if it exists, otherwise the last component
    c06 = NET.node("rig_c06b_ikfk_switch") or NET.node("rig_c06_ikfk")
    add_n = NET.node("rig_scene_add")
    n = NET.node("rig_c08_controls") or NET.createNode("apex::configurecontrols", "rig_c08_controls")
    n.setInput(0, c06)
    n.setPosition(c06.position() + hou.Vector2(0, -1.2))
    n.parm("controls").set(len(CONFIG))
    for i, (grp, shape, t, r, s, col) in enumerate(CONFIG, start=1):
        n.parm("control_group%d" % i).set(grp)
        n.parm("use_shapeoverride%d" % i).set(1); n.parm("shapename%d" % i).set(shape)
        n.parm("use_shapeoffset%d" % i).set(1); n.parm("mode%d" % i).set("override")
        n.parmTuple("t%d" % i).set(t); n.parmTuple("r%d" % i).set(r); n.parmTuple("s%d" % i).set(s)
        n.parm("use_color%d" % i).set(1); n.parmTuple("color%d" % i).set(col)
    add_n.setInput(0, None)
    add_n.setInput(1, n)
    return n


if __name__ == "__main__" or True:
    node = build()
    print("rig_c08_controls:", len(CONFIG), "groups; rig_scene_add inputs:",
          [i.name() if i else None for i in NET.node("rig_scene_add").inputs()])
