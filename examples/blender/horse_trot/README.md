# Horse trot in Blender: the input files

The two configs and the marks that produced one in-place trot (18 frames at 30 fps, horse 1.65 m at the withers, Blender 5.2). They are a template: joints, limits and waves belong to that horse. The mesh is not included.

| File | What it holds |
| --- | --- |
| `character.json` | bones, joint points, hoof pivots, limits, loose pieces (used by every script) |
| `step.json` | cycle, speed, events and phases per leg, hoof and coffin angles, trunk waves, tail, range table, polish settings |
| `marks.json` | per frame: joint in the video, `[x px, y px, certainty]` |
| `regions.json` | boxes of skin (thigh, breast, elbow) for `region_skin.py` |
| `image.json` | px per metre and the same joints on the still picture of the standing character |

Order, from the skill folder (`B` = `blender -b`, `P` = `--python-exit-code 1 --python scripts/blender`, `E` = this folder):

```
B clean.blend P/build_rig.py -- E/character.json rig.blend bones.json
B rig.blend P/skin_quadruped.py -- E/character.json skin.blend
python scripts/common/step_ref.py E/character.json E/step.json E/marks.json E/image.json ref.json
B skin.blend P/paw_test.py -- E/character.json E/step.json ref.json paw_test
B skin.blend P/control_shapes.py -- E/character.json shapes.blend
B shapes.blend P/step_keys.py -- E/character.json E/step.json ref.json blocking.blend blocking anim_trot_blocking
B blocking.blend P/clip_check.py -- E/character.json E/step.json ref.json anim_trot_blocking check.json --frames keys
B blocking.blend P/step_keys.py -- E/character.json E/step.json ref.json polish.blend polish anim_trot_polish
B polish.blend P/clip_check.py -- E/character.json E/step.json ref.json anim_trot_polish check.json --sub 4
B polish.blend P/region_skin.py -- horse anim_trot_polish E/regions.json regions_out.json
```

`clean.blend` holds one welded mesh with the name in `character.json` (`"mesh"`), feet on z = 0, facing -Y (`references/blender/rig-build.md`, stage 1).
