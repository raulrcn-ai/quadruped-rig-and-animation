"""Helpers to write keys into an APEX Scene Animate stash (the 'animation' parm),
the same place the animate state keeps them:
    /animation/default.clip/_<char>_Base  -> ChannelPrims '<parm><comp>'
Slopes given to set_channel are per frame; ChannelPrim slopes are per second.
After commit, read the keys back and compare them with the requested ones, the switch channels included
(method/blocking.md, E5)."""
import hou


def _packed(geo, name):
    for prim in geo.prims():
        if prim.attribValue("name") == name:
            return prim
    return None


def ensure_animation(node, template_node, ikfk):
    """Give node's stash an /animation folder copied from template_node, with the keys of every character cleared
    (Clip.clear_all). ikfk: the value of every IK/FK switch channel, as in clear_all.
    A node that already has an /animation folder is left as it is (its keys may be the user's): returns None.
    Otherwise returns {character: [channels that still carry the template's keys]}: scales, toggles and other channels
    that are neither rotation nor translation. Set or clear those by hand."""
    root, stash = hou.Geometry(), node.parm("animation").eval()
    if stash is not None:                      # a new node has no stash at all
        root.merge(stash)
    if _packed(root, "animation") is not None:
        return None
    src = hou.Geometry(); src.merge(template_node.parm("animation").eval())
    folder = _packed(src, "animation")
    if folder is None:
        raise RuntimeError("%s has no /animation in its stash to copy" % template_node.path())
    src.deletePrims([p for p in src.prims() if p.attribValue("name") != "animation"])
    root.merge(src)
    node.parm("animation").set(root)
    anim = hou.Geometry(); anim.merge(folder.getEmbeddedGeometry())
    names = [p.attribValue("name") for p in _packed(anim, "default.clip").getEmbeddedGeometry().prims()]
    left = {}
    for char in [n for n in names if n.endswith(".char_Base")]:
        clip = Clip(node, char)
        clip.clear_all(ikfk)
        left[char] = sorted(n for n, ch in clip.existing.items()
                            if ch.keyFrames() and n[-3:-1] not in ("_r", "_t") and not n.endswith("ikfk_x"))
        clip.commit()
    return left


class Clip:
    """Open the default clip of one character for editing; commit() writes it back."""

    def __init__(self, node, char=None):
        """char: the character's packed name in the clip ('_<Scene Add Character node>.char_Base').
        None = the only '*.char_Base' in the clip (the name follows the node's name, so never assume the default)."""
        self.node = node
        self.root = hou.Geometry(); self.root.merge(node.parm("animation").eval())
        self.anim_prim = _packed(self.root, "animation")
        if self.anim_prim is None:
            raise RuntimeError("%s has no /animation in its stash: call ensure_animation first" % node.path())
        self.anim = hou.Geometry(); self.anim.merge(self.anim_prim.getEmbeddedGeometry())
        self.clip_prim = _packed(self.anim, "default.clip")
        self.clip = hou.Geometry(); self.clip.merge(self.clip_prim.getEmbeddedGeometry())
        names = [p.attribValue("name") for p in self.clip.prims()]
        if char is None:
            found = [n for n in names if n.endswith(".char_Base")]
            if len(found) != 1:
                raise RuntimeError("pass char=: characters in the clip %s" % found)
            char = found[0]
        self.char = char
        self.char_prim = _packed(self.clip, char)
        if self.char_prim is None:
            raise RuntimeError("character %r not in the clip; there is %s" % (char, names))
        self.chans = hou.Geometry(); self.chans.merge(self.char_prim.getEmbeddedGeometry())
        self.existing = {p.attribValue("name"): p for p in self.chans.prims()}

    def clear_all(self, ikfk):
        """Every transform channel back to rest (one key of 0 at frame 1); scales untouched.
        ikfk: the value of every IK/FK switch channel ('*ikfk_x') in this clip, in the rig's convention (handoff record).
        Required: a clip keyed in FK left with the switch at the IK value plays in IK with no warning."""
        switched = []
        for name, ch in self.existing.items():
            if ch.keyFrames() and name[-3:-1] in ("_r", "_t"):
                ch.destroyKeys(-1e9, 1e9)
                ch.insertKey(1.0, False); ch.setKeyValue(1.0, 0.0); ch.setKeySlope(1.0, 0.0)
            elif name.endswith("ikfk_x"):
                ch.destroyKeys(-1e9, 1e9)
                ch.insertKey(1.0, False); ch.setKeyValue(1.0, float(ikfk)); ch.setKeySlope(1.0, 0.0)
                switched.append(name)
        return switched

    def channel(self, name):
        ch = self.existing.get(name)
        if ch is None:
            ch = self.chans.createChannelPrim()
            ch.setAttribValue("name", name)
            self.existing[name] = ch
        if ch.keyFrames():
            ch.destroyKeys(-1e9, 1e9)
        return ch

    def set_channel(self, name, keys):
        """keys: list of (frame, value, slope_per_frame or None for flat)."""
        ch = self.channel(name)
        for f, v, s in keys:
            ch.insertKey(float(f), False)
            ch.setKeyValue(float(f), float(v))
            ch.setKeySlope(float(f), float(s or 0.0) * hou.fps())
        return ch

    def set_curve(self, name, keys):
        """Polish: keys = list of (frame, value, slope_in, slope_out), slopes per frame, all the keys of the channel.
        Writes Bezier segments whose handles give the cubic of blocking_lib.curve (references/houdini/animation.md,
        "Key API"). Equal slopes = smooth key; different ones = touch or lift-off."""
        ch, fps = self.channel(name), hou.fps()
        for f, v, _, _ in keys:
            ch.insertKey(float(f), False)
            ch.setKeyValue(float(f), float(v))
        for i, (f, v, s_in, s_out) in enumerate(keys):
            near = [abs(keys[j][0] - f) for j in (i - 1, i + 1) if 0 <= j < len(keys)]
            before = f - keys[i - 1][0] if i > 0 else (near[0] if near else 1.0)
            after = keys[i + 1][0] - f if i + 1 < len(keys) else (near[0] if near else 1.0)
            for slope, gap, half in ((s_in, before, hou.keyHalf.In), (s_out, after, hou.keyHalf.Out)):
                per_second = float(slope) * fps
                ch.setKeySlope(float(f), per_second, half)
                ch.setKeyAccel(float(f), gap / 3.0 / fps * (1.0 + per_second ** 2) ** 0.5, half)
            ch.setSegmentType(float(f), hou.segmentType.Bezier)
        return ch

    def commit(self):
        self.char_prim.setEmbeddedGeometry(self.chans)
        self.clip_prim.setEmbeddedGeometry(self.clip)
        self.anim_prim.setEmbeddedGeometry(self.anim)
        self.node.parm("animation").set(self.root)
