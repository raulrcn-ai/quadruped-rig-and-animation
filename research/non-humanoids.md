# Non-humanoids (wings, snakes, insects, tentacles): research not yet validated

**Status:** researched. Nothing here was tested in Houdini, except what points to `references/method/creatures.md` (the octopus, validated: cases.md, OCT). What works on a real rig moves to `references/method/` with the program version.

Source of each claim in brackets: `[doc H21]` official installed documentation (21.0.792); `[Blender manual]`, `[Autodesk]`, `[SideFX forum]` vendor source; `[forum]`, `[article]` third parties; `[hypothesis]` my own synthesis.

Source coverage was uneven: good for long chains, weak for wings and insects. The gaps are listed at the end.

## 1. Think in modules, not species

A report from a studio that built several creature rigs in Epic's modular system says the same modules (animal spine, neck, tail, "double knee" leg) served different bodies, and that the **tail module was reused for the wing fingers** of a dragon. `[article: LinkedIn post, via search summary]`

Translation to APEX `[hypothesis]`: almost any creature breaks down into four kinds of piece, each with one component.

| Piece | Examples | APEX component |
| --- | --- | --- |
| Long flexible chain | Tail, neck, tentacle, snake body, wing finger | Spline 2.0 (+ spline/FK switch) |
| Articulated limb with 3 joints | Arm, simple leg | Limb |
| Articulated limb with 4+ joints | Insect leg, digitigrade hind leg | Multi IK 2.0 |
| Trunk | Spine with two support points | Spine 2.0 |

The loop over `Segments` in Multi IK and Spline repeats the same setup for each tag, so 8 legs or 8 tentacles are a single component. `[doc H21]`

## 2. Long chains: tail, tentacle, snake

What is already validated is in `references/method/creatures.md`. Additions from the research:

- **Animate the curve, not the bones.** In spline IK the pose comes from the curve controls. In an Autodesk tutorial the snake is driven by two controls, one at the head and one at the tail, which also give the joints' up vector. `[Autodesk, old doc]`
- **Body length is the central problem.** Bones are incompressible: if the curve changes length, the tail tip swings when the head moves. Reported solution: split the body into two chains with two curves, with stretch on only in the head part, at the cost of one more control at the joint. `[forum: Blender Artists]`
- **IK runs last.** To apply other constraints after it, copy the result to a second chain. `[Blender manual]` In APEX the equivalent is what we already do: the Spline writes to `xform` and anything extra goes in by rewiring the chain.
- **Curl with a single control.** Rigify's `simple_tentacle` has an "automation axis": the following controls copy the rotation of the previous one, so rotating the base curls the whole chain. `[Blender manual 3.6]` Useful as an idea for a "curl" control over the octopus FK chain. `[hypothesis]`
- **Secondary motion.** A dynamic curve driving the spline IK, so the tail swings on its own. `[Autodesk]` A meerkat rig used different spline settings on the back and on the tail. `[article: The Rookies]`

## 3. Insect and arachnid legs

- **Spring IK** (Maya) exists for this: it keeps the angles between joints proportional, so the bend spreads along the leg. It needs a rest pose and flips when the chain crosses the pole vector. `[Autodesk]`
- **In Houdini, chains of 3 to 4 joints tend to straighten.** A user reported that the KineFX solver forces the joints to go straight and that `Resist Straight` had no visible effect. `[SideFX forum, user report]` In an older thread about a spider leg (object rig, before KineFX), the advice was: the rest angles matter, because the bones need to know where to return; use angle limits and dampening; build a test chain of 4 or 5 bones first. `[SideFX forum]`
- **Lock a knee on demand** in a 3-bone chain: the question has been asked, and the old solution was two IK chains with a skeleton blend. `[SideFX forum, no confirmed answer]`
- **Procedural walk.** The model of the Spider Walker add-on (Blender): the body motion is the input; the foot positions are derived from it against the scene geometry; the result is baked to normal keys. `[article: Digital Production]` Houdini has the KineFX Adapt to Terrain 2.0 SOP. `[doc H21, title only; I did not read the page]`
- **Foot lock on agents.** A foot that returns to its original position instead of the nearest ground point: the lock channel never goes back to zero, and the target only resets on entering a new support region. `[SideFX forum]`

## 4. Wings

