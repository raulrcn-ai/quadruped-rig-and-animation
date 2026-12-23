# Quadrupeds: research not yet validated

**Status:** researched. Later, the chain Multi IK → Reverse Foot → IK/FK Blend, Spine and Neck Head were tested on a dog and moved to `references/method/quadrupeds.md` (cases.md, DOG-A). The rest of this page (sliding scapula, Spring/parallel IK, FBIK, bend ratio) is still untested. Read it as a working hypothesis; what works on a real rig moves to `references/method/` with the program version, and what fails is deleted.

Each claim carries its source in brackets:

- `[doc H21]` official installed documentation, Houdini 21.0.792
- `[SideFX forum]`, `[Blender manual]`, `[Autodesk]` official source or vendor forum
- `[forum]`, `[article]` practice reported by third parties
- `[general]` general anatomy knowledge, no source read; check against an anatomical reference
- `[hypothesis]` my own synthesis, to be tested

## 1. Anatomy the rig must respect

**The bones are the same as a human's; proportion and posture change.** `[article: School of Motion]`

| Posture | Stands on | Examples |
| --- | --- | --- |
| Plantigrade | Whole palm and sole | Bear, rabbit, primates |
| Digitigrade | Toes; wrist and ankle in the air | Dog, cat, dinosaurs |
| Unguligrade | Toe tips (hoof) | Horse, deer, cattle |

The classic misreading: on the front leg, the first joint above the toes is the **wrist** (carpus); on the hind leg it is the **ankle** (hock), not the knee. The true knee sits high, close to the belly. `[article: School of Motion]`

Bend direction `[general]`:

| Front | Bend | Hind | Bend |
| --- | --- | --- | --- |
| Scapula | Rotates and slides over the ribs | Hip | Deep, on the side of the pelvis |
| Shoulder | Forward | Knee | Forward, near the belly |
| Elbow | Backward, at the base of the chest | Hock (ankle) | Backward |
| Carpus (wrist) | Forward | Ball of the foot / fetlock | Forward |

**The scapula has no bone linking it to the trunk.** Without a clavicle, it is held by muscle and makes two separate movements: it rotates in the plane of the step and slides over the ribs. In a study with horses the cranio-caudal slide reached 80 mm, and the dorso-ventral slide varies with the gait. `[scientific article, read only through the search summary; check the original]`

**Legs need a bend in the rest pose.** An analysis of 12 animals measured the "bend ratio" (chain length ÷ hip→foot distance): artist rigs average 1.30; automatic rigs sit between 1.02 and 1.15. With the leg almost straight and bones of fixed length, the foot cannot rise without the body sinking, and the walk looks like "a walking table". Artist rigs use 3 joints per front leg and 4 per hind leg. `[article: Cinevva, small sample]`

## 2. How each part is rigged in other tools

### Hind leg (3-bone chain)

Five approaches appear in the sources:

| Approach | How it works | Source |
| --- | --- | --- |
| 3-bone IK + 2-bone IK on top | IK on the whole leg; on top of it, a 2-bone IK and an FK control on the ankle with pivot at the ball | `[forum: Polycount]` |
| IK up to the ankle + foot roll | IK hip→ankle, and the metatarsus treated as the "foot" with foot roll; the ball free on all axes, because it matters more than in a human | `[forum: Polycount]` |
| "Parallel" IK (Rigify `rear_paw`) | 3-bone IK that keeps the 1st and 3rd bones almost parallel. Requires thigh and paw to start almost parallel at rest | `[Blender manual 3.6]` |
| Spring IK (Maya) | Spreads the rotation proportionally among the joints. Needs a rest pose; flips when crossing the pole vector | `[Autodesk]` |
| Double IK | Multi IK hip→foot, plus a second IK knee→foot with the root pinned to the hip, to control the angles | `[SideFX forum]` |

### Front leg

- Rigify `front_paw`: extended IK that limits how much the angle between the 2nd and 3rd bones changes when the control moves. Requires that no bone be parallel to its neighbor at rest. It has a "Heel IK Influence" parameter that decouples the paw rotation from the main control. `[Blender manual 3.6]`
- The front leg reuses the hind leg module with adjustments, for example the pole vector direction. `[Gnomon course, table of contents only]`

### Rules that apply to all four legs

- The IK target sits **outside** the chain it controls. A target that is a child of its own chain is the common cause of a crazy leg. `[forum: Blender Artists]`
- Master control with the pivot between the feet. `[forum]`

### Trunk, neck, tail

- Horizontal spine with spline IK, where chest and pelvis push and pull the middle. `[Gnomon course, table of contents only]`
- The quadruped has **several correction points**, not just one: pelvis and shoulders rise and fall independently according to each leg, and the spine depends on all four. `[article: Brycetown]`
- Scapula with automatic aim (auto-aim) and aim joints for the deformation. `[Gnomon course, table of contents only]`
- Tail and neck: spline IK; a dynamic chain for secondary motion. `[Autodesk]`

