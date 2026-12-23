# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 5-11 (Tests). Does: test bench: evaluates Base.rig with control parameters and returns the world transform of each joint.
# Where it goes: exec before the tests (class Bench).
# Change for a new character: nothing: it is generic (it takes the path of the rig SOP).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Test bench of the APEX rig: evaluates the Base.rig graph of a node with control parameters and returns
# the world matrices of each joint (getNodeOutputData xform). Use: exec with NODE = path of the rig SOP.
import hou, apex, numpy as np

class Bench:
    def __init__(self, path):
        g = hou.node(path).geometry()
        self.prim_rig = [p for p in g.prims() if p.attribValue("name") == "Base.rig"][0]
        self.skel = [p for p in g.prims() if p.attribValue("name") == "Base.skel"][0].getEmbeddedGeometry()
        self.G = apex.Graph(); self.G.loadFromGeometry(self.prim_rig.getEmbeddedGeometry())
        self.G.compileProgram()
        self.joints = self.skel.pointStringAttribValues("name")
        self.rest_world = {}
        for pt in self.skel.points():
            m = hou.Matrix4(hou.Matrix3(pt.attribValue("transform"))); p = pt.position()
            m.setAt(3, 0, p[0]); m.setAt(3, 1, p[1]); m.setAt(3, 2, p[2])
            self.rest_world[pt.attribValue("name")] = m

    def evaluate(self, parms):
        d = apex.Dict()
        for k, v in parms.items():
            d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
        self.G.setParms(d)
        self.G.executeProgram()
        return {j: self.G.getNodeOutputData(j, "xform") for j in self.joints}

def rot3(m):
    return np.array(m.extractRotationMatrix3().asTupleOfTuples())

def ang_rel(ma, mb):
    # angle of the relative rotation between two world matrices
    R = rot3(ma).T @ rot3(mb)
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
