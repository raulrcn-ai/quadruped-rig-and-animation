# Video reference generated from the rig: camera, capture suit and references (METHOD UNDER TEST)

**Status: method under test.** Two rounds on a small rodent walking on all fours, one rendered from Houdini and one from Blender, with three generators (section 8); later, trots of a raccoon (sections 6 and 8). The first round was approved, and this path is followed while it is being confirmed. On each new character: follow it, measure the same numbers and record them in the case. What is confirmed becomes a rule in `method/blocking.md`; what fails leaves this file. Nothing here is certain. Evidence: cases.md, ROD-H, ROD-B.

Applies to video **generated from a print of the rig** (`method/blocking-special-cases.md`, "Reference generated from a print of the rig"), when the marks will become bone angles. For filmed video (not tested yet) or another source, only the checks that do not compare with the print apply (sections 5 and 6). The print, the camera and the render come from the rig's program (what changes per program: section 9). What depends on the generator (inputs, guide strength, frame rate) is in section 8. **Which generator is the user's choice:** `SKILL.md`, rule 9.

**Two scripts do the repeated work. Run them instead of writing your own:**
- `scripts/houdini/reference_print.py`: the suit, the studio and the four views (sections 1 to 3), with the position of every joint in pixels and the colors of the legs (`print.json`, `legs.json`). About 20 s. In Blender it is still to be written (section 9).
- `scripts/common/video_check.py`: the checks of sections 5 and 6, the footfalls and the crops of the legs with a ruler. About 10 s per video. `python -I video_check.py <video> <out> --print print_left.png --legs legs.json`, then `--crops 49,53,57` for the paws of the frames you will mark.

What they leave to you: looking at `sheet.jpg` and `legs.jpg`, and the marking (section 7).

## 1. Camera: near-orthographic profile

- Action in the plane of the body (walk, run, jump forward): side camera, low (a few degrees above the ground), with a long lens (tele), pulled back in proportion to the focal length to keep the framing and the px scale of the short camera.
- **Why:** in a near-orthographic profile, the angle read on the image is already the bone's angle, with no depth to rebuild. In 3/4, the direct reading is off by several degrees and the stance paw comes out displaced (the 3/4 "leg plane" pushed the paws forward in the blocking). Evidence: cases.md, ROD-H.
- **Cost:** the far side shows less, and even less with a higher camera. The references make up for it (section 4).
- Action out of the body plane (turn, look aside): use the view that shows the motion and decompose into the animal's axes (`method/blocking-special-cases.md`, "Oblique view").

## 2. Start pose: the rig's rest pose, with support checked

- The print starts from the rest pose the animation will use, not from the pose of another animation.
- **Support measured on the skin before the render:** every paw that should be on the ground touches it, within `stance_gap` (scale card). A paw that floats is not planted through the IK to hide it: it goes back to the support check (`method/anatomy-and-joints.md`), which says whether the model, the leg or the paw is wrong.

## 3. Capture suit (palette only for the reference render)

- **One color per leg**, far from the body color and from the other legs. **Segments of the same leg separated by a brightness step** (~0.2 or more): compressed video keeps brightness at full resolution and color at half, and a hue-only boundary blurs. **Measure the step in the render**, in bands along the leg, not in the palette: light from above and the belly shadow eat it. Below 0.2, darken the upper part or give it its own light. Verified (Blender 5.2.2): the near hind leg measured well below the palette step in the render. Evidence: cases.md, ROD-B.
- **Paw in a new color that contrasts with all the legs, never white** (white vanishes in the light and blends with a light ground). **Toes in the color of their own leg**, so the paw says which leg it belongs to. **Hoofed animal: `--hoof`**, each cannon in a dark tone of its own leg. The cannon is long and the four cross in the trot; one color for all of them mixes near and far legs up when the points are marked.
- **Nothing smaller than ~6 px** at the video resolution: it vanishes in compression. A small mark needs a ring or an area around it (e.g. dark eye with a light ring on the skin).
- **Far-side leg with its own fill light** (separate object, light only on it), otherwise the belly shadow wipes it out. How in each program: section 9.
- **Palette in screen values (sRGB)**, converted to the renderer's color space. Without converting, in a linear renderer the color comes out washed and the brightness steps shrink (section 9).
- **Which face gets which color:** the nearest bone, on its own side of the body. The edge then falls on the joint. Cutting by the weights left the elbow and the knee without an edge on two rigs whose thigh and upper arm hardly win any skin. Tail, head and ears follow the weights. Evidence: cases.md, RAC.
- **When switching programs, calibrate the light against the approved print:** render the same view and compare the pixels (ground, wall, strip, shadow, body, one leg color) before generating.
- **A hue the generator swaps leaves the palette** (in one case, cyan turned green in one generation and blue in another). Test the palette in one video and measure the color per limb before adopting it.
- **Extra marks that held:** tail in light/dark rings, **one ring per rig segment** (the boundary falls on the joint), with an anti-aliased edge (not by the heaviest face; interpolated color, section 9; check that stair-stepping does not become a false boundary); a dark strip along the middle of the back; eye; nose tip; each ear in the color of the front leg on the same side, with the inner side lightened (it says whether the camera sees the ear from inside or outside).
- **Known limits:** a suit cut by the weights has its edges 1–2 cm off the joints: calibrate boundary → joint on the print (`print.json` has the joints in pixels). A diagonal boundary (thigh) always leaves the knee at medium certainty. Shoulder and hip have no mark of their own. A paw that lifts fast blurs.

