# Remotion and React Three Fiber

Use this optional adapter to edit an Astra movie as a React composition. The Python exporter samples the actual scene at each frame. Chromium draws the instanced meshes with their camera poses, lighting and shadows using WebGL. The composition includes the synchronized stereo mix and, if enabled, word highlights. Lighting, materials, caption layout and browser fonts can differ from the other Astra renderers.

## Run

Start at the repository root with Astra's Python dependencies installed and an existing Astra project. Replace `renders/demo` with its directory. This adapter also needs Node.js and npm. It was tested with Node.js 24 and local Chromium.

```sh
python adapters/remotion/export.py renders/demo
cd adapters/remotion
npm ci
npm run check
npm run studio
```

Open the **Astra** composition. Edit `src/index.tsx` to change the lights, materials or captions. In a second terminal inside this adapter, use either command below.

```sh
npm run still -- --frame=0
npm run render
```

The outputs are `out/frame.png` and `out/film.mp4`. The CLI may download a compatible browser on first use. To use an installed browser and test a short range on Linux, run the command below. Frame indices are zero-based and inclusive. Pick a range within the movie.

```sh
npm run render -- --frames=20-28 --browser-executable=/usr/bin/chromium
```

The scripts use software WebGL for portable rendering. Large scenes and high resolutions can be slow. If Studio cannot display a scene, check WebGL 2 support in the preview browser.

## Data and privacy

- The exporter reads `config.json`, `board.json`, `words.json` and `voice.wav`. It copies the existing `mix.wav` exactly. With a plan only, it generates an equivalent mix from the voice and board in a temporary directory. The original project stays unchanged.
- Each export replaces the active files in `public/astra/`. Geometry is shared, and one second of transforms is loaded at a time. After editing a board, regenerate the Astra mix if its audio cues changed, run the exporter again and reload Studio.
- Keep Studio local. Remotion serves files under `public/` including speech and caption data. The adapter ignores those files, `node_modules/` and `out/` in Git. Delete generated files after use if the recording is sensitive.

## Licensing

The optional Remotion 4.0.550 runtime has its own license. Its Free License covers individuals, nonprofits, for-profit organizations with up to three employees and noncommercial evaluations. Other users need a Company License. Restrictions apply to selling or licensing derivatives of Remotion. Read `node_modules/remotion/LICENSE.md` and the [Remotion licensing FAQ](https://www.remotion.dev/docs/license/faq) before deploying or redistributing. React, React DOM, Three.js and React Three Fiber use the MIT license. Retain applicable notices when redistributing dependencies.
