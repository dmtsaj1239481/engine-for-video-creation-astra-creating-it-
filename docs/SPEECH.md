# Voice and timing

Run from the repository root with FFmpeg on PATH. Add these options to a new project.

| Input | Options |
| --- | --- |
| Recording | `--audio take.wav --language auto --align whisper --model base` |
| Corrected text | `--audio take.wav --transcript script.txt --language hi` |
| Timed captions | `--audio take.mp3 --transcript cues.srt` |
| Local speech | `--script script.txt --tts kokoro --voice af_heart` |
| Silent preview | `--transcript words.json --tts silent` |

Audio wins over TTS. A transcript overrides script text. A new synthetic reading uses fresh timings. To preserve supplied times, pair subtitles with their recording or use silent mode.

## Local recognition

Run `python -m pip install -r requirements/audio.txt` for faster-whisper and the optional Edge client. Whisper downloads the selected model on first use. Choose tiny for speed or base for multilingual recognition. Use `--language hi`, `ur`, `en` or `auto` as appropriate. CPU int8 is the default. For compatible Nvidia systems, set `ASTRA_ASR_DEVICE=cuda` and `ASTRA_ASR_COMPUTE=float16`. Use `HF_HUB_OFFLINE=1` once models are cached.

- Auto alignment uses supplied timings first, then Whisper, then eSpeak word events if available, finally estimated timing for known text. Check speech.source and speech.warning in config.json.
- `--align whisper` requires recognition on spoken projects without supplied times. Audio alone always requires recognition.
- `--align estimate` distributes known words by length and punctuation. Use for drafts.
- With a script, matched words anchor the spelling and unmatched words interpolate. Below 25% matches the alignment is rejected. Review unusual names, numbers and mixed languages.

Use UTF-8 TXT, SRT, VTT or JSON. Multiword subtitles preserve cue boundaries and estimate times within the cue. Overlapping cues are rejected. For exact timing, supply sorted JSON words in seconds.

```json
[{"w":"Dig","s":0.2,"e":0.5},{"w":"here.","s":0.55,"e":1.1}]
```

JSON also accepts words or segments containers, word/start/end in seconds and text/startMs/endMs in milliseconds.

## Local narration

**Kokoro ONNX** was tested on CPU with af_heart. To install, run

```sh
python -m pip install -r requirements/kokoro-onnx.txt
python scripts/get_kokoro.py
```

Choose `--tts kokoro`. The downloader verifies SHA-256 for both files under `.venv/models/kokoro` (121 MB). For another folder pass `--dir PATH` and set `ASTRA_KOKORO_MODEL` and `ASTRA_KOKORO_VOICES` to the full file paths. Optional `ASTRA_KOKORO_SPEED=1.09` and `ASTRA_KOKORO_THREADS=2` adjust pace and CPU use. [Weights](https://huggingface.co/hexgrad/Kokoro-82M) are Apache 2.0. [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) is MIT. Weights stay outside version control.

**Kokoro PyTorch** uses the same provider if ONNX files are absent. Install kokoro with its platform dependencies. Choose af_heart for English or hf_alpha for Hindi.

**OmniVoice** uses the [official CLI](https://github.com/k2-fsa/OmniVoice). Install matching PyTorch and torchaudio, then `python -m pip install omnivoice` in a separate environment. Point ASTRA_OMNIVOICE_BIN at its omnivoice-infer executable. Choose `--tts omnivoice --language en --voice "female, British accent"`. Voice is an optional design instruction. ASTRA_OMNIVOICE_MODEL overrides the default model.

**Auto** and **espeak** use offline eSpeak NG. Install espeakng-loader for native word events or the system espeak-ng executable for drafts.

## Network narration

Remote services receive text and may charge. Keep credentials in the environment.

- `--tts edge --voice ur-PK-UzmaNeural` uses Microsoft Edge. Check `edge-tts --list-voices`.
- `--tts openai --voice alloy` uses OPENAI_API_KEY and defaults to tts-1. Compatible servers accept ASTRA_TTS_BASE_URL such as http://127.0.0.1:8880/v1, ASTRA_TTS_MODEL and optional ASTRA_TTS_API_KEY. Custom endpoints never receive the default OpenAI key.
- `--tts elevenlabs` uses ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID or `--voice`, and optional ELEVENLABS_MODEL. Observe provider text length limits.

## Sound

voice.wav is a 48 kHz mono speech stem. mix.wav is stereo, with the same duration. Set each shot’s sfx to pop, thud, whoosh, ding, splash, click or none. `--no-sfx` disables cues. `--music` adds an original eight-bar score ducked under speech.
