# Astra Studio

Install the engine and dashboard dependencies following the repository README. In the same Python environment, run

```sh
python -m astra doctor
python -m astra studio
```

Open [127.0.0.1:8765](http://127.0.0.1:8765). Keep the terminal open during renders. Choose a different port or job folder with `--port 9001 --root ./films`. Run one server per folder. The server binds to loopback for personal use. It has no account system. Keep it off the public internet and use trusted local files.

## Make a first film

1. Choose **Script**. Try “A duck swims away. Build a fence around the pond. Now the flock can stay together.”
2. Select **Farm**, **Miniature**, **Draft**, and **24 fps**. The style gallery shows real sample stills from different sets. Selecting a look changes the rendering treatment. The **World** menu selects the actual set.
3. For a quick test without a voice service, set **Narration** to **Silent**. Open **Settings** to choose word timing, sound effects or an instrumental score.
4. Choose **Plan only**, then **Edit storyboard**. Play from each shot boundary and change the focus, camera move or sound cue. Advanced JSON also lets you adjust timings. Shots must cover the recording without gaps. Progress must stay level or increase.
5. Press **Render storyboard**. The new job keeps the recording and settings. You can return to the earlier version in **Library**.
6. Watch the MP4 and check cuts, framing, captions and audio. **Save MP4** downloads the video. Use the contact sheet, word timings and report for review.

**Render film** runs the plan and render stages together. Start with Draft before trying higher resolutions. The dashboard uses the standard GL renderer. The CLI offers additional renderer and export controls.

## Other starting points

| Input | What to supply |
|---|---|
| Topic | A short brief. Local mode selects a prepared script for a supported world. To generate new writing, configure a planner or bring your own script. |
| Script | Exact narration to synthesize. Choose provider and language. In Settings, enter a provider-specific voice identifier if required. |
| Voiceover | A recording. Add a timed transcript to use existing word times or use local Faster Whisper. Select the spoken language or Automatic. |
| Transcript | An SRT, VTT, JSON or TXT file. Choose a voice or use Silent. Check supplied timings against the actual narration. |

The combined upload limit is 150 MiB including form data. Audio accepts WAV, MP3, FLAC, OGG, AAC, Opus, M4A, WebM or MP4. The recording provides audio only.

Read [speech](SPEECH.md) and [direction](DIRECTOR.md) for provider setup. Run the server from a shell with the required environment variables. Keep credentials out of scripts, voice IDs and uploads. External planning and speech services require explicit confirmation and may charge for use. Recognition or local speech packages can download model files on first use.

## Jobs and recovery

The queue runs one render at a time. Closing the tab leaves jobs running while the server stays up. **Library** lists prior plans and renders. Open a job to see its log or stop it. Retry creates a new job and may repeat synthesis or planning. If a storyboard already exists, prefer editing and rendering it to retain the recording.

Each job stays in `studio-jobs/<job-id>/`, including the original inputs, metadata, log and generated `run/` directory. Keep private recordings out of version control. To reclaim space, stop the server and remove only job folders you no longer need. Interrupted jobs remain in Library. To resume with the same cached chunks, use the original project path from the job log.

```sh
python -m astra render --out studio-jobs/JOB_ID/run
```

To refresh the sample images from source, run `python -m tools.gallery` from the repository root. This replaces the bundled JPGs.

## Custom set

The Custom world accepts an optional JSON upload. With the local planner, supply both assets and a script, recording or transcript. For the wind demo use examples/wind.json. With an AI planner, leave the asset upload empty so the model can design the set using the available asset types. Check the actual staging and edit positions through the storyboard JSON when needed. [Asset reference](ENGINE.md)
