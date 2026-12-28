# Release checks

This is a record of specific runs on Linux, Python 3.12, FFmpeg, Blender 4.3.2 and Mesa llvmpipe software OpenGL. Timing varies by hardware. No comparison against another engine was run.

| Route | Result |
|---|---|
| Duck farm topic → Kokoro ONNX af_heart → faster-whisper tiny → 8 shots → music, effects, captions and mux | 23.33 s, H.264 with AAC, 1080 × 1920, 24 fps, 560 frames. 134.97 s for render, mix and verification on software GL. No cached frames. |
| Same recording without transcript → faster-whisper base | Detected English, selected the farm and produced 8 shots. Square ink output passed the MP4 checks. |
| Custom JSON | Wind scene with walking actors, rotating turbines and solar panels. Rendered a 16:9 draft. |
| Gallery | 12 animated looks, 576 frames at 24 fps, 640 × 800. Reviewed decoded samples. Separate 2160 × 3840 nature still rendered. |
| Browser | Local Studio tested at desktop and mobile widths. Script planning, a storyboard edit and an MP4 completed. A separate custom upload also played back in Chromium. |
| Remotion | TypeScript compiled. The 560-frame project was exported. A nine-frame Chromium test spanning a data chunk boundary produced H.264 video with AAC audio. |
| Interchange | Blender rendered a still and a short frame stream, loaded a GLB factory with 290 objects and saved an editable scene. Three.js viewer tested with orbit, wireframe and playback. |
| Render-only benchmark | One warm-up then 48 frames at 360 × 640, farm wide orbit. Median build 3.03 ms, median rasterization and readback 18.88 ms. About 45 fps overall on this pass. Encoding, speech, cues and captions excluded. |

The narration's 0.958 match ratio was a script-to-recognizer anchor ratio. It does not measure timestamp error. Audio/video duration difference was 0.00133 s in the farm MP4. Inspect the actual video for pronunciation and timing. The duck story is a stylized diagram. The egg conveyor is illustrative.

The final run passed 40 tests with graphics, Blender and the local Whisper base model enabled. The test suite covers scene determinism, actor feet, timing validation, cap rendering, procedural audio, real rendering, chunk reuse, invalidation, web jobs and simulated API responses. See [test commands](ENGINE.md). Live hosted AI planners, Edge, ElevenLabs, OpenAI speech, OmniVoice and Kokoro PyTorch were not exercised. Kokoro ONNX and Whisper were tested in English. Native Windows and macOS launchers have not been run on those systems. Full 4K video throughput remains unmeasured.
