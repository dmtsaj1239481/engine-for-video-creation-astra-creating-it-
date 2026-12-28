# Three silent 3D inserts
The two umbrella shots use an original ten-rib canopy with scalloped cloth, spokes, brass tips and a curved wood handle. The fabric is a rigid surface in flight. A procedural shader supplies the wet crossing, atmospheric lights, ripples and streaks. The rising umbrella and reverse rain are deliberate supernatural motion. The background is a stylized insert without a complete navigable street. No character footage is in these shots.

- portrait.mp4 follows the floating canopy at 720 × 1280. Use it in A03 at the peephole or as a cutaway between A01 beats.
- wide.mp4 moves from a high oblique view under the rim at 1280 × 720. Suitable for the older Hina transition in L.
- birthday.mp4 shows eight physical candles and a ninth unsupported inverted flame. Between approximately 2.1 and 2.55 seconds the eight ordinary flames go out. It ends with a close push on the remaining fire. Use the beginning for the count and the extinguishing action under the blow in B03.

All three run six seconds at 24 fps, H.264 in MP4, with no audio. The keyframe timing previews are separate from these shots. Their camera coordinates describe planned character coverage, independent of these insert cameras. Import red-umbrella.glb and cake.glb as geometry in a DCC. Animation and shaders live in the code.

From a writable copy with Python 3.10+, OpenGL 3.3 and FFmpeg on PATH, use the following commands. The render scripts overwrite the corresponding MP4 and GLB in this folder. EGL on Linux is the tested backend. The fallback depends on platform graphics drivers.

```sh
python -m pip install "moderngl>=5.10,<6" "numpy>=1.26,<3" "pillow>=10.4"
python render.py portrait
python render.py wide
python birthday.py
```
