# Houdini: joint orientation

Rules: `method/orientation.md`. In 22, apply `kinefx::orientjoints::2.0`, without a wrangle; `scripts/houdini/orient_convention.vfl` and the Rig Doctor belong to 21.

## Axis letters

Bone **X** (+X on L, −X on R), bend **Z**, third **Y = Z × X**. +Y on the shoulder gives abduction. Root and cog in the world: `xzy` (rord 1).

Verified (Houdini 22.0.466): on the Electra test geometry (`testgeometry_electra::2.0`, output 1, Capture Pose) by script: X aims at the child on every joint; R = `(x, −y, −z)` of the L rows (0.000); Z on the plane normal in the arm, leg, spine, fingers and foot; Y on the palm normal and, on the foot, toward the sole; root = identity, pelvis with X up.

## Mirror

R rows = `(x, −y, −z)` of the L rows: **the same value on all three axes** mirrors; in the range-of-motion table, R repeats the sign of L.

## Apply

### Orient Joints 2.0 (Houdini 22)

Defaults forward = X, up = Y; per operation `overridefwdvector`, `overrideupvector`, `leafoperation = copyfromparent`.

| Chain | Operation | fwd | up | world up |
| --- | --- | --- | --- | --- |
| Legs, one operation per trio, in order | Plane | (±1,0,0) | (0,0,1) | — |
| Pelvis, spine, chest, neck, head, jaw | World Up | (1,0,0) | (0,0,1) | (1,0,0) |
| Tail (same side as the spine) | World Up | (1,0,0) | (0,0,1) | (1,0,0) |
| Ears | World Up | (±1,0,0) | (0,0,1) | (0,0,±1) |

- `Plane` with up (0,0,1): Z on the normal (0.999–1.000); R with fwd (−1,0,0) already comes out mirrored.
- **Several children** (default "Closest to Parent"): `multichildoption = index`, `multichildgroup` with the candidates (`@name=neck1 @name=head_end`). **`multichildincludeoutsidegroup = 1`** if the child belongs to another operation (wrist → MCP of the middle finger); with 0 the node aims at the first child without warning (the wrist ended up aiming at the thumb). Evidence: cases.md, ROD-H.
- Pelvis, cog, root: `rootonly`, one operation per joint, `rootsourcefwd`/`rootsourceup` = `world` (X from (0,1,0), Z from (1,0,0)).
- **Wrist and fingers:** wrist in its own World Up operation, group wrist + middle finger, `multichild` index on the middle finger, local up (0,1,0), world up = palm; fingers with world up = −palm (−Z closes); R by (px, −py, −pz). The mistake to avoid: wrist as the tip of the trio, and fingers in World Up with the world Y. Evidence: cases.md, ROD-H (first rig / rebuild).
- **Chain in one direction** (`method/orientation.md`): `Plane` puts Z on each trio's normal, which flips sign where the leg changes direction. After Orient Joints, a wrangle rotates 180° around X every joint whose Z ended up opposite to the chain (on a quadruped: Z toward world +X on the four legs, the trunk and the tail) and recomputes the local (`kinefx::computetransform`, Local from World). Audit: dot of Z and of Y with the parent's. Plantigrade paw: the same rule, without the Y/Z flip used before. Evidence: cases.md, GOAT.
- Tail: earlier rigs used world up (−1,0,0), opposite to the spine (+Z curled it toward the belly); on them, keep it. With (1,0,0), +Z raises the tail. Derived from the axes and from the goat's audit; measure it on the next rig.
- Audit: `examples/houdini/h22/audit_axes.py`.

### Houdini 21

`scripts/houdini/orient_convention.vfl` (Detail wrangle, loops by name with `setpointattrib`, names from a humanoid test rig: `hips`, `spine1`, `L_hip`, `L_index1`…; adapt) and `scripts/houdini/orient_audit.py` (`audit(path, chains)`: axis that aims at the child and normal to the plane, per joint).

## Pitfalls

Rig Doctor "reorient to child" only sets the aim (+Z); the roll is left arbitrary.