## 4. Generation

- **Start from the settings that already worked for this user with this generator** (`<character>/docs`, section 8); with a new generator, from this section. The first generation changes only the character. Then change one variable per generation, and two generations with no gain close that hypothesis. Evidence: cases.md, RAC (4 videos spent varying the references instead of repeating the recipe).
- **The same print as the first and last frame** (`method/blocking-special-cases.md`, "Reference generated from a print of the rig"). Where the generator has a guide strength, use full strength, so the 1st frame matches the print (section 5). For each generator: section 8.
- **Generator that accepts a loose reference image** (outside the video frames): **three references of the other sides**, in the same pose, suit and studio: the opposite profile and the two front 3/4 views. In the prompt, a sentence saying they are the same animal seen from the other sides and that each leg, paw and mark keeps their color, also when coming out from behind the near leg.
  - Without references, the far leg took the near leg's color when it went back. With a single 3/4, the generator swapped the near leg's color for the far one's.
  - With all three, the color was right in 2 of 3 generations; in the 3rd, the references took over the start of the video (another view and a cut). That is why section 5 checks every video. Evidence: cases.md, ROD-H.
  - **The references taking over the video is the most common failure mode** (2 good out of 5 across both rounds, section 8): plan on cutting out the good stretch and propose 3 generations, not 2 (each with its price and the user's ok: `SKILL.md`, rule 9). To be tested: whether the profile references pull the view change more than the 3/4 ones (one round with only the two 3/4 views, or with all three on one sheet).
- **Keyframe-only generator** (every image is pinned to a video frame): no views of the other sides, because pinned to a frame they make the video show that view there. Only first = last frame, and **the color of each leg described in the prompt** (which the prompt with references avoids on purpose). Expect the far leg to swap color, as without references, and check it by section 5.
  - To be proven: the reference sheet (the three views in a single image), if the generator gains a reference mode for it.
- Asking for natural motion in the prompt did not change the generator's rhythm (section 6).
- **Wait for each generation in one call** (the longest timeout the tool allows), not in short polls, and take the gait from `<character>/docs/research/` instead of searching it again: `method/token-budget.md`. Evidence: cases.md, RAC.

## 5. Check each video before marking

`scripts/common/video_check.py` measures all of this except the far leg taking the near leg's color, which you look for on `legs.jpg`. Tried on four videos of three animals: it matched the reading made by hand on the fox (same stride, first and last frame), found a cut planted at frame 71, and told a wall that scrolls evenly from a cut. Evidence: cases.md, FOX, RAC, GOAT.

- **The period is measured on the colors.** The plain difference between frames cannot tell the left leg from the right one, and gives half a cycle.
- **Its footfalls are a draft.** They come from the lowest point of each color: with the toes in another color (a hoof, a dark paw) the script says so, and the touches are read on `legs.jpg`. The name of the gait is to be confirmed on the sheet too.

- **Is the 1st frame the print?** (same view, same pose). If not, discard.
  - Measure: IoU of the color mask of frame 1 against the print, starting point **≥ 0.8**. Verified on the first-round videos: an approved video scored well above it and a rejected one far below. Evidence: cases.md, ROD-H.
  - A first-frame guide with less than full strength lets the generator redraw frame 1 (section 8).
- **Still camera:** a strip of light and mid gray squares (no black) on the wall, above the character, measures slide, scale and tilt per frame (slide below ~1 px is fine). In profile, the wall/ground line alone does not show the side slide.
- **Cuts and view changes: from the wall jump and from the color mask against frame 1**, not only from the mean difference between neighboring frames. Wall jump: phase correlation on the strip (or on the wall without the animal), frame by frame; more than ~3 px between neighbors is a cut or a dissolve.
  - Verified on a first-round video where the references took over the start and the view changes: the mean difference flagged nothing, because the change was a dissolve of ~4 frames. The wall flagged it, with large slides and several jumps above 3 px. The 1st frame also gave it away (low IoU). Evidence: cases.md, ROD-H.
  - On the approved video, the same script reported a still camera and the regular jumps and near-repeated frames of the double step (section 6).
- **Color per limb on every frame:** px of each color, the color of one leg in place of another. The automatic count does not catch the far leg swapping with the near one (same screen region): check it on the crops (the per-leg sheets).
- **Footfall sequence against the real animal** (`method/quadrupeds.md`, "Walk from generative video", item 5): one generator walked in a pace with an animal that walks in a lateral sequence (section 8).
- **Physics** (`method/blocking-special-cases.md`, "Physics of the reference"): generated video slides the paw in stance; measure it and join it in the polish (`method/polish.md`, "One ground for all contacts").

## 6. Generator rhythm (double step)

- **The double step belongs to a generator, not to every generated video** (which ones: section 8): the content comes out at a different rate from the file's, with a frame thrown away at a fixed interval, sometimes followed by a near-repeated frame. Always measure it, on the frame-to-frame change inside the animal's box (mean absolute difference, or optical flow):
  - **Main test: autocorrelation of the change** (mean removed) at lags 2 to 6 frames. A double step is a peak at its interval: ≥ 0.5 and above both neighbouring lags. Evidence: cases.md, RAC (0.84–0.87 at lag 4 on 4 of 4 videos; a threshold of one case, to be confirmed on the next ones).
  - **Second signal only:** jumps above ~1.8 × the median change. On the same 4 videos this threshold missed the double step the autocorrelation showed.
  - With no double step, mark directly on the file frame.
- The prompt does not fix it. To mark, convert the file frame to content time; to watch it smooth, recreate the missing frame by interpolation.
- In the neighbor-frame check (`method/blocking-special-cases.md`, "A mark looks wrong"), a near-repeated frame checks nothing: use the other neighbor.

## 7. Mark the skeleton by the capture suit

The suit only helps if each joint is read on its own color boundary, with each leg's whole chain marked, on all four. A marking that only followed the skill came out simplified: no limb base, no paw boundaries and almost nothing on the far side. Evidence: cases.md, ROD-H.

**Points per leg, from the body to the tip (5 on each leg, on all four):**

| Point | Front leg | Hind leg | Where to read it on the suit |
| --- | --- | --- | --- |
| 1. base | shoulder | hip | center of the upper (dark) part of the leg, next to the body; medium certainty, no mark of its own |
| 2. middle joint | elbow | knee | dark → full leg color boundary. Elbow at the back end of the boundary (the elbow points back); knee at the front end (it points forward). A slanted boundary leaves the knee at medium certainty |
| 3. wrist / ankle | wrist | ankle (hock) | leg color → paw color boundary. On the hind leg, the ankle is the top of the foot, at the back |
| 4. knuckle | hand (base of the toes) | ball | paw color → toes boundary (the toes have the leg's color) |
| 5. tip | toes | toes | tip of the toes (nails do not count) |

**Body, head and tail, in the same frame:**
- **Spine:** along the dark strip on the back: withers (above the shoulders), mid back and sacrum (above the hip). The line of the strip gives the curve of the back.
- **Tail: by fraction of length from an anatomical root** (the valley in the rump/tail outline + the offset to the 1st segment measured on frame 1): midline by a polynomial with robust rejection, one point every 1/N of the length (N segments of nearly equal length). The rings only check it, and only when the number of rings = the number of segments. Verified (Blender 5.2.2): reading by the rings made the index jump near the low-contrast base, and a root at a fixed image column slid between keys; the fraction-of-length method cut the jumps by an order of magnitude. Evidence: cases.md, ROD-B.
- **Head:** eye (center of the dark area), nose tip and tip of each ear; the light or dark side of the ear says whether it shows its inner side.

**How to mark:**
- **No point at a fixed image column:** always on a landmark that moves with the part (boundary, valley in the outline), plus the offset measured on frame 1.
- Zoomed crop 3x with a grid in px of the original frame (a line every 10 px, a label every 50), one leg at a time, from base to tip. Coordinate read on the grid, not estimated on the whole image.
- Certainty per point: high (sharp boundary at the point), medium (slanted or blurred boundary, or a point with no mark of its own), low (hidden, guessed). A point that is hidden still gets a mark, from anatomy and its neighbors, as in `method/blocking.md`, E2; it is never `high`, so no check depends on it. Far leg: mark everything that shows; the rest comes from the mirror or from the neighbors (E2).
- **Calibrate boundary → joint on frame 1:** the first frame is the print in a known pose (confirmed by the IoU in section 5). Project the rig's joints through that camera, measure in px the distance from each boundary to the true joint, and apply that correction to the marks of every frame before turning them into angles.
  - **Also calibrate on a second frame with the limb well rotated** (mid stance, extremity standing up) and use the correction of the most similar pose, or interpolate by the segment angle: when the limb rotates, the boundary slides over the joint. A fixed frame-1 correction rotated with the bone left some joints outside the extremity; with two poses, none. Evidence: cases.md, ROD-H.
  - **Check that each corrected joint falls inside its own limb's mask** (that limb's color, not the whole animal's). The neighbor-frame check does not catch this error.
  - **Joint at the end of the limb from the boundary between the limb color and the extremity color**, not by "the highest and furthest-back point", which failed with the extremity standing up.
- A mark that looks wrong goes through the neighbor-frame check (`method/blocking-special-cases.md`, "A mark looks wrong"), with the same criteria. Not every mark of every key.

## 8. The generator: the user's choice, and what to learn about it

**Which one is the user's decision** (`SKILL.md`, rule 9): ask, or research the current options if they have none. The skill recommends no generator; the notes below say what to ask of one and what to watch for.

**What this method needs from it:**
- first and last frame given as images (the print closes the loop);
- better, loose reference images besides the frames (section 4, "loose reference image"); without them, the keyframe-only path of section 4;
- a still camera, 16:9, 5 s or more. 480p was enough to mark by; no audio.

**Find out before the first generation**, in its documentation: how the first frame, the last frame and the references are passed; whether a frame guide has a strength (use the full one: a template's default may be lower, and the generator then redraws the 1st frame); whether it rewrites the prompt by itself (turn that off); the frame rate it writes; how long one generation takes, for a single wait of that length (`method/token-budget.md`, rule 4); the price.

**What was seen in the three generators tried**, as failure modes to look for in any other. Evidence: cases.md, ROD-H, ROD-B, RAC.

| Seen | In | What to do |
| --- | --- | --- |
| Double step: a 24 fps file with the content at ~30 fps and 1 frame in 5 thrown away, one jump every 4 frames | 1 of 3 | section 6 |
| The references take over the video: a cut to another view, or a start on the wrong profile | 1 of the 2 that took loose references (3 of 5 videos) | section 5; use the good stretch |
| The gait is not the one asked for: a gallop came out as a trot, a trot as a walk or a pace | 2 of 3 | check the footfall phases before anything else |
| A color bleeds onto the near front leg for a few frames | the keyframe-only one | mark that leg on the clean frames |

- **Do not spend a second generation on the gait** when it is a documented one (walk, trot, gallop of the species in `docs/research/`): take the footfalls, the stride time and the speed from the research, and from the video only what still reads (body attitude, head, tail). The timing of a video in another gait is not used (`method/blocking-special-cases.md`, "Physics of the reference"). Two trots built on researched footfalls passed the blocking review in one round each. Evidence: cases.md, RAC.
- **Prompt with loose references:** say that they show the same animal from the other sides and never become frames of the video.
- **Write down what worked** (generator, version, settings, seconds per generation, failure modes) in `<character>/docs`: the next clip starts from there.

## 9. Reference render per program

- **Houdini:** `scripts/houdini/reference_print.py`. The OpenGL ROP shows `Cd` without conversion. Light on the far legs by light mask. Evidence: cases.md, ROD-H.
- **Blender:** the color attribute is linear and becomes sRGB at output: convert the palette to linear. Light on the far legs through emission 0.3 in a second material, only on the faces of the legs on the side away from the camera, swapped for each view. A suit painted per face in the color attribute comes out stair-stepped (~10 px at 720p, ~4 px at 480p, on the tail rings and the shoulder and thigh boundaries; front leg, foot and toes clean): paint per vertex with interpolated color, or by smoothed distance to the bone in a texture, or subdivide only for the render.
- Verified (Blender 5.2.2): without converting, the palette came out washed; converted, it matched the Houdini print within a few values. The > 0.3 weight threshold on humerus and thigh added faces to the leg and made the elbow boundary show in profile. The light was calibrated against the approved Houdini print with a sun and a weak ambient; Houdini's OpenGL shadow has almost no ambient. Evidence: cases.md, ROD-B.
