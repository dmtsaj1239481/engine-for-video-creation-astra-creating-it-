"""Benchmark a short fixed camera pass. Run as python -m scripts.benchmark."""

import argparse
import json
from statistics import median
from time import perf_counter
from astra.scene import evaluate
from astra.render import Renderer


def benchmark(world, style, frames):
    if frames < 2:
        raise ValueError("Use two or more frames")
    r = Renderer(360, 640, style, world)
    build, draw = [], []
    try:
        for i in range(-1, frames):
            start = perf_counter()
            m, c = evaluate(world, i / 24, 1, "wide", "orbit", i / frames, style, 9 / 16)
            mid = perf_counter()
            r.frame(m, c)
            end = perf_counter()
            if i >= 0:
                build.append(mid - start)
                draw.append(end - mid)
        return dict(
            world=world,
            style=style,
            frames=frames,
            width=360,
            height=640,
            renderer=r.ctx.info["GL_RENDERER"],
            build_ms=round(1000 * median(build), 2),
            draw_ms=round(1000 * median(draw), 2),
            fps=round(frames / (sum(build) + sum(draw)), 2),
        )
    finally:
        r.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--world", default="farm")
    p.add_argument("--style", default="miniature")
    p.add_argument("--frames", type=int, default=48)
    args = p.parse_args()
    print(json.dumps(benchmark(**vars(args)), indent=2))
