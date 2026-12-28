# Why the results can differ

## What we can verify
This project used OpenAI's image generation tool for the cast, sets, props, boards and cover art. It was supplied the relevant cast sheets again for each related board. Editorial typography, cut timing and silent MP4 assembly were done separately. The three original 3D inserts use Python, mesh geometry, ModernGL shaders and FFmpeg. The host reported Mesa llvmpipe. Astra is production code. It has no learned visual weights of its own.

There is no matched Muse output, execution trace, model identifier, prompt log, training record or cost benchmark in the brief. I cannot determine why the owner's particular Muse results looked weaker. I have no access to private training corpora, exact training recipes, reward weights, serving internals or comparative benchmarks for these shots. Claiming that a particular training source or secret prompt explains the difference would be guesswork. A finished reference image and a procedural mesh renderer exercise very different skills. A beautiful concept frame does not prove a model can animate the character consistently.

## What to test first
A plausible cause is that an agent must invent a face, rig, composition, lens, lighting and action simultaneously. Cheap primitive meshes, uniform lighting, a generic orbit or missing references will show through even with a strong planner. Test one cause at a time on the same 48 frames. Score the opening silhouette at 160 px, facial identity, hand contact, lighting direction, camera motivation and continuity. Compare a single uncontrolled prompt to a pinned reference, then add a fixed camera and finally a reusable mesh. Inspect failures at first, contact and last frame. Record wall time, actual input and output tokens and the revisions needed. A paid account alone establishes none of these results.

## One-shot starter for a small model
Copy only this paragraph and the referenced files for A01 beat 8. Replace the names for the next shot.

> Use Hina.png, her row of LOCK.md, A01/K03.png and the single CSV row with beat 8. Reuse the same Hina rig, brass clip material and raincoat. The small crescent must slip from her left temple. Start on fingertips just shy of contact, touch, release, then let the pin leave the frame. Her eyes follow two frames ahead of the chin. The street lamp lights her near cheek. Preserve the screen direction toward Sora. No dialogue added. Use the exact frame interval and camera row. First output only a start pose, contact pose, last pose and any missing asset. After those pass, render the interval. Never invent a file or report a render without checking it.

## Production system for Muse

1. Keep one locked model file per person and one age morph for Hina. Build expressions as shape keys. Store the pin, teeth, eyewear, hands, raincoat, uniform, indoor variant and backpack as named rig attachments. Record exact dimensions and pivot locations once. The sheets here guide that build.
2. Reuse small linked sets. Store clear plates, material presets, a warm key and fog pass, camera parents, prop sockets and shadow catchers. Version the set. Cache unchanged output. Re-render a changed shot on its own.
3. A planning agent reads a short manifest, one cast crop, one location and one beat. A renderer only needs the verified numeric shot settings, asset IDs and time. Resolve ordinary details in code. On error, send back the frame index, a small still and the mismatch. Never paste the entire engine, episode, base64 imagery or build logs into a prompt.
4. Store approved notes per character or per set. An explicit rule file gives the next run access to them. It does not retrain a model. Keep notes such as preserving the screen-left window or limiting a head snap to a single shot. Apply them narrowly.
5. Export one clean master and keep subtitles and sound separate until the edit is locked. Use FFmpeg for final encoding or stream copying when possible. Video encoding does not create missing acting or 3D frames.

## Retention experiment
The owner reported 1,103 views with 37.7% staying and 62.3% swiping. The 85% figure is a goal. Test A01 starting with Hina and rising droplets against a cut starting tightly on the pin above the curb, keeping the rest identical. Compare stayed-to-watch on comparable Shorts-feed exposures, three-second survival, completion and rewatches as separate metrics. If viewers stay through the first second and leave before the reveal, move the matching crescent into the second beat. Never promise a metric from the artwork alone.
