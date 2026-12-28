# Working with the same scene in Blender and Three.js

Astra evaluates the mesh and lens at any time in the shot. A mesh uses a right-handed coordinate system with Y up. Each instance has a local triangle buffer, an affine transform and an sRGB surface color. A camera has an eye, target, up vector and vertical field of view in degrees.

| Goal | Output | Dependencies |
|---|---|---|
| Edit individual props, lights or camera in Blender | PNG still and optional editable .blend | Blender with Cycles |
| Make path-traced video frames | PIL RGB images | Blender with Cycles |
| Explore a scene and take snapshots in a browser | HTML with embedded geometry | WebGL 2, modern browser and Internet access to jsDelivr |
| Reuse an asset in Blender or another 3D tool | Self-contained GLB 2.0 | Base Python dependencies |

The exporters carry geometry and transforms. Each renderer has its own lighting and materials. Screen-space effects from the ModernGL shader, voice, sound and captions stay in the video pipeline.

## Export one view

From a Python session at the project root, use the same state for all three destinations.

```python
from pathlib import Path
from astra.scene import evaluate
from astra.blender import render_blender
from astra.gltf import export_glb
from astra.three import export_three

folder = Path("runs/postcard")
mesh, lens = evaluate("farm", 3.0, 1., "wide", "orbit", .5, "miniature", 1.)
export_glb(mesh, folder / "farm.glb")
export_three(mesh, lens, folder / "farm.html")
render_blender(mesh, lens, folder / "farm.png", width=768, height=768,
               samples=32, save_blend=True)
```

The last call also writes `farm.blend`. For an individual asset, build just that asset into an empty mesh.

```python
from astra.mesh import Mesh
from astra.worlds.farm import duck
from astra.gltf import export_glb

model = Mesh()
duck(model, (0, 0, 0), yaw=0., t=0.)
export_glb(model, "runs/postcard/mallard.glb")
```

GLB snapshots include shared triangle geometry, one transform per visible instance, normals and double-sided PBR materials. They contain the chosen pose. Animation controls, a skeletal rig, scene lights and cameras are outside this format adapter.

## Browser motion review

```python
from astra.scene import evaluate
from astra.three import export_three_animation

def frames():
    for i in range(48):
        yield evaluate("factory", i/12, 1., "wide", "orbit", i/47, "miniature", 1.)

export_three_animation(frames(), "runs/factory.html", fps=12)
```

Open the HTML in a recent browser. Drag to orbit and use the mouse wheel to zoom. Dragging pauses playback. Reset restores the director's view on the current frame. Save PNG captures the canvas with a transparent background. The HTML embeds compressed geometry and object poses. It requests Three.js 0.170.0 and OrbitControls from jsDelivr when opened. Browsers with local file restrictions can serve the output with `python -m http.server 8765 --bind 127.0.0.1 --directory runs`. Long clips use substantial browser RAM because the viewer decodes every frame at startup. Use this mode for short motion tests.

## Cycles animation

Install Blender 4.3 or later with Cycles and make its executable available on PATH, or set `ASTRA_BLENDER` to its full executable path. The adapter opens a single background process with factory settings. Mesh instances and materials are reused between frames. Camera and object transforms are evaluated at each input sample, including nonorthogonal triangle transforms. The Python worker does the Y-up to Z-up conversion.

```python
from pathlib import Path
from astra.blender import blender_frames
from astra.scene import evaluate

out = Path("runs/render")
out.mkdir(parents=True, exist_ok=True)
shots = (evaluate("city", f/24, 1., "wide", "orbit", f/23, "miniature", 16/9)
         for f in range(24))
for index, image in enumerate(blender_frames(shots, width=640, height=360, samples=8)):
    image.save(out / f"{index:04}.png")
```

The worker uses CPU Cycles and AgX. Start with 4–8 samples for previews. Use 32 or more to reduce shadow noise in a final still. On builds without OpenImageDenoise, the adapter applies a mild edge-preserving filter to previews with 24 samples or fewer. A saved .blend contains the scene at one time. Rendering that file directly in Blender bypasses this Python filter.

## Check installation

Run `python -m unittest discover -s tests -p test_backends.py -v`. Set `ASTRA_TEST_BLENDER=1` to include a real still, two rendered frames and a GLB import round trip.
