"""Convert one Astra project to the local assets used by this Remotion composition."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import wave

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from astra.blender import _packet  # noqa: E402
from astra.mixer import mix  # noqa: E402
from astra.pipeline import dimensions, load  # noqa: E402
from astra.render import SKIES  # noqa: E402
from astra.scene import scene_at  # noqa: E402


def packed(path, obj):
    # Binary suffix prevents dev servers from inferring Content-Encoding.
    with gzip.open(path, "wt", encoding="utf8", compresslevel=3) as file:
        json.dump(obj, file, separators=(",", ":"), allow_nan=False)


def build(source: Path, target: Path):
    cfg, board, words, duration = load(source)
    style, fps = cfg["style"], cfg["fps"]
    if fps not in (12, 24, 30, 60):
        raise ValueError("Use one of Astra's supported frame rates")
    width, height = dimensions(cfg["quality"], cfg["aspect"])
    n = max(1, math.ceil(fps * duration - 1e-7))
    sky = SKIES[style]
    if board["world"] == "space" and style not in ("blueprint", "xray"):
        sky = ("#060724", "#312552")

    if (source / "mix.wav").is_file():
        shutil.copyfile(source / "mix.wav", target / "mix.wav")
    else:
        # A plan has voice.wav but may not yet have a mix. Leave the project untouched.
        shutil.copyfile(source / "voice.wav", target / "voice.wav")
        mix(target, board["shots"], sfx=not cfg["no_sfx"], music=cfg["music"])
        (target / "voice.wav").unlink()
    with wave.open(str(target / "mix.wav"), "rb") as file:
        if abs(file.getnframes() / file.getframerate() - duration) > 1 / fps:
            raise ValueError("mix.wav and voice.wav differ in duration. Re-render the Astra mix.")

    known, shapes, limits = set(), {}, Counter()
    # Each second can be fetched and decoded independently on a random seek.
    for first in range(0, n, fps):
        poses = []
        for i in range(first, min(n, first + fps)):
            mesh, camera = scene_at(board, i / fps, style, width / height)
            frame = _packet(mesh, camera, known)
            shapes.update(frame.pop("geometries"))
            limits |= Counter(item[0] for item in frame["instances"])
            poses.append(frame)
        packed(target / f"poses-{first // fps}.bin", poses)
        print(f"Frame {first + len(poses)}/{n}", flush=True)

    packed(target / "shapes.bin", {"shapes": shapes, "limits": limits})
    manifest = dict(width=width, height=height, fps=fps, durationInFrames=n,
                    sky=sky, words=[] if cfg["no_captions"] else words)
    (target / "manifest.json").write_text(json.dumps(manifest, allow_nan=False), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Astra plan or rendered project directory")
    args = parser.parse_args()
    dest = HERE / "public" / "astra"
    if args.project.resolve().is_relative_to(dest.resolve()):
        parser.error("Keep the original project outside public/astra")
    with TemporaryDirectory(dir=HERE) as folder:
        stage = Path(folder)
        build(args.project, stage)
        dest.mkdir(parents=True, exist_ok=True)
        old = set(dest.glob("poses-*.bin"))
        for item in stage.iterdir():
            path = dest / item.name
            item.replace(path)
            old.discard(path)
        for path in old:
            if path.stem[6:].isdigit():
                path.unlink()
    print("Ready. Run npm run studio or npm run render inside adapters/remotion.")


if __name__ == "__main__":
    main()
