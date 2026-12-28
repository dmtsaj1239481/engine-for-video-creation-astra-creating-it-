# Engine map

For a film request use the short [skill](../.agents/skills/astra/SKILL.md). Open one subsystem at a time for changes.

| Task | Module | Contract |
| --- | --- | --- |
| Inputs and job artifacts | astra/pipeline.py | Durable, independent project directories |
| Voice and timing | astra/speech.py | 48 kHz mono PCM16 and {w,s,e} words in seconds |
| Topic and cut points | astra/director.py | Ordered word indices resolved against speech |
| Model-designed layout | astra/stage.py | Validated asset list and continuous shot coverage |
| Scene and camera | astra/scene.py | Pure mesh and camera at time t |
| Geometry and assets | astra/mesh.py, astra/assets.py, astra/worlds | Local XYZ triangles, normals, transforms and sRGB |
| Backend | astra/render.py, astra/glsl/ | OpenGL instancing, shadow, material and screen passes |
| Mix and captions | astra/mixer.py, astra/captions.py | Procedural sound, voice ducking, RAQM text and SRT |
| Review | astra/quality.py, astra/pipeline.py | Frame count, audio/video duration, sample sheet, warnings |
| Browser | astra/web.py, astra/static | Single local job queue. API accepts files and data only. |

## Design a custom stage

The stage is a circular green platform of radius 4.9. Units are relative. X points right, Y up, Z toward the viewer. Anchor props at their feet. Place tall scenery toward negative Z. Keep the hero near the camera target. Select focus wide, left, right, center or front. Camera moves include wide, close, orbit, overhead, track and low. The [wind example](../examples/wind.json) uses a farmer walking with a dog, turbines and tracking solar panels.

```json
[
  {"type":"windmill","pos":[-1.2,0,-1],"motion":"pop","duration":0.5},
  {"type":"farmer","pos":[-2,0,1],"to":[2,0,1],"motion":"walk","duration":4},
  {"type":"box","pos":[2,0,-1],"size":[1.5,1.2,1.5],"color":"#ffae43","motion":"drop","start":1}
]
```

- Only type is required. Use `python -m astra catalog` to discover exact names. Every asset is procedural. Up to 128 items are allowed.
- Optional position, destination, object size, rotation and angular velocity are three-element arrays named pos, to, size, rot and spin. Rotations use radians about X, then Y, then Z. Spin is radians per second. Scale is a positive number.
- Start and optional end are absolute seconds. Duration controls the move. A prop persists at the destination until end or the last frame. Motion may be hold, move, walk, pop, drop, rise, bounce or float. Bounce uses analytic arcs. Walk needs an actor and destination. Fast trajectories can slide. Use the speed table in worlds/actors.py.
- Color is a six-digit RGB hex string for primitives, gear, tower, car and plate. Detailed props carry their own palettes. A compound silhouette can use multiple primitives.
- Set assets in board.json to change the stage without paying for a new take. Each shot needs start, end, camera, focus, sfx, progress and a caption summary. Rendered captions use words.json. A true preview_complete briefly shows the finished farm before the build.
- For a new asset, add a function in worlds/props.py with the asset decorator and an honest dimension hint. Render at rest and in motion. Add a geometry test in tests/test_props.py. A new prepared world needs FOCUS anchors, build(), matching cue vocabulary, narration templates, UI options and a camera test.

## World guide

| World | Visual vocabulary |
| --- | --- |
| farm | Pond fills, ducks arrive, fence and barn appear, feeder dispenses grain, eggs roll down a conveyor |
| factory | Parcel belt, gears with linked angular speed, timed arm, control panel |
| nature | Alpine stream, trees, cabin and waterfall |
| city | Street, park, towers and cable bridge with traffic |
| anatomy | Simplified rib cage, lungs and beating heart. Bones view hides the foreground organs. |
| space | Stylized rotating Earth, stars, Sun, Moon and rocket. Sizes and distances are illustrative. |

![Asset study](img/props.jpg)

## Validation

Install test dependencies with `python -m pip install -e ".[audio,kokoro,test]"`. Run `python -m unittest discover -s tests -v`. Set ASTRA_TEST_GL=1 for real rendering and cache invalidation, ASTRA_TEST_BLENDER=1 for Cycles and ASTRA_TEST_ASR_MODEL to a local faster-whisper model directory for transcription. Omitted integration tests report skips. Use a consistent renderer, resolution and machine when comparing timing. Run `python -m tools.gallery` after a look changes.

Inputs and output directories may contain private recordings. Keep them outside Git. Use a fresh name for each job. Keep source data separate from generated files. Only run trusted local scripts and models. The dashboard is for a single local user. No background upload or publication is part of a render.
