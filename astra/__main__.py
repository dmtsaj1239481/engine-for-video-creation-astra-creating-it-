"""Astra Studio command-line entry point."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from . import director as d
from .pipeline import ASPECTS, QUALITIES, dimensions, plan, render, load
from .render import STYLES, Renderer, context
from .scene import evaluate, load_world, scene_at


def video_args(parser, editing=False):
    def arg(name, default, **kw):
        parser.add_argument("--" + name, default=None if editing else default, **kw)

    arg("quality", "draft", choices=QUALITIES)
    arg("style", "miniature", choices=STYLES)
    arg("aspect", "9:16", choices=ASPECTS)
    arg("fps", 24, type=int, choices=[12, 24, 30, 60])
    arg("backend", "gl", choices=["gl", "blender"])
    arg("samples", 8, type=int, help="Cycles samples per pixel")
    arg("ss", 1, type=int, choices=[1, 2], help="GL render multiplier per dimension")
    for flag in ["no-captions", "no-sfx", "music"]:
        arg(flag, False, action="store_true")


def parser():
    p = argparse.ArgumentParser(
        prog="astra", description="Astra • From a recording or brief to a 3D short"
    )
    sub = p.add_subparsers(dest="action", required=True)
    create = sub.add_parser("make", help="Prepare script, audio, board and film")
    create.add_argument("--topic")
    create.add_argument("--script", type=Path)
    create.add_argument("--audio", type=Path)
    create.add_argument("--transcript", type=Path)
    create.add_argument("--assets", type=Path)
    create.add_argument("--world", choices=["auto", *d.ALL_WORLDS], default="auto")
    create.add_argument("--planner", default="local", choices=d.PLANNERS)
    create.add_argument(
        "--tts",
        default="auto",
        choices=["auto", "espeak", "edge", "kokoro", "omnivoice", "openai", "elevenlabs", "silent"],
    )
    create.add_argument("--language", default="auto")
    create.add_argument("--model", default="base")
    create.add_argument("--voice", default="")
    create.add_argument("--align", default="auto", choices=["auto", "whisper", "estimate"])
    create.add_argument("--plan-only", action="store_true")
    create.add_argument("--out", type=Path, required=True)
    video_args(create)
    edit = sub.add_parser("render", help="Resume or render an edited project")
    edit.add_argument("--out", type=Path, required=True)
    video_args(edit, True)
    export = sub.add_parser("export", help="Save still.png, scene.glb, shot.html or still.blend")
    export.add_argument("path", type=Path)
    export.add_argument(
        "--project", type=Path, help="Project folder. Uses its world, style and storyboard."
    )
    export.add_argument("--world", default="farm", choices=d.ALL_WORLDS)
    export.add_argument("--focus", default="wide")
    export.add_argument("--camera", default="wide", choices=d.CAMERAS)
    export.add_argument("--time", type=float, default=0)
    export.add_argument("--progress", type=float, default=1)
    export.add_argument("--seconds", type=float, default=0, help="Animated Three.js clip length")
    video_args(export)
    sub.add_parser("doctor", help="Check local packages, OpenGL and FFmpeg")
    cat = sub.add_parser("catalog", help="List supported styles, sets and assets")
    cat.add_argument("--world", choices=d.ALL_WORLDS)
    serve = sub.add_parser("studio", help="Open the local dashboard server")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--root", type=Path, default=Path("studio-jobs"))
    return p


def export(a):
    path = a.path
    path.parent.mkdir(exist_ok=True, parents=True)
    style, world, aspect = a.style, a.world, a.aspect
    if a.project:
        cfg, board, _, _ = load(a.project)
        style, world, aspect = cfg["style"], board["world"], cfg["aspect"]
    w, h = dimensions(a.quality, aspect)

    def pair(t):
        if a.project:
            return scene_at(board, t, style, w / h)
        if a.focus not in load_world(world).FOCUS:
            raise ValueError("See astra catalog for available focus names")
        return evaluate(
            world,
            t,
            a.progress,
            a.focus,
            a.camera,
            (t - a.time) / a.seconds if a.seconds else 0.5,
            style,
            w / h,
        )

    mesh, cam = pair(a.time)
    ext = path.suffix.lower()
    if ext == ".glb":
        from .gltf import export_glb

        export_glb(mesh, path)
    elif ext == ".html":
        from .three import export_three, export_three_animation

        if a.seconds > 0:
            if a.seconds * a.fps > 360:
                raise ValueError("Use up to 360 interactive frames")
            export_three_animation(
                (pair(a.time + i / a.fps) for i in range(max(1, round(a.seconds * a.fps)))), path, a.fps
            )
        else:
            export_three(mesh, cam, path)
    elif ext == ".blend" or (a.backend == "blender" and ext == ".png"):
        from .blender import render_blender

        render_blender(mesh, cam, path.with_suffix(".png"), w, h, a.samples, save_blend=ext == ".blend")
    elif ext in (".png", ".jpg"):
        renderer = Renderer(w, h, style, world, a.ss)
        try:
            renderer.frame(mesh, cam).save(path, quality=95)
        finally:
            renderer.close()
    else:
        raise ValueError("Expected .png .jpg .glb .html or .blend")
    print(path)


def doctor():
    failed = False
    print("Python", sys.version.split()[0])
    for app in ["ffmpeg", "ffprobe", "blender", "espeak-ng"]:
        installed = shutil.which(app)
        print(app, installed or "not on PATH")
        if app.startswith("ff") and not installed:
            failed = True
    if shutil.which("ffmpeg"):
        if "libx264" not in subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True):
            print("Missing libx264 encoder")
            failed = True
    for name in ("espeakng_loader", "faster_whisper", "edge_tts", "kokoro", "kokoro_onnx", "fastapi"):
        print(name, "installed" if importlib.util.find_spec(name) else "absent")
    try:
        ctx = context()
        print("OpenGL", ctx.info["GL_RENDERER"])
        ctx.release()
    except RuntimeError as exc:
        print(exc)
        failed = True
    return int(failed)


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        if a.action == "make":
            plan(a)
            if not a.plan_only:
                render(a.out)
        elif a.action == "render":
            render(a.out, vars(a))
        elif a.action == "export":
            export(a)
        elif a.action == "doctor":
            return doctor()
        elif a.action == "catalog":
            from .assets import TYPES

            print(
                json.dumps(
                    dict(
                        styles=STYLES,
                        assets=TYPES,
                        cameras=d.CAMERAS,
                        worlds={
                            w: list(load_world(w).FOCUS)
                            for w in d.ALL_WORLDS
                            if not a.world or a.world == w
                        },
                    ),
                    indent=2,
                )
            )
        elif a.action == "studio":
            from .web import serve

            serve(port=a.port, root=a.root)
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.CalledProcessError) as error:
        print(f"Astra: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
