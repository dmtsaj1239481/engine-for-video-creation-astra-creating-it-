# Astra Studio

[**Open in Google Colab**](https://colab.research.google.com/github/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/blob/main/notebooks/PO-ANOYA.ipynb) · [**Download the full repository**](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/heads/main.zip) · [Hinglish guide](START-HERE.md)

## PO ANOYA · 雨を返す傘

[![Rain in Reverse · Hina sees her future self at a crossing](films/PO-ANOYA/05_thumbnails/A01-title.jpg)](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/production/edits/A01-rain-in-reverse.mp4)

[**Play or save Rain in Reverse**](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/production/edits/A01-rain-in-reverse.mp4) · [**13-minute narrated storyboard**](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/production/edits/L-narrated-board.mp4) · [**Eight Japanese MP4s**](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-edits-v1.zip)

A01 is a 62-second, illustrated suspense short with Japanese voice, animated rain, two 3D inserts, captions and sound design. The other six Shorts and long story are voiced animatics with camera notes. The human performances remain illustrated. Read [continuity corrections](films/PO-ANOYA/IDENTITY.md) before final animation.

| Download | Contents |
|---|---|
| [PO ANOYA visual kit](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-kit-v1.zip) | 248 files including 11 silent MP4s, shot lists, scripts, art, GLBs, shaders and sources |
| [Art and boards](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-art-v1.zip) | The artwork and editorial planning subset |
| [Prop motion](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-motion-v1.zip) | Umbrella and cake, 3 original clips and 2 GLBs |
| [Japanese editions](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-edits-v1.zip) | 8 MP4s including Rain in Reverse |
| [Astra engine only](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/astra-studio-v1.zip) | Initial standalone Studio snapshot for a small download |
| [Repository](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/heads/main.zip) | Current engine, showcase, all PO ANOYA editions, editable audio and production code |

**For Muse** read only [the one-shot route](production/README.md#for-muse) for a PO ANOYA edit or [the engine skill](.agents/skills/astra/SKILL.md) for a new scene. [Production and render guide](production/README.md) · [All video and model downloads](production/DOWNLOADS.md) · [248-file art manifest](films/PO-ANOYA/manifest.md).

### Astra showcase

[Duck farm, 1080 × 1920](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/showcase/astra/duck-farm.mp4) · [Twelve looks](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/showcase/astra/styles.mp4) · [Rabbit nursery, 3D shot test](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/showcase/models/warren.mp4) · [Rabbit family GLB](https://raw.githubusercontent.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/main/showcase/models/rabbit-family.glb) · [Scene files](showcase/models)

## The local studio

Make an animated 3D short from a recording, a timed transcript, a script or a topic. Run the studio locally or give an assistant [one short skill](.agents/skills/astra/SKILL.md). The rendering and editing tools work without a coding subscription.

![Studio with the farm preview, input tabs, render settings and style samples](docs/img/dashboard.png)

[Hinglish quick start](START-HERE.md)

## Start here

Install **Python 3.12** and **FFmpeg** including `ffprobe` and the H.264 encoder. Use a machine with OpenGL 3.3 or Mesa EGL. Keep the extracted project in a writable folder.

| Platform | Setup |
| --- | --- |
| Windows | Install [Python](https://www.python.org/downloads/) with the Python launcher and FFmpeg via `winget install Gyan.FFmpeg`. Open a new terminal. Double-click **Start-Windows.cmd**. |
| macOS | With Homebrew, install `brew install python@3.12 ffmpeg`, then run `python3.12 start.py`. |
| Debian / Ubuntu | Install Python 3 with venv, ffmpeg, libegl1 and Mesa drivers. Run `python3 start.py`. |

The launcher creates a private `.venv`, installs the package with audio dependencies and opens [Studio](http://127.0.0.1:8765). **For natural local English narration**, run `python start.py --kokoro` once to download verified ONNX weights, then select **Kokoro**. For a lightweight offline draft use **Automatic** (eSpeak). On first use Whisper needs to download the selected model. Model files stay on the machine. Hosted planning and speech need separate credentials and can cost money.

**Your first cut** — Choose **Voiceover**, drop in an audio file, choose a world and a look, select the spoken language or Auto and click **Plan only**. Inspect the shots, then click **Render storyboard**. For an immediate export choose **Render film** instead. Use a new job for each version. [Dashboard guide](docs/STUDIO.md)

| What you have | How it works |
| --- | --- |
| Voice recording | Keeps the take and uses faster-whisper for word timing. Base is the default. Tiny trades recognition accuracy for speed. |
| Voice + transcript | TXT anchors spelling to recognized speech. SRT, VTT and JSON supply timings. |
| Script or transcript alone | Generates narration via the selected voice. Silent mode preserves timed captions without TTS. |
| Topic | Local selects one of six curated scripts in four language variants. For newly written scripts choose OpenAI, Gemini or an OpenAI-compatible local model. |
| Custom setting | Choose **Custom** with an AI planner to arrange props and create timed shots. Without a planner, use a scene JSON and a script or take. |

## Rendering and interchange

1. **ModernGL** renders the video with twelve looks, instanced geometry, lighting, shadow maps, outlines, camera moves, motion and captions.
2. **Blender Cycles** renders the same geometry using path tracing on CPU. It has its own lighting and materials. It can also save an editable scene.
3. **Three.js** exports a browser viewer with orbit, wireframe, still capture and optional short animated playback. A separate GLB export works offline.
4. **[Remotion and React Three Fiber](adapters/remotion/README.md)** offer a separate Node workflow for opening project motion and audio in Remotion Studio. See the adapter guide for its license and setup.

There are six prepared worlds and a custom stage. The looks change lens, materials, lighting, contours or geometry. Realistic and X-ray are stylized treatments. The anatomy set is a simplified illustration. The models are original procedural work. This release does not ship a photoreal human generator, arbitrary text-to-mesh model, general rigid-body simulator or fluid solver.

![Twelve looks from the animated comparison](docs/img/styles.jpg)

## Command line

Run from the root. Use an unused output folder for each new project. If you prefer manual setup, create a virtual environment and run `python -m pip install -e ".[audio,kokoro]"`. Use `python -m pip install -e .` for the small core without automatic speech recognition.

```sh
python -m astra doctor
python -m astra catalog
python -m astra make --audio take.wav --style ink --world farm --model base --out renders/take
python -m astra make --topic "Build a duck farm" --tts kokoro --music --out renders/farm
python -m astra make --script examples/wind.txt --world custom --assets examples/wind.json --aspect 16:9 --out renders/wind
python -m astra make --transcript examples/space.srt --tts silent --world space --style cinematic --out renders/orbit
```

For a local model, follow [planner setup](docs/DIRECTOR.md) and pass `--world custom --planner openai` with a topic, script or recording. For Edge, OmniVoice, Kokoro, eSpeak, ElevenLabs, OpenAI-compatible speech or your own recording, see [speech setup](docs/SPEECH.md).

```sh
python -m astra make --script examples/farm.txt --out renders/edit --plan-only
python -m astra render --out renders/edit --quality full --fps 30
python -m astra export renders/duck.glb --world farm --time 3
python -m astra export renders/duck.html --world farm --time 3 --seconds 2 --fps 12
python -m astra export renders/frame.blend --project renders/edit --time 3
```

Add `--backend blender --samples 8` to render a movie through Blender. Exports take geometry and camera settings from the project. Press Ctrl+C to interrupt a CLI render. Repeat the same render command to reuse complete four-second chunks. Keep identical options and code for reuse. Supported presets are draft (360p), preview (720p), full (1080p) and 4k (2160p short side). Aspect ratios are 9:16, 16:9 and 1:1. Available rates are 12, 24, 30 and 60 fps.

## Review before publishing

Inspect `video.mp4`, `sheet.jpg`, `report.json` and `captions.srt`. Each job retains editable `board.json`, `words.json`, settings, voice and mix. A report measures timing, decoded-frame contrast and movement, camera motion and audio peaks. Check factual accuracy, pronunciation, occlusion and cuts manually. A good duration match alone cannot prove word-level accuracy.

![Decoded frames from a Kokoro narrated duck farm short](docs/img/duck-farm.jpg)

## For creators and maintainers

- [Small AI prompt cards](astra/prompts/README.md) and [the agent entry point](AGENTS.md)
- [Editable scene format, extension points and test protocol](docs/ENGINE.md)
- [24 additional procedural props](docs/PROPS.md), [renderers](docs/BACKENDS.md) and [verification record](docs/VERIFICATION.md)
- [Credits and boundaries](NOTICE.md)

`python -m tools.showreel looks.mp4` regenerates the twelve-look reel. `python -m scripts.benchmark` measures a fixed 48-frame pass. Neither command sends media to a service.
