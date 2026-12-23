# Animation methods under test (METHOD UNDER TEST)

**Status: nothing here is a rule.** Methods that helped in a single case, or that changed together with other rules, with no separate effect. Apply them when they fit, measure the same numbers and record them in the character's case. What is confirmed in a second case, preferably another body or another action, moves up to `method/blocking.md` or `method/polish.md`; what fails leaves this file.

Origin: two walk tests of a quadruped, in two sessions. Evidence: cases.md, ROD-H.

## 1. Two controls that move the same part do not swap roles in the middle of a motion

Promoted to a rule, confirmed on a second rig: `method/polish.md`, "One pivot per phase, one turning at a time", with the evidence and the measurement.  Evidence: cases.md, ROD-B.

## 2. Check stalls before showing

- **What it is:** speed of the extremity joints every 1/8 frame, against the ground (without the treadmill), only in the stretch in the air. For the valleys, the real swing: the tip moving ≥ ~3 mm/frame against the ground, without the first and last frame (height does not find the swing: the tip can rest a few mm above the base). Stall = a valley below ~35% of both neighboring peaks.
- **Evidence:** in one session it found the small hitches that were visible on playback. The other session did not run it and ended with 3 stalls in the swing, which only the outside measurement found. Evidence: cases.md, ROD-H.
- **To move up:** a second case where it finds the defect before anyone sees it on playback.

## 3. Reference time by content time, in every measurement

- **What it is:** generated video with a double step (`method/generated-reference.md`, section 6) does not have its content on a uniform time scale. Every criterion that compares the animation with the reference converts the file frame to content time, as the marking already does. Jumps and near-repeated frames of each video: the video-check script (`method/generated-reference.md`, section 5).
- **Evidence:** a bend criterion built on a uniform scale compared mismatched frames and penalized versions that were right.

## 4. Upscale the reference before marking

- **What it is:** 2x upscale of the video before marking (any upscaler that does not move the image); 4x did not help more. Check that it does not move the image: downscale it back and measure the PSNR and the offset (in one case, < 0.1 px). Blur remains: upscaling does not invent the blurred part.
- **Evidence:** the marking jitter of the extremity dropped by half, but together with the new marking rules, and the effect cannot be separated. Evidence: cases.md, ROD-H.
- **To move up:** mark the same stretch with and without upscale, by the same criterion, and compare the neighbor-frame jitter and the number of low-certainty points.

## 5. Skeleton map on the rest frame

- **What it is:** when the 1st frame of the reference is the print of the rig (`method/blocking-special-cases.md`, "Reference generated from a print of the rig"), project all the joints and the special controls on it, in a single image, before marking the rest: left and right side in different colors, close-ups of the extremities with numbered joints. On that frame the map is exact: it shows where each joint sits inside the shape and the distance from each boundary to the joint.
  - First confirm that frame 1 really is the print, by the IoU of the color mask (`method/generated-reference.md`, section 5, starting point ≥ 0.8): a generator with a weak first-frame guide redraws frame 1, and the map comes out of place.
- **It is not** overlaying the skeleton on every key; only on that frame. A strongly rotated limb needs the second calibration frame (`method/generated-reference.md`, section 7).
- **Evidence:** both sessions used it, for the frame-1 calibration and to anchor an extremity hidden by the rest-pose shape. There is no number for its effect alone.