### Alternative: Full Body IK

A report of a quadruped rig in Unreal uses FBIK with this arrangement of effectors: 4 feet; 2 shoulders (rising by the smoothed average of the front feet); hip (average of the hind feet); spine center (average of shoulders and hip); head. The legs locked straight; it was solved with stiffness on the thigh and **two passes** of FBIK, the first with the whole chain and the second with only knee and ankle to hit the target. `[article: Brycetown]`

## 3. What Houdini 21 offers

There is no page on quadrupeds in the documentation: a search for "quadruped" returns only Adapt to Terrain and muscles. `[doc H21]`

Components of `apex::autorigcomponent` useful here `[doc H21]`:

| Component | What it does | Note for a quadruped |
| --- | --- | --- |
| **Multi IK 2.0** | IK on a chain with more than 3 nodes; loop over `Segments` | Has `Resist Straight`, `Rigid` (treats joints in a line as a single bone) and `Pole Vector Offset`, which only works with the chain slightly bent |
| **Limb** | IK of exactly 3 joints, with twist, clavicle and IK/FK blend | What we already validated on a humanoid (cases.md, HUM) |
| **Scapula** | Scapula control by look-at, with the target projected onto a surface (`ScapulaRay.shp`) | Requires clavicle **and** scapula joints, and a Limb before it to create the clavicle controls. The example is Otto, a biped |
| **Spine 2.0** | Tangent spline with 4 controls + COG, middle and end; stretch; `Pin Root` / `Pin Tip` | COG is the parent of the spine |
| **Neck Head** | Same as Spine; the end control rotates only the head, the tip control twists the neck along with it | |
| **Spline** | Generic chain | Tail. Already validated on an octopus (cases.md, OCT) |
| **Foot / Reverse Foot** | Heel, ball, tilt, roll; FK/IK toes with `Piano Feet` | Needs a Limb or Multi IK before it. Tags `foot`, `ball`, `ankle`. A joint at the toe tip is unnecessary and gets in the way |
| **Full Body IK** | FBIK with a `weight` point attribute on the joints | Candidate for the effector approach |
| **Twist, Look At, Transform Driver, Joint Rotate Corrective** | Helpers | |

Autorig Builder requirements `[doc H21]`: character facing +Z; primary and secondary axes of the skeleton the same as the node's; unique names; consistent side indicator; scale 1 on all joints; component order matters (Root first).

**Known limitation.** Two autorig components on the same chain conflict: the rig breaks or collapses. A user's explanation is that each component reads the original `Guides.skel`, so the second IK does not start from the result of the first. The SideFX answer (a staff member) was to build the arrangement by hand in a `graph::Template` and insert it with `graph::AddSubnet`, wiring the ports manually. `[SideFX forum, thread "APEX dog leg / multiple IKs"]`

A search summary quotes a SideFX employee saying they knew of no public APEX quadruped rig. I could not open that post; treat it as unconfirmed.

**Divergence to resolve.** The Spine 2.0 doc says that `{segment}` in control names is replaced by the segment name. On an octopus rig (cases.md, OCT), `{segment}` in the Spline's Name field became a literal `_segment_`. It may be a difference between the Name field and the fields of the Driver tab.

### Addendum (still untested)

