# Scale and structure: thresholds from the character, not from the dog

The numbers with a unit in this skill (cm, mm, degrees per frame) were measured on specific animals: a dog with the withers at 0.55 m (DOG-A, DOG-B), a goat at 0.76 m (GOAT), small rodents. Copied as they are to another size or another body, they pass what is wrong or flag what is right. On a raccoon with the withers at 0.30 m: a pole "≥ 5 cm outside the skin" went under the floor; a leak radius of 20 cm reached the paw of the chain being tested; `suspicious_angles.py` flagged the rest pose of every leg; the 21°/frame alarm flagged a heel rise that the reference itself showed. Evidence: cases.md, RAC, GOAT, DOG-B.

The rule: **a distance is a ratio of the character's height; a rotation speed is scaled by size and fps; a joint angle is read against the character's own rest pose; a value that belongs to one species is taken from that species, or marked ESTIMATED.**

## 1. Scale card (step 1, as soon as the scale is set: the support check already uses it)

Measure **H** on the mesh at rest, with the ground at 0:
- quadruped: withers height (top of the skin above the scapulae);
- biped: hip height;
- creature with no legs: body length along its axis.

Then run `scripts/common/scale_card.py --H <m> --fps <fps> --out <character>/docs/scale_card.json`. It writes every distance and speed threshold of the skill for this character, each with the ratio and the file that uses it (`--check` also prints the value on the source animal, so you can see the conversion is right: at H = 0.55 it gives the dog's numbers back).

- In the rest of the skill a value is written as `0.09·H (5 cm on the 0.55 m dog)`. Use the number from the card, not the one in parentheses.
- **Distances:** same ratio to H. Raccoon (H 0.30): pole ≥ 27 mm outside the skin, leak radius 109 mm, pivot audit ≤ 6 mm.
- **Rotation speed:** scaled by dynamic similarity. At the same Froude number, times grow with √(H/g) (Alexander & Jayes 1983), so the same angle is covered √(0.55/H) times faster on a smaller animal; per frame, × 30/fps (the dog's values were measured at 30 fps). The dog's ~21°/frame pop becomes ~26°/frame on the same dog at 24 fps, and ~36°/frame on the raccoon at 24 fps.
- **Not scaled:** numerical precision (rest pose, mirror, switch in hundredths of a mm; the gap of the reverse foot at the hock is a length, `rest_residue_ik`), ratios that are already relative (bend ratio, stretch 0.6–1.6, proportions ±15%) and angles of the ROM table (section 3).
- A threshold the card does not list and that carries a unit: convert it the same way (value ÷ H of its case × H), say so, and add it to the card.
- Limits from the scene still win: a pole that the ratio puts below the floor stays above it.

## 2. Joint angles: against the rest pose

A quadruped leg is bent at rest, and each animal by its own amount: measure it on the mesh (the raccoon of case RAC rested at shoulder ~82°, elbow ~71°, knee ~75°, hock ~107°). Absolute limits written for a straight limb flag every pose.

- `suspicious_angles.py` with `rest=` (rest positions): only what grew over the rest (V above +35°, tip above +20°, a zigzag the rest does not have) comes out, plus "inverted": a joint folded to the side opposite to its rest bend (an elbow or a knee bent backwards). A character that turns in the world: pass `trunk=`. Without `rest` the absolute limits stay, for straight-limbed rests (T pose, A pose, tentacle).
- The hard limit of each joint is the ROM table (`method/limits-and-twist.md`, section 3), counted from the rest measured on the mesh.

## 3. Structure card (step 1, with the anatomy table)

The species decides several things that the skill would otherwise take from the dog. Record them in `<character>/docs/scale_card.json` under `"structure"`, each with its source, before step 2. Running `scale_card.py` again keeps this block.

| Decision | What decides it | How to get it |
| --- | --- | --- |
| Foot type, front and hind | plantigrade, digitigrade, unguligrade | `method/anatomy-and-joints.md`, "Foot type"; photos of the animal standing |
| Regions that touch the floor, front and hind | foot type and species | the same; heights measured in the "Support check" (`method/anatomy-and-joints.md`), saved in `support_check.json` |
| Rest angle of the ankle and wrist | the species, not the type: in small plantigrades (raccoon, rat) the shin slants forward with the sole flat; ~90° is human and bear | measure on side photos of the animal standing; the mesh only after it matches |
| Bend ratio target (step 1, generated model) | how the animal stands | joints marked on a side photo of the real animal standing, ratio measured there; dog 1.20–1.30, ungulate near 1.0 |
| Range of motion per joint | the species | order: the species (goniometry, cineradiography); the closest animal with the same foot type and similar size; dog goniometry for a carnivoran; human only for primates. Never tighter than what the reference shows the animal doing: if the reference goes further, an ESTIMATED row widens to it (`method/limits-and-twist.md`, section 3) and the user is told; a measured row does not |
| Gait | the species and the reference | lateral-sequence walk, pace (same-side pairs, as in the raccoon), trot. A pace is right for a pacer and a generator error for a dog (`method/generated-reference.md`, section 5) |
| Body sway and tail sway | gait class and size | angles transfer between animals with the same gait at the same Froude number. With another gait (pace) or no literature: measure from a top or front reference; otherwise use the dog's values marked ESTIMATED and tell the user |
| Number of blocking keys | the phase changes of the feet in the reference | one key per touch and lift-off event plus the extremes; not a fixed number (the dog's 8, the raccoon's 12) |
| Clavicle, scapula pivot, digits per foot | anatomy | `method/anatomy-and-joints.md` §0; `method/quadrupeds.md`, "Skeleton" |

## 4. What to tell the user

In the step 1 table, one line per derived value that changes a decision ("pole at 27 mm, scaled from the dog by the withers"), and every ESTIMATED value. The user can replace any of them; the card is then updated, not the skill.
