---
name: astra
description: Produce a narrated 3D film from a recording, transcript, script or topic with Astra Studio.
---

Work at the root, using the installed Python. Read this file first. Do not load the codebase.

1. Run `python -m astra catalog` for valid world, style and asset names. Use `python -m astra doctor` on a new machine. Pick an unused job path in renders. Prefer the user's exact audio and text. If they only give a subject, write an original spoken script from their brief, checking claims before narration. See astra/prompts/story.md. Local topic mode only chooses a built-in demo.
2. Select one input. Use `--audio take.wav` alone for faster-whisper base, append `--transcript words.srt` if supplied, or use `--script voice.txt --tts kokoro` when local weights are present. For just text, time a new recording. Use remote services only when authorized. If optional weights are missing, a local eSpeak draft can check timing.
3. Choose a fitting set. For new layouts, consult astra/prompts/stage.md and examples/wind.json. Write a small asset list and use `--world custom --assets scene.json`. Compose with primitives. If an essential prop is missing, implement it following astra/prompts/asset.md or disclose the gap. Avoid irrelevant templates.
4. Run `python -m astra make --audio take.wav --style ink --world farm --out renders/cut --plan-only` with the chosen options substituted. Inspect just board.json and the timing source in config.json. Correct the board using the real word times. Keep progress monotone. Never rewrite the voice on a visual revision.
5. Run `python -m astra render --out renders/cut`. Inspect sheet.jpg, report.json and relevant video moments for clipping, timing, legibility, physical continuity and dead air. Adjust and rerun. Use `--quality full` for approved delivery. Return video.mp4, timing source, dimensions, limitations and the job folder. Avoid claiming checks you did not run.