- **Official chain for a leg with a foot** `[doc H21: reversefoot, ikfkblend, multiik]`: Multi IK (or Limb) → Reverse Foot → IK/FK Blend. Reverse Foot asks for an IK upstream and the tags `L_foot`/`R_foot` (segments), `ankle` and `ball`; `Toe` is created on its own if missing; the default `IK Driven` is `#ik_tip`, a tag that Multi IK puts on the target. It has `Ground Plane Offset` and an abstract tilt/roll control. IK/FK Blend uses the Multi IK's IK as reference and creates the FK chain if it does not exist; this answers the question in attempt B (section 4).
- **Multi IK 2.0** `[doc H21]`: `Rigid` makes the chain behave like a 2-bone IK between the joints with the segment tag; `Resist Straight`; `Pole Vector Offset` only works with the chain slightly bent; `Driven` recommended as `#bind & #<segment>`.
- **Component list of 21.0.792** also includes Delta Mush, Joint Rotate Corrective, Mapped Constraints, Pose Blend, Wrinkle Deform, Groom Deform, Clean and Ulna.
- **Report of a cat and a dog in APEX** `[article: Digital Production]`: FK + Bone Deform + Multi IK with one tag per leg ("works with two, four or twelve legs"); tail as one more IK segment; IK/FK Blend separately; ear animated by a skin control (the ear's primitive group as `Skin Shape Source` in Configure Controls); Reverse Foot cited as the right one for the paws, but not built; switching from cat to dog was only moving the joints. The article gives no parameter values and does not deal with the scapula.
- **Rebelway course, H21, horse** (table of contents only): skeleton by anatomical landmarks in VEX, pseudo-muscles by joints, standard AutoRig components and custom APEX modules for reverse foot, multi-bone blend and shoulder. Confirms that scapula/shoulder usually needs a custom component.

New sources: https://digitalproduction.com/2026/07/01/houdini-rigging-how-i-learned-to-stop-worrying-and-start-loving-apex/ and https://www.rebelway.net/creature-rigging-in-houdini

## 4. Proposed assembly in APEX `[hypothesis]`

Order designed to reuse what already works (Limb, Spline, a Python SOP that edits the graph) and to leave the uncertain for last.

1. **Skeleton.** Front: scapula → shoulder → elbow → carpus → ball → toes. Hind: hip → knee → hock → ball → toes. Every joint with a visible bend at rest; check the bend ratio (target ≥ 1.2).
2. **Hind leg, attempt A: Limb + Foot.** Limb on hip→knee→hock; the metatarsus goes in as the "foot" in the Foot component (ankle = hock, ball = paw). This is the "IK up to the ankle + foot roll" approach, and it uses only components we have already validated.
3. **Hind leg, attempt B: Multi IK 2.0** on hip→knee→hock→ball, with `Resist Straight`. Measure whether the angles stay controllable and whether this component has an IK/FK blend (the Builder doc suggests yes, the component doc does not list it).
4. **If neither gives the "parallel" behavior:** a Python SOP after the Limb that edits the graph, modeled on `examples/houdini/spline_fk_switch_sop.py`. Avoid two components on the same chain.
5. **Front leg.** Limb on shoulder→elbow→carpus, with the scapula in the clavicle role on the Clavicle tab. Test whether AutoClav gives the scapula rotation following the leg.
6. **Scapula slide.** Scapula component with a rib surface as `ScapulaRay.shp`. Question: it asks for clavicle and scapula; a helper joint may be needed.
7. **Trunk.** Spine 2.0 with independent hip and chest controls; Neck Head; Spline on the tail, with the spline/FK switch (`examples/houdini/spline_fk_switch_sop.py`) if it needs to curl.

## 5. What to prove before moving to `references/method/`

- [ ] Rest pose intact with all controls at zero (mm)
- [ ] Foot still on the ground when moving the COG up, down, forward and back
- [ ] Knee and hock do not invert across the whole range of the IK target
- [ ] The same value on L and R gives mirrored movement
- [ ] Which of the attempts (A, B or Python SOP) gives control of the hock angle
- [ ] Scapula: rotates with the leg and slides on the surface without passing through
- [ ] Spine: hip and chest move independently without stretching the mesh
- [ ] Side orthographic image approved by the user in at least 3 poses

## Sources

Official:
- Houdini 21.0.792, installed documentation: `character/kinefx/rigcomponentslist`, `rig_components/multiik`, `limb`, `scapula`, `spine`, `neckhead`, `foot`, `fullbodyik`, `character/kinefx/autorigbuilder`
- SideFX forum, "APEX dog leg / multiple IKs": https://www.sidefx.com/forum/topic/98671/
- SideFX, APEX script graphs: https://www.sidefx.com/docs/houdini/character/kinefx/apexscriptgraphs.html
- SideFX tutorial "Cat Quad-Rigging 04: Hind Leg" (Houdini 16.5, object rig, pre-KineFX): https://www.sidefx.com/tutorials/cat-quad-rigging-04-hind-leg/
- Blender manual, Rigify, Limbs: https://docs.blender.org/manual/en/3.6/addons/rigging/rigify/rig_types/limbs.html
- Autodesk, Spring IK solver: https://help.autodesk.com/cloudhelp/2016/ENU/Maya/files/GUID-695C3AF4-5DA7-4126-B890-3F4CB4F65E96.htm

Forums and articles:
- Polycount, digitigrade leg: https://polycount.com/discussion/comment/2423049
- Blender Artists, quadruped spine and shoulders: https://blenderartists.org/t/quadruped-rigging-examples-for-spine-shoulders/549266
- School of Motion, quadruped anatomy: https://schoolofmotion.com/blog/how-to-rig-quadrupeds-animation
- Cinevva, straight legs in automatic rigs: https://app.cinevva.com/blog/2026-08-19-auto-rigged-animals-straight-legs
- Brycetown, quadruped rigging and animation with FBIK: https://brycetown.substack.com/p/deep-dive-rigging-and-animating
- Gnomon Workshop, "Creating a Quadruped Rig for Production" (paid; table of contents only): https://thegnomonworkshop.com/blog/creating-a-quadruped-rig-for-production
- Study of scapula motion in horses (original not read): https://apps-eprint4-l.ncl.ac.uk/167899

Could not open: Jonathan Persson's quadruped rig page (ArtStation, 403) and the Pixar article on the Elio characters (link moved).