**Bat and dragon (membrane).** The wing is an arm with very long fingers.

- Arm with IK/FK and fingers as chains; the tail module works for the fingers. `[article: LinkedIn post]`
- A reported alternative: curves that drive the three rotation axes of the wing. `[article: The Rookies]`
- IK on the fingers helps when the wing flexes a lot, with some loss of control. `[forum: Polycount]`
- Pixar describes, for the manta of a character in Elio, IK/FK controls that move "ghost limbs", over which a spline is fitted that deforms the mesh, with an animatable sine wave on the edge for secondary motion. `[technical article, read only through the search summary]`

**Bird (feathers).** A single practical source, from a forum:

- One bone per feather, with an aim constraint; secondaries grouped or separate, depending on the control wanted.
- A rotation limit on the forearm and a stretchy bone from the hand to the shoulder imitating the ligament, so the wing folds like the real one. `[forum: Blender Artists]`
- In Houdini, the Groom Deform component attaches a feather groom to the animated skin. `[doc H21, list description only]`

## 5. Whole-body coordination

A creature with several supports has several correction points: each pair of legs raises and lowers its own stretch of the trunk. IK per limb solves each leg in isolation and leaves the coordination to the animator; Full Body IK solves the whole skeleton and respects limits. `[article: Brycetown]` The APEX Full Body IK component uses a `weight` point attribute on the joints and a list of driver joints. `[doc H21]`

## 6. Gaps

- No official source on wing or insect rigs in APEX.
- Bird wings: only one forum source. Production material on feather layers and folding is missing.
- Snake: nothing on sliding along a path (path constraint) or on ground contact.
- Not consulted: Rigging Dojo, the iAnimate creature course (paid), the documentation of Epic's animal modules (the search found only the general page).
- The Pixar article and the report on Epic's modules were read only through the search summary.

## 7. What to prove before moving to `references/method/`

- [ ] Multi IK 2.0 on a 4-joint leg: stays bent at rest, does not straighten, does not invert
- [ ] One Multi IK with `Segments` covering 6 or 8 legs
- [ ] Long chain with stretch in only one stretch: the tip stays still when the base moves
- [ ] Curl control over the FK chain
- [ ] Membrane wing: Limb on the arm + Spline on the fingers, folding without the membrane passing through
- [ ] Full Body IK on a body with several supports

## Sources

Official:
- Houdini 21.0.792, installed documentation: `character/kinefx/rigcomponentslist`, `rig_components/multiik`, `spine`, `fullbodyik`
- Blender manual, Rigify, Limbs: https://docs.blender.org/manual/en/3.6/addons/rigging/rigify/rig_types/limbs.html
- Blender manual, Spline IK: https://docs.blender.org/manual/en/dev/animation/constraints/tracking/spline_ik.html
- Autodesk, Spring IK solver: https://help.autodesk.com/cloudhelp/2016/ENU/Maya/files/GUID-695C3AF4-5DA7-4126-B890-3F4CB4F65E96.htm
- Autodesk, dynamic chain with spline IK: https://help.autodesk.com/cloudhelp/2017/ENU/Maya/files/GUID-39BDA542-9C26-48E3-B7A1-FC3983FFBECE.htm
- Epic, Modular Control Rigs: https://dev.epicgames.com/documentation/en-us/unreal-engine/modular-control-rigs-in-unreal-engine
- SideFX forum, spider leg: https://www.sidefx.com/forum/topic/69097/
- SideFX forum, agent foot lock: https://www.sidefx.com/ja/forum/topic/100403

Forums and articles:
- Blender Artists, snake with spline IK: https://blenderartists.org/t/snake-rig-with-spline-ik/1168060
- Blender Artists, bird wing: https://blenderartists.org/t/bird-wing/417919
- Polycount, wing fingers: https://polycount.com/discussion/comment/1247851
- The Rookies, creature rigs: https://www.therookies.co/entries/37823
- Digital Production, Spider Walker: https://digitalproduction.com/2026/08/28/spider-walker-automates-multi-leg-animation/
- Brycetown, FBIK on a quadruped: https://brycetown.substack.com/p/deep-dive-rigging-and-animating
- Pixar, rig of the Elio characters (link moved, not read): https://graphics.pixar.com/library/ElioCharsRig/paper.pdf
